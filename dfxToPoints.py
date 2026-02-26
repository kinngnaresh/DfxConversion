import ezdxf
import numpy as np
import math
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import csv
from tkinter import Tk
from tkinter.filedialog import askopenfilename

# ================= SETTINGS =================
STEP_MM = 10.0
TOL = 0.01
FEEDRATE = 2.0  # mm/sec
EXPORT_CSV = True
CSV_NAME = "motion_output.csv"
# ============================================

# ---------------- File Browse ----------------
Tk().withdraw()  # Hide the root window
DXF_FILE = askopenfilename(
    title="Select DXF File",
    filetypes=[("DXF Files", "*.dxf")]
)
if not DXF_FILE:
    print("No file selected, exiting...")
    exit()
print("Selected DXF File:", DXF_FILE)
# --------------------------------------------

# ================= FUNCTIONS =================
def distance(p1, p2):
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])

def sample_line(start, end, step):
    length = distance(start, end)
    steps = max(int(length / step), 1)
    return [
        (
            start[0] + (end[0] - start[0]) * i / steps,
            start[1] + (end[1] - start[1]) * i / steps,
        )
        for i in range(steps + 1)
    ]

def sample_arc(entity, step):
    center = entity.dxf.center
    r = entity.dxf.radius
    start = math.radians(entity.dxf.start_angle)
    end = math.radians(entity.dxf.end_angle)
    if end < start:
        end += 2 * math.pi
    arc_len = r * (end - start)
    steps = max(int(arc_len / step), 1)
    pts = []
    for i in range(steps + 1):
        ang = start + (end - start) * i / steps
        x = center[0] + r * math.cos(ang)
        y = center[1] + r * math.sin(ang)
        pts.append((x, y))
    return pts

def extract_entities(msp):
    entities = []
    for e in msp:
        if e.dxftype() == "LINE":
            pts = sample_line(e.dxf.start, e.dxf.end, STEP_MM)
            entities.append(pts)
        elif e.dxftype() == "ARC":
            pts = sample_arc(e, STEP_MM)
            entities.append(pts)
        elif e.dxftype() == "LWPOLYLINE":
            pts = []
            vertices = e.get_points("xy")
            for i in range(len(vertices) - 1):
                pts += sample_line(vertices[i], vertices[i + 1], STEP_MM)
            entities.append(pts)
    return entities

def chain_entities(entity_list):
    chained = []
    used = [False] * len(entity_list)
    chained.extend(entity_list[0])
    used[0] = True
    while not all(used):
        last_pt = chained[-1]
        found = False
        for i, pts in enumerate(entity_list):
            if used[i]:
                continue
            if distance(last_pt, pts[0]) < TOL:
                chained.extend(pts[1:])
                used[i] = True
                found = True
                break
            if distance(last_pt, pts[-1]) < TOL:
                chained.extend(list(reversed(pts[:-1])))
                used[i] = True
                found = True
                break
        if not found:
            break
    return chained

def compute_motion(points):
    motion = []
    total_time = 0
    prev_angle = None
    for i in range(len(points)):
        x, y = points[i]
        if i < len(points) - 1:
            dx = points[i + 1][0] - x
            dy = points[i + 1][1] - y
        else:
            dx = x - points[i - 1][0]
            dy = y - points[i - 1][1]
        angle = math.degrees(math.atan2(dy, dx))
        if prev_angle is not None:
            diff = angle - prev_angle
            if diff > 180:
                angle -= 360
            elif diff < -180:
                angle += 360
        prev_angle = angle
        if i > 0:
            dist = distance(points[i - 1], points[i])
            dt = dist / FEEDRATE
            total_time += dt
        else:
            dt = 0
        motion.append((x, y, angle, total_time))
    return motion

# ================= MAIN =================
doc = ezdxf.readfile(DXF_FILE)
msp = doc.modelspace()
entities = extract_entities(msp)
ordered_path = chain_entities(entities)
motion_table = compute_motion(ordered_path)
print("Total Points:", len(motion_table))

# ================= CSV EXPORT =================
if EXPORT_CSV:
    with open(CSV_NAME, mode="w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["X_mm", "Y_mm", "C_deg", "Time_sec"])
        for row in motion_table:
            writer.writerow(row)
    print("CSV Exported:", CSV_NAME)

# ================= ANIMATION =================
x_vals = [p[0] for p in motion_table]
y_vals = [p[1] for p in motion_table]

# Enable toolbar for zoom/pan
plt.rcParams['toolbar'] = 'toolbar2'

fig, ax = plt.subplots()
ax.set_aspect("equal", adjustable="datalim")  # allow zoom to work
margin = 10
ax.set_xlim(min(x_vals) - margin, max(x_vals) + margin)
ax.set_ylim(min(y_vals) - margin, max(y_vals) + margin)
ax.plot(x_vals, y_vals, color="gray")

line, = ax.plot([], [], color="green", linewidth=2)
point, = ax.plot([], [], marker='o', markersize=8)
text = ax.text(
    0.02, 0.95, "",
    transform=ax.transAxes,
    verticalalignment="top",
    fontsize=10,
    bbox=dict(facecolor='white', alpha=0.8)
)

# ===== Maximize Window and set title =====
manager = plt.get_current_fig_manager()
try:
    manager.window.showMaximized()  # Qt5Agg
except AttributeError:
    try:
        manager.window.state('zoomed')  # TkAgg
    except Exception:
        pass
plt.gcf().canvas.manager.set_window_title(f"2D Toolpath Simulation - {DXF_FILE.split('/')[-1]}")
# ==========================================

def init():
    line.set_data([], [])
    point.set_data([], [])
    text.set_text("")
    return line, point, text

def update(frame):
    line.set_data(x_vals[:frame], y_vals[:frame])
    point.set_data([x_vals[frame]], [y_vals[frame]])
    x, y, c, t = motion_table[frame]
    text.set_text(
        f"X: {x:.3f} mm\n"
        f"Y: {y:.3f} mm\n"
        f"C: {c:.2f} deg\n"
        f"Time: {t:.3f} s"
    )
    return line, point, text

ani = FuncAnimation(
    fig,
    update,
    frames=len(motion_table),
    init_func=init,
    interval=30,
    blit=False,
    repeat=False
)

plt.title("2D Toolpath Simulation")
plt.xlabel("X (mm)")
plt.ylabel("Y (mm)")
plt.show()