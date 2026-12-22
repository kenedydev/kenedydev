import math

CORNER_FACETS = 10


def num(value):
    return f"{round(value, 2) + 0:.2f}".rstrip("0").rstrip(".")


def path_data(points):
    return "M" + "L".join(f"{num(x)} {num(y)}" for x, y in points)


def path_length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def split_ring(ring):
    points = ring + ring[:1]
    half, walked = path_length(points) / 2, 0
    for i, (a, b) in enumerate(zip(points, points[1:])):
        step = math.dist(a, b)
        if walked + step >= half:
            t = (half - walked) / step
            middle = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            return points[:i + 1] + [middle], points[:i:-1] + [middle]
        walked += step


def unit_vector(start, end):
    size = math.dist(start, end)
    return tuple((b - a) / size for a, b in zip(start, end))


def round_corners(points, radius):
    out = points[:1]
    for before, corner, after in zip(points, points[1:], points[2:]):
        back, ahead = unit_vector(corner, before), unit_vector(corner, after)
        for i in range(CORNER_FACETS + 1):
            angle = math.pi / 2 * i / CORNER_FACETS
            p, q = radius * (1 - math.sin(angle)), radius * (1 - math.cos(angle))
            out.append((corner[0] + back[0] * p + ahead[0] * q, corner[1] + back[1] * p + ahead[1] * q))
    return out + points[-1:]
