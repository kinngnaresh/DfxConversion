import ezdxf
import numpy as np
import math
import csv
import matplotlib.pyplot as plt

# =========================================================
# USER SETTINGS
# =========================================================
DXF_FILE = "profile.dxf"
FEEDRATE_MM_PER_SEC = 50.0
ARC_RESOLUTION_DEG = 2   # Smaller = smoother arc


# =========================================================
# HELPER FUNCTIONS
# =========================================================
def distance(p1, p2):
    return math.sqrt((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)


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

print(f"Total raw points collected: {len(path_points)}")


# =========================================================
# CREATE MOTION TABLE
# Time starts from 0
# C axis = direction angle (continuous 0–360°)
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

        # Raw direction angle
        angle = math.degrees(math.atan2(dz, dx))

        # Convert to 0–360
        if angle < 0:
            angle += 360

        # --- Continuous unwrap (avoid sudden jumps) ---
        delta = angle - previous_angle

        if delta > 180:
            angle -= 360
        elif delta < -180:
            angle += 360

        previous_angle = angle
        c = angle

    else:
        total_time = 0.0
        c = 0.0
        previous_angle = 0.0

    motion_table.append((x, z, c, total_time))

print(f"Total motion points: {len(motion_table)}")


# =========================================================
# EXPORT CSV
# =========================================================
csv_file = "motion_profile.csv"

with open(csv_file, mode='w', newline='') as file:
    writer = csv.writer(file)

    writer.writerow(["X_mm", "Z_mm", "C_deg", "Time_sec"])

    for row in motion_table:
        writer.writerow([
            round(row[0], 4),
            round(row[1], 4),
            round(row[2], 4),
            round(row[3], 4)
        ])

print(f"CSV file created: {csv_file}")


# =========================================================
# SHOW 2D PATH
# =========================================================
x_vals = [p[0] for p in motion_table]
z_vals = [p[1] for p in motion_table]

plt.figure()
plt.plot(x_vals, z_vals)
plt.scatter(x_vals[0], z_vals[0], marker='o')   # Start
plt.scatter(x_vals[-1], z_vals[-1], marker='x') # End

plt.title("2D Path (X-Z Plane)")
plt.xlabel("X (mm)")
plt.ylabel("Z (mm)")
plt.axis("equal")
plt.grid(True)

plt.show()

print("Process Completed Successfully.")