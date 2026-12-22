import math
import random
import re
from html import escape
from string import Template

from geometry import num, path_data, path_length, split_ring
from lettering import text_path, text_width

PINK, PALE_PINK, HOT_PINK = "#ff007a", "#ff86c0", "#ffe2f0"
CYAN, HOT_CYAN = "#00f0ff", "#d8fdff"
TEXT, DIM_TEXT = "#ececf0", "#a3a3ad"
GRID_COLOR, GRID_WIDTH = "#12000a", 2

SPEED = 1500
LEAD_IN = .38
GLITCH_CYCLE, GLITCH_FIRST, GLITCH_AGAIN, GLITCH_STEP = 19, 5.4, 8.6, .07
TRAIL_LOOP, TRAIL_FPS = 118, 30


def retime_glitch(keyframes):
    def move(match):
        percent = float(match[1])
        if percent in (0, 100):
            return match[0]
        seconds = percent * GLITCH_STEP if percent < 40 else GLITCH_AGAIN + (percent - 45) * GLITCH_STEP
        return f"{seconds / GLITCH_CYCLE * 100:.3f}%"
    name, steps = keyframes.split("{", 1)
    return name + "{" + re.sub(r"([\d.]+)%", move, steps)


CSS_STATIC = """
    .l { fill: none; stroke-linejoin: miter; }
    .dot { stroke-linecap: round; }
    .fly, .again, .glitch { opacity: 0; }
"""

CSS_MOTION = Template("""
      .draw { animation: draw var(--t) var(--d) linear both; }
      .fly { animation: fly var(--t) var(--d) linear both; }
      .again { animation: again ${loop}s var(--d) step-end infinite; }
      .cool { animation: cool 1.1s var(--d) ease-out both; }
      .on { animation: on .34s var(--d) step-end both; }
      .cursor { animation: blink 1.1s 4s step-end infinite; }
      .whole { animation: whole ${cycle}s ${first}s step-end infinite; }
      .glitch { animation: glitch ${cycle}s ${first}s step-end infinite; }
      .gc { animation: gc ${cycle}s ${first}s step-end infinite; }
      .gw { animation: gw ${cycle}s ${first}s step-end infinite; }
      .flash { animation: flash ${cycle}s ${first}s step-end infinite; }
""").substitute(loop=TRAIL_LOOP, cycle=GLITCH_CYCLE, first=GLITCH_FIRST)

CSS_KEYFRAMES = """
    @keyframes draw { from { stroke-dashoffset: var(--l); } to { stroke-dashoffset: 0; } }
    @keyframes fly { 0% { opacity: 1; stroke-dashoffset: var(--a); } 99.9% { opacity: 1; stroke-dashoffset: var(--b); } 100% { opacity: 0; stroke-dashoffset: var(--b); } }
    @keyframes cool { from { opacity: var(--from, 1); } to { opacity: var(--to, 0); } }
    @keyframes on { 0% { opacity: 0; } 1% { opacity: .55; } 18% { opacity: .1; } 44% { opacity: .75; } 65% { opacity: .45; } 82%, 100% { opacity: 1; } }
    @keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0; } }
"""

CSS_GLITCH_KEYFRAMES = "\n".join(map(retime_glitch, """\
    @keyframes whole { 0%, 5.6%, 47%, 100% { opacity: 1; } 1%, 45% { opacity: 0; } }
    @keyframes glitch { 0%, 5.6%, 47%, 100% { opacity: 0; } 1%, 45% { opacity: 1; } }
    @keyframes gc { 0%, 100% { transform: translate(-5px, 0); } 2% { transform: translate(-3px, -1px); } 3% { transform: translate(-7px, 0); } 4.2%, 45% { transform: translate(-3px, 0); } }
    @keyframes gw { 0%, 100% { transform: translate(3px, 0); } 2% { transform: translate(5px, 1px); } 3% { transform: translate(4px, 0); } 4.2%, 45% { transform: translate(2px, 0); } }
    @keyframes flash { 0%, 5.6%, 100% { opacity: 0; transform: none; } 1% { opacity: 1; } 2% { opacity: .7; transform: translateY(64px); } 3% { opacity: .9; transform: translateY(-34px); } 4.2% { opacity: .7; transform: translateY(96px); } }
""".splitlines())) + "\n"


def delay(at):
    return f"--d:{num(at - LEAD_IN)}s"


class Scene:
    def __init__(self, width, height, unit, grid_x, grid_y, top, seed):
        self.width, self.height, self.unit = width, height, unit
        self.grid_x, self.grid_y, self.top = grid_x, grid_y, top
        self.random = random.Random(seed).random
        self.lamps, self.lines, self.body, self.defs = [], [], [], []
        self.motion, self.keyframes = [], []
        self.targets, self.flashes, self.loops = [], [], 0

    def add(self, markup):
        self.body.append(markup)

    def animate(self, rule, keyframes):
        self.motion.append(rule)
        self.keyframes.append(keyframes)

    def snap_x(self, x):
        return self.grid_x + round((x - self.grid_x) / self.unit) * self.unit

    def snap_y(self, y):
        return self.grid_y + round((y - self.grid_y) / self.unit) * self.unit

    def text(self, text, x, y, size, at, fill=TEXT, font="mono", limit=None):
        limit = limit or self.width - self.grid_x
        excess = x + text_width(text, size, font) - limit
        if excess > 1:
            raise SystemExit(f"{text!r} is {excess:.0f} units too wide in the {self.width} units layout")
        self.add(f'<path class="on" d="{text_path(text, x, y, size, font)}" fill="{fill}" style="{delay(at)}"/>')

    def paragraph(self, lines, x, y, size, leading, at, line_delay, fill=TEXT):
        for i, line in enumerate(lines):
            self.text(line, x, y + i * leading, size, at + i * line_delay, fill)

    def fading_line(self, points, start, duration, color, width, peak, rest, slack=1, attrs=""):
        dash = num(path_length(points) + slack)
        self.lines.append(
            f'<g class="cool" opacity="{rest}" style="--from:{peak};--to:{rest};{delay(start + duration)}">'
            f'<path class="l draw" d="{path_data(points)}" stroke="{color}" stroke-width="{num(width)}"{attrs} stroke-dasharray="{dash}" '
            f'style="--l:{dash}px;--t:{num(duration)}s;{delay(start)}"/></g>')

    def comet(self, points, start, duration=None, color=PINK, lamp=True, loop=False):
        size = path_length(points)
        if size < 1:
            return
        hot = HOT_CYAN if color == CYAN else HOT_PINK
        tail = min(self.unit * 3.2, max(size, self.unit))
        flight = (size + tail) / (size / duration if duration else SPEED)
        path, gap = path_data(points), num(size + tail * 3)
        motion, animation = "fly", ""
        if loop:
            motion, animation = "again", f"animation-name:{self.loop_keyframes(flight)};"

        def strokes(kind, offset, items):
            paths = "".join(f'<path d="{path}" stroke="{ink}" stroke-width="{num(width)}" stroke-opacity="{opacity}" stroke-dasharray="{dash}"/>'
                            for dash, width, opacity, ink in items)
            timing = f"--a:{num(offset)}px;--b:{num(offset - size - tail)}px;--t:{num(flight)}s;{delay(start)}"
            return f'<g class="{kind} {motion}" style="{animation}{timing}">{paths}</g>'

        def tail_end(share):
            return f"0 {num(tail * (1 - share))} {num(tail * share)} {gap}"

        dot = f".1 {gap}"
        self.lines.append(strokes("l", tail, [(tail_end(1), 1.5, .5, color), (tail_end(.5), 6, .3, color), (tail_end(.3), 1.8, 1, hot)]))
        self.lines.append(strokes("l dot", .1, [(dot, 11, .3, color), (dot, 4.5, 1, hot)]))
        if lamp:
            halo = ((150, .05), (118, .06), (88, .08), (60, .1), (34, .14))
            self.lamps.append(strokes("l dot", .1, [(dot, width, opacity, color) for width, opacity in halo]))

    def loop_keyframes(self, flight):
        self.loops += 1
        name, end, steps = f"q{self.loops}", flight / TRAIL_LOOP * 100, max(2, round(flight * TRAIL_FPS))
        self.keyframes.append(
            f"    @keyframes {name} {{ 0% {{ opacity: 1; stroke-dashoffset: var(--a); animation-timing-function: steps({steps}, end); }} "
            f"{end:.3f}% {{ opacity: 1; stroke-dashoffset: var(--b); }} {end + .001:.3f}%, 100% {{ opacity: 0; stroke-dashoffset: var(--b); }} }}")
        return name

    def trail(self, points, start, duration=None, color=PINK, rest=0, peak=.45, width=GRID_WIDTH, comet=True, lamp=True):
        duration = duration or path_length(points) / SPEED
        self.fading_line(points, start, duration, color, width, peak, rest)
        if comet:
            self.comet(points, start, duration, color, lamp)

    def route(self, side, end):
        x, y = end
        unit, margin = self.unit, 40
        sign = -1 if self.random() < .5 else 1
        shift = sign * unit * round(1 + self.random() * 4)
        if side in ("top", "bottom"):
            edge = self.top - margin if side == "top" else self.top + self.height + margin
            direction, room = math.copysign(1, edge - y), abs(y - edge) - margin
            turn = self.snap_y(y + direction * max(unit, unit * round(room * (.25 + self.random() * .5) / unit)))
            far = self.snap_y(y + direction * max(unit * 2, unit * round(room * .86 / unit)))
            start = self.snap_x(x + shift + sign * unit * round(1 + self.random() * 3))
            middle = self.snap_x(x + shift)
            return [(start, edge), (start, far), (middle, far), (middle, turn), (x, turn), end]
        edge = -margin if side == "left" else self.width + margin
        lane = self.snap_y(y + sign * unit * round(1 + self.random() * 3))
        turn = self.snap_x(x + math.copysign(1, edge - x) * unit * round(1 + self.random()))
        return [(edge, lane), (turn, lane), (turn, y), end]

    def grid_crossing(self, ring, side):
        horizontal = side in ("left", "right")
        axis, origin = (1, self.grid_y) if horizontal else (0, self.grid_x)
        sign = -1 if side in ("right", "bottom") else 1
        crossings = []
        for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
            low, high = sorted((a[axis], b[axis]))
            if high - low < 1e-6:
                continue
            first = math.ceil((low - origin) / self.unit - 1e-6)
            last = math.floor((high - origin) / self.unit + 1e-6)
            for k in range(first, last + 1):
                line = origin + k * self.unit
                t = min(1, max(0, (line - a[axis]) / (b[axis] - a[axis])))
                other = a[1 - axis] + t * (b[1 - axis] - a[1 - axis])
                crossings.append((i, (other, line) if horizontal else (line, other)))
        if not crossings:
            return None
        middle = sum(p[axis] for p in ring) / len(ring)

        def rank(crossing):
            _, point = crossing
            distance_from_side = round(sign * point[1 - axis])
            distance_from_middle = abs(point[axis] - middle)
            return distance_from_side, distance_from_middle

        return min(crossings, key=rank)

    def approach(self, ring, preferred_side):
        sides = {"top": ("top", "left", "right"), "bottom": ("bottom", "right", "left"),
                 "left": ("left", "bottom", "top"), "right": ("right", "bottom", "top")}
        for side in sides[preferred_side]:
            if crossing := self.grid_crossing(ring, side):
                i, touch = crossing
                rest = [p for p in ring[i + 1:] + ring[:i + 1] if math.dist(touch, p) > .01]
                return [touch, *rest], self.route(side, touch)
        nearest = [(p, foot, side) for p in ring
                   for foot, side in (((self.snap_x(p[0]), p[1]), "bottom"), ((p[0], self.snap_y(p[1])), "right"))]
        touch, foot, side = min(nearest, key=lambda option: math.dist(option[0], option[1]))
        i = ring.index(touch)
        return ring[i:] + ring[:i], [*self.route(side, foot), touch]

    def draw_ring(self, ring, side, arrive, duration, lamp=True, kind=None):
        ring, way = self.approach(ring, side)
        self.trail(way, arrive - path_length(way) / SPEED, lamp=lamp)
        halves = split_ring(ring)
        if kind:
            self.targets.append((kind, way, halves, duration, PINK))
        for half in halves:
            self.fading_line(half, arrive, duration, PINK, 1.5, 1, 0, slack=2, attrs=' stroke-linecap="square"')
            self.comet(half, arrive, duration, lamp=False)

    def draw_wire(self, points, way, arrive, duration, rest, width, kind):
        self.trail(way, arrive - path_length(way) / SPEED)
        self.trail(points, arrive, duration, PINK, rest, 1, width)
        self.targets.append((kind, way, [points], duration, PINK))
        return arrive + duration

    def flash_on_arrival(self, kind, start, frames, offset=0, attrs=""):
        name = f"re{len(self.flashes)}"
        self.flashes.append((kind, name, frames, offset))
        self.body[start:] = [f'<g class="{name}"{attrs}>', *self.body[start:], "</g>"]

    def schedule_loop(self, order, seed, first, pause=(4, 9)):
        rng, remaining, at, turn, arrivals = random.Random(seed), {}, first, 0, []
        while True:
            kind = order[turn % len(order)]
            pool = remaining.get(kind) or [target for target in self.targets if target[0] == kind]
            _, way, parts, duration, color = pool.pop(rng.randrange(len(pool)))
            remaining[kind] = pool
            travel = path_length(way) / SPEED
            if at + travel + duration > first + TRAIL_LOOP - 1:
                break
            self.comet(way, at, color=color, loop=True)
            for part in parts:
                self.comet(part, at + travel, duration, color, lamp=len(parts) == 1, loop=True)
            arrivals.append((kind, at + travel + duration))
            at += travel + duration + rng.uniform(*pause)
            turn += 1
        self.animate_flashes(arrivals, first)

    def animate_flashes(self, arrivals, first):
        for kind, name, frames, offset in self.flashes:
            steps = [f"{(end - first + offset + seconds) / TRAIL_LOOP * 100:.3f}% {{ {style} }}"
                     for arrived, end in arrivals if arrived == kind for seconds, style in frames]
            if steps:
                self.animate(f"      .{name} {{ animation: {name} {TRAIL_LOOP}s {num(first - LEAD_IN)}s step-end infinite; }}",
                             f"    @keyframes {name} {{ 0%, 100% {{ {frames[-1][1]} }} {' '.join(steps)} }}")

    def svg(self, title, description=""):
        unit, x, y = self.unit, self.grid_x % self.unit, (self.grid_y - self.top) % self.unit
        inset, cell = num(GRID_WIDTH / 2), unit - GRID_WIDTH
        motion = CSS_MOTION + "\n".join(self.motion)
        keyframes = CSS_KEYFRAMES.rstrip("\n") + "\n" + CSS_GLITCH_KEYFRAMES + "\n".join(self.keyframes)
        label = "title description" if description else "title"
        details = f'  <desc id="description">{escape(description, quote=False)}</desc>\n' if description else ""
        shift = f'<g transform="translate(0 {num(-self.top)})">' if self.top else "<g>"
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
                f'viewBox="0 0 {self.width} {self.height}" role="img" aria-labelledby="{label}">\n'
                f'  <title id="title">{escape(title, quote=False)}</title>\n{details}'
                f'  <style>{CSS_STATIC}\n    @media (prefers-reduced-motion: no-preference) {{{motion}\n    }}\n{keyframes}\n  </style>\n'
                f'  <defs><pattern id="g" width="{unit}" height="{unit}" x="{num(x)}" y="{num(y)}" patternUnits="userSpaceOnUse">'
                f'<rect x="{inset}" y="{inset}" width="{cell}" height="{cell}" fill="#000"/></pattern>{"".join(self.defs)}</defs>\n'
                f'  <rect width="100%" height="100%" fill="{GRID_COLOR}"/>\n'
                f'  {shift}{"".join(self.lamps)}</g>\n'
                f'  <rect width="100%" height="100%" fill="url(#g)"/>\n'
                f'  {shift}{"".join(self.lines)}</g>\n'
                f'  {shift}{"".join(self.body)}</g>\n</svg>\n')
