import ezdxf
import numpy as np
import math
import csv
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# =========================================================
# SETTINGS
# =========================================================
DXF_FILE = "profile.dxf"
CSV_FILE = "output_motion.csv"
FEEDRATE_MM_PER_SEC = 50.0
ARC_RESOLUTION_DEG = 0.1


# =========================================================
# HELPER FUNCTIONS
# =========================================================
def sample_arc(center, radius, start_angle, end_angle, step_deg):
    points = []

    if end_angle < start_angle:
        end_angle += 360

    angles = np.arange(start_angle, end_angle, step_deg)

    for angle in angles:
        rad = math.radians(angle)
        x = center[0] + radius * math.cos(rad)
        z = center[1] + radius * math.sin(rad)
        points.append((x, z))

    return points


# =========================================================
# LOAD DXF
# =========================================================
print("Loading DXF...")
doc = ezdxf.readfile(DXF_FILE)
msp = doc.modelspace()

path_points = []

for entity in msp:

    if entity.dxftype() == "LINE":
        start = entity.dxf.start
        end = entity.dxf.end
        path_points.append((start.x, start.y))
        path_points.append((end.x, end.y))

    elif entity.dxftype() == "LWPOLYLINE":
        for point in entity:
            path_points.append((point[0], point[1]))

    elif entity.dxftype() == "ARC":
        center = (entity.dxf.center.x, entity.dxf.center.y)
        radius = entity.dxf.radius
        start_angle = entity.dxf.start_angle
        end_angle = entity.dxf.end_angle

        arc_pts = sample_arc(center, radius, start_angle, end_angle, ARC_RESOLUTION_DEG)
        path_points.extend(arc_pts)

print("Points collected:", len(path_points))


# =========================================================
# CREATE MOTION TABLE
# =========================================================
motion_table = []
total_time = 0.0
previous_angle = 0.0

for i in range(len(path_points)):

    x = path_points[i][0]
    z = path_points[i][1]

    if i > 0:
        dx = x - path_points[i - 1][0]
        dz = z - path_points[i - 1][1]

        dist = math.sqrt(dx**2 + dz**2)
        dt = dist / FEEDRATE_MM_PER_SEC
        total_time += dt

        angle = math.degrees(math.atan2(dz, dx))

        if angle < 0:
            angle += 360

        # unwrap angle
        delta = angle - previous_angle
        if delta > 180:
            angle -= 360
        elif delta < -180:
            angle += 360

        previous_angle = angle
        c = angle

    else:
        c = 0.0
        previous_angle = 0.0

    motion_table.append((x, z, c, total_time))

print("Motion points:", len(motion_table))


# =========================================================
# EXPORT CSV
# =========================================================
print("Exporting CSV...")

with open(CSV_FILE, mode="w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["X(mm)", "Z(mm)", "C(deg)", "Time(sec)"])

    for row in motion_table:
        writer.writerow(row)

print("CSV saved as:", CSV_FILE)


# =========================================================
# ANIMATION
# =========================================================
x_vals = [p[0] for p in motion_table]
z_vals = [p[1] for p in motion_table]
c_vals = [p[2] for p in motion_table]
t_vals = [p[3] for p in motion_table]

fig, ax = plt.subplots()
ax.set_title("2D Tool Path Animation")
ax.set_xlabel("X (mm)")
ax.set_ylabel("Z (mm)")
ax.axis("equal")
ax.grid(True)

ax.plot(x_vals, z_vals, color='gray')

green_line, = ax.plot([], [], color='green', linewidth=2)
tool_point, = ax.plot([], [], 'ro')

text_box = ax.text(0.02, 0.95, "", transform=ax.transAxes, verticalalignment='top')

def update(frame):

    green_line.set_data(x_vals[:frame], z_vals[:frame])
    tool_point.set_data([x_vals[frame]], [z_vals[frame]])

    text_box.set_text(
        f"X: {x_vals[frame]:.3f} mm\n"
        f"Z: {z_vals[frame]:.3f} mm\n"
        f"C: {c_vals[frame]:.2f} deg\n"
        f"Time: {t_vals[frame]:.3f} s"
    )

    return green_line, tool_point, text_box


ani = FuncAnimation(
    fig,
    update,
    frames=len(motion_table),
    interval=20,
    blit=False,
    repeat=False
)

plt.show()