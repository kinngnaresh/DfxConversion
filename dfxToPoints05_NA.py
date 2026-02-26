import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# ==============================
# LOAD YOUR CSV HERE
# ==============================
# CSV format expected:
# X,Y,C,TIME

file_path = "motion.csv"   # change if needed
data = np.loadtxt(file_path, delimiter=",", skiprows=1)

motion_table = data.tolist()

x_vals = data[:, 0]
y_vals = data[:, 1]

# ==============================
# CREATE FIGURE (MAXIMIZED)
# ==============================
fig, ax = plt.subplots()

# Try maximize (works on most systems)
mng = plt.get_current_fig_manager()
try:
    mng.window.state('zoomed')   # Windows
except:
    try:
        mng.window.showMaximized()  # Linux
    except:
        pass

# Equal aspect ratio
ax.set_aspect('equal', adjustable='datalim')

# Auto zoom to full path
margin = max(max(x_vals)-min(x_vals), max(y_vals)-min(y_vals)) * 0.05
ax.set_xlim(min(x_vals)-margin, max(x_vals)+margin)
ax.set_ylim(min(y_vals)-margin, max(y_vals)+margin)

# Draw full path (background)
ax.plot(x_vals, y_vals, color='lightgray')

# Moving elements
line, = ax.plot([], [], 'g', linewidth=2)
point, = ax.plot([], [], 'ro', markersize=6)

info = ax.text(
    0.02, 0.95, "",
    transform=ax.transAxes,
    verticalalignment='top',
    fontsize=10,
    bbox=dict(facecolor='white', alpha=0.7)
)

# ==============================
# ENABLE ZOOM / PAN
# ==============================
plt.rcParams['toolbar'] = 'toolmanager'
fig.canvas.manager.toolbar.pan()
# User can also:
# - Scroll wheel to zoom
# - Click pan button in toolbar
# - Drag to move

# ==============================
# ANIMATION FUNCTION
# ==============================
def update(frame):
    line.set_data(x_vals[:frame], y_vals[:frame])
    point.set_data([x_vals[frame]], [y_vals[frame]])

    x, y, c, t = motion_table[frame]

    info.set_text(
        f"X: {x:.2f} mm\n"
        f"Y: {y:.2f} mm\n"
        f"C: {c:.2f} deg\n"
        f"Time: {t:.2f} s"
    )

    return line, point, info


anim = FuncAnimation(
    fig,
    update,
    frames=len(motion_table),
    interval=20,
    blit=False,
    repeat=False
)

plt.show()