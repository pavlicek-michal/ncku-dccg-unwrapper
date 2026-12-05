import matplotlib.pyplot as plt
from compas.datastructures import Mesh
from matplotlib.patches import Polygon, Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from strip_nester.shared import Strip


def visualize_mesh_and_strips(mesh: Mesh, strips: list[Strip]) -> None:
    fig = plt.figure(figsize=(18, 6))
    ax_3d = fig.add_subplot(1, 3, 1, projection="3d")
    ax_2d = fig.add_subplot(1, 3, 2)
    ax_rot = fig.add_subplot(1, 3, 3)

    palette = ["#cfe2ff", "#d1e7dd", "#fff3cd", "#f8d7da", "#e2d9f3", "#cff4fc"]
    face_colors: dict[int, str] = {}
    for s_idx, strip in enumerate(strips):
        for t_idx, tri in enumerate(strip.triangles):
            face_colors[tri.fkey] = palette[(s_idx + t_idx) % len(palette)]

    # 1. Vykreslení původní 3D meshe
    polys_3d = []
    colors_3d = []
    all_pts_3d = []

    for fkey in mesh.faces():
        if not isinstance(fkey, int):
            continue
        pts = [mesh.vertex_coordinates(v) for v in mesh.face_vertices(fkey)]
        polys_3d.append(pts)
        colors_3d.append(face_colors.get(fkey, "#eeeeee"))
        all_pts_3d.extend(pts)

        cx = sum(p[0] for p in pts) / 3
        cy = sum(p[1] for p in pts) / 3
        cz = sum(p[2] for p in pts) / 3
        ax_3d.text(cx, cy, cz, f"f{fkey}", fontsize=9, fontweight="bold", ha="center")

    collection = Poly3DCollection(
        polys_3d, facecolors=colors_3d, edgecolors="black", linewidths=1.2, alpha=0.9
    )
    ax_3d.add_collection3d(collection)

    xs, ys, zs = zip(*all_pts_3d)
    mid_x, mid_y, mid_z = (
        (min(xs) + max(xs)) / 2,
        (min(ys) + max(ys)) / 2,
        (min(zs) + max(zs)) / 2,
    )
    half_range = (
        max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 0.1) * 0.65
    )
    ax_3d.set_xlim(mid_x - half_range, mid_x + half_range)
    ax_3d.set_ylim(mid_y - half_range, mid_y + half_range)
    ax_3d.set_zlim(mid_z - half_range, mid_z + half_range)
    ax_3d.set_box_aspect((1, 1, 1))
    ax_3d.set_title("3D Mesh")

    # 2. Vykreslení surových 2D stripů (z tri.vertices_2d)
    x_offset = 0.0
    for strip in strips:
        pts_all = [pt for tri in strip.triangles for pt in tri.vertices_2d.values()]
        min_x = min(p.x for p in pts_all)
        max_x = max(p.x for p in pts_all)
        min_y = min(p.y for p in pts_all)

        for tri in strip.triangles:
            pts = [
                (x_offset + tri.vertices_2d[v].x - min_x, tri.vertices_2d[v].y - min_y)
                for v in tri.order
            ]
            patch = Polygon(
                pts,
                closed=True,
                facecolor=face_colors[tri.fkey],
                edgecolor="black",
                linewidth=1.5,
            )
            ax_2d.add_patch(patch)

            gx = sum(p[0] for p in pts) / 3
            gy = sum(p[1] for p in pts) / 3
            ax_2d.text(
                gx,
                gy,
                f"f{tri.fkey}",
                fontsize=9,
                fontweight="bold",
                ha="center",
                va="center",
            )

            for v, (vx, vy) in zip(tri.order, pts):
                ax_2d.text(vx, vy, str(v), fontsize=8, color="darkred")

        x_offset += (max_x - min_x) + 0.5

    ax_2d.autoscale_view()
    ax_2d.set_aspect("equal", adjustable="box")
    ax_2d.set_title("Unwrapped 2D Strips (Raw)")

    # 3. Vykreslení otočených a zarovnaných 2D stripů (už uložených ve strip.vertices_2d)
    x_offset_rot = 0.0
    for strip in strips:
        w = strip.aabb.max_x - strip.aabb.min_x
        h = strip.aabb.max_y - strip.aabb.min_y

        bbox_patch = Rectangle(
            (x_offset_rot + strip.aabb.min_x, strip.aabb.min_y),
            w,
            h,
            fill=False,
            edgecolor="red",
            linestyle="--",
            linewidth=1.2,
        )
        ax_rot.add_patch(bbox_patch)

        for tri in strip.triangles:
            pts = [
                (x_offset_rot + strip.vertices_2d[v].x, strip.vertices_2d[v].y)
                for v in tri.order_2d
            ]
            patch = Polygon(
                pts,
                closed=True,
                facecolor=face_colors[tri.fkey],
                edgecolor="none",
            )
            ax_rot.add_patch(patch)

            gx = sum(p[0] for p in pts) / 3
            gy = sum(p[1] for p in pts) / 3
            ax_rot.text(
                gx,
                gy,
                f"f{tri.fkey}",
                fontsize=9,
                fontweight="bold",
                ha="center",
                va="center",
            )

        for edge in strip.edges:
            p1 = strip.vertices_2d[edge.start]
            p2 = strip.vertices_2d[edge.end]
            is_fold = edge.edge_type == "fold"
            ax_rot.plot(
                [x_offset_rot + p1.x, x_offset_rot + p2.x],
                [p1.y, p2.y],
                color="royalblue" if is_fold else "black",
                linestyle="--" if is_fold else "-",
                linewidth=1.3 if is_fold else 1.8,
            )

        for v, p in strip.vertices_2d.items():
            ax_rot.text(x_offset_rot + p.x, p.y, str(v), fontsize=8, color="darkred")

        x_offset_rot += w + 0.5

    ax_rot.autoscale_view()
    ax_rot.set_aspect("equal", adjustable="box")
    ax_rot.set_title("Oriented Strips (Cut vs Fold)")

    plt.tight_layout()
    plt.show()
