"""Camera paths shared by the Blender and Celestia shots: keyframes joined by a Catmull-Rom spline,
walked at constant speed (the camera is still moving at the cut). No third-party imports (runs inside Blender too)."""
import math


def catmull(points, u):
    """Point on a Catmull-Rom spline through `points` at u in 0..1."""
    n = len(points)
    if n == 1:
        return list(points[0])
    f = u * (n - 1)
    i = min(int(f), n - 2)
    t = f - i
    p0, p1, p2, p3 = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, n - 1)]
    return [0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t
                   + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in range(3)]


def arc_table(points, n=400):
    """Normalised arc length at n+1 evenly spaced spline parameters."""
    pts = [catmull(points, i / n) for i in range(n + 1)]
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.dist(a, b))
    tot = acc[-1] or 1.0
    return [x / tot for x in acc]


def u_at(table, s):
    """Spline parameter at normalised arc length s."""
    n = len(table) - 1
    for i in range(n):
        if table[i + 1] >= s:
            seg = table[i + 1] - table[i] or 1.0
            return (i + (s - table[i]) / seg) / n
    return 1.0


def frames(cam, n):
    """[(pos, target), ...] for n frames, constant speed along both paths."""
    pos, tgt = cam["pos"], cam.get("target", [[0, 0, 0]])
    tp, tt = arc_table(pos), arc_table(tgt)
    out = []
    for f in range(n):
        s = f / max(n - 1, 1)
        out.append((catmull(pos, u_at(tp, s)), catmull(tgt, u_at(tt, s))))
    return out
