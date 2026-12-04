import math
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

A = [0, 0, 0]
B = [2, 0, 1]
C = [1, 3, 1]
D = [3, 4, 4]
points = [A, B, C, D]

# 3D plot
fig = plt.figure()
ax3d = fig.add_subplot(111, projection="3d")

xs = [p[0] for p in points]
ys = [p[1] for p in points]
zs = [p[2] for p in points]
ax3d.scatter(xs, ys, zs, c="r", marker="o")

ab = math.sqrt((B[0] - A[0]) ** 2 + (B[1] - A[1]) ** 2 + (B[2] - A[2]) ** 2)
bc = math.sqrt((C[0] - B[0]) ** 2 + (C[1] - B[1]) ** 2 + (C[2] - B[2]) ** 2)
ca = math.sqrt((A[0] - C[0]) ** 2 + (A[1] - C[1]) ** 2 + (A[2] - C[2]) ** 2)

a = [0, 0]
b = [ab, 0]
cx = (ca**2 + ab**2 - bc**2) / (2 * ab)
cy = math.sqrt(ca**2 - cx**2)
c = [cx, cy]

fig2d, ax2d = plt.subplots()

# Plot a and b
ax2d.scatter([a[0], b[0]], [a[1], b[1]], c="r", marker="o")

# Add c
ax2d.scatter(c[0], c[1], c="r", marker="o")

# introduce d. say it is connected do c and b.
dc = math.sqrt((D[0] - C[0]) ** 2 + (D[1] - C[1]) ** 2 + (D[2] - C[2]) ** 2)
db = math.sqrt((D[0] - B[0]) ** 2 + (D[1] - B[1]) ** 2 + (D[2] - B[2]) ** 2)

dx = (dc**2 + bc **2 - db**2) / (2 * bc)
dy = math.sqrt(dc**2 - dx**2)

u = [(b[0] - c[0]) / bc, (b[1] - c[1]) / bc]
n = [-u[1], u[0]]

d = [
    c[0] + u[0] * dx + n[0] * dy,
    c[1] + u[1] * dx + n[1] * dy,
]

ax2d.scatter(d[0], d[1], c="b", marker="o")

ax2d.set_aspect("equal")
ax2d.autoscale_view()

plt.show()