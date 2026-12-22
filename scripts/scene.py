import math
import random
from html import escape
from string import Template
from types import SimpleNamespace

from geometry import num, path_data, path_length, split_ring
from lettering import text_path, text_width

PINK, PALE_PINK, HOT_PINK = "#ff007a", "#ff86c0", "#ffe2f0"
CYAN, HOT_CYAN = "#00f0ff", "#d8fdff"
TEXT, DIM_TEXT = "#ececf0", "#a3a3ad"
GRID_COLOR, GRID_WIDTH = "#12000a", 2

SPEED = 1500
LEAD_IN = .38
TRAIL_LOOP, TRAIL_FPS = 118, 30
GLITCH_CYCLE, GLITCH_FIRST, GLITCH_AGAIN = 19, 5.47, 8.53
BURST, TWITCH = .32, .14
CURSOR_FIRST, CURSOR_BLINK = 4.55, .55

CSS_STATIC = """
    .l { fill: none; stroke-linejoin: miter; }
    .dot { stroke-linecap: round; }
    .fly { visibility: hidden; }
    .turn, .glitch { display: none; }
    .flash { opacity: 0; }
    .gc { transform: translate(-3px, 0); }
    .gw { transform: translate(2px, 0); }
"""

CSS_MOTION = Template("""
      .draw { visibility: hidden; animation: draw var(--t) var(--d) linear forwards; }
      .fly { animation: fly var(--t) var(--d) linear; }
      .turn .fly { animation-name: none; }
      .cool { animation: cool 1.1s var(--d) ease-out both; }
      .gone { animation-name: gone; }
      .on { animation: on .34s var(--d) step-end both; }
      .go, .burst .glitch, .twitch .glitch { display: inline; }
      .off, .burst .whole, .twitch .whole { visibility: hidden; }
      .burst .gc { animation: gc ${burst}s step-end; }
      .burst .gw { animation: gw ${burst}s step-end; }
      .burst .flash { animation: flash ${burst}s step-end; }
""").substitute(burst=BURST)

CSS_KEYFRAMES = """
    @keyframes draw { from { visibility: inherit; stroke-dashoffset: var(--l); } to { visibility: inherit; stroke-dashoffset: 0; } }
    @keyframes fly { from { visibility: visible; stroke-dashoffset: var(--a); } to { visibility: visible; stroke-dashoffset: var(--b); } }
    @keyframes cool { from { opacity: var(--from); } to { opacity: var(--to); } }
    @keyframes gone { from { opacity: var(--from); } to { opacity: 0; visibility: hidden; } }
    @keyframes on { 0% { opacity: 0; } 1% { opacity: .55; } 18% { opacity: .1; } 44% { opacity: .75; } 65% { opacity: .45; } 82%, 100% { opacity: 1; } }
    @keyframes gc { 0% { transform: translate(-5px, 0); } 21.7% { transform: translate(-3px, -1px); } 43.5% { transform: translate(-7px, 0); } 69.6%, 100% { transform: translate(-3px, 0); } }
    @keyframes gw { 0% { transform: translate(3px, 0); } 21.7% { transform: translate(5px, 1px); } 43.5% { transform: translate(4px, 0); } 69.6%, 100% { transform: translate(2px, 0); } }
    @keyframes flash { 0% { opacity: 1; transform: none; } 21.7% { opacity: .7; transform: translateY(64px); } 43.5% { opacity: .9; transform: translateY(-34px); } 69.6%, 100% { opacity: .7; transform: translateY(96px); } }
"""


def cue(name, begin, duration, id=""):
    label = f'id="{id}" ' if id else ""
    return f'<set {label}attributeName="class" to="{name}" begin="{begin}" dur="{num(duration)}s"/>'


def delay(at):
    return f"--d:{num(at - LEAD_IN)}s"


class Scene:
    def __init__(self, width, height, unit, grid_x, grid_y, top, seed):
        self.width, self.height, self.unit = width, height, unit
        self.grid_x, self.grid_y, self.top = grid_x, grid_y, top
        self.random = random.Random(seed).random
        self.lamps, self.lines, self.body, self.defs = [], [], [], []
        self.motion, self.keyframes = [], []
        self.targets, self.flashes, self.played = [], [], set()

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
            f'<g class="{"cool" if rest else "cool gone"}" opacity="{rest}" style="--from:{peak};--to:{rest};{delay(start + duration)}">'
            f'<path class="l draw" d="{path_data(points)}" stroke="{color}" stroke-width="{num(width)}"{attrs} stroke-dasharray="{dash}" '
            f'style="--l:{dash}px;--t:{num(duration)}s;{delay(start)}"/></g>')

    def comet(self, points, start, duration=None, color=PINK, lamp=True, turn=None):
        size = path_length(points)
        if size < 1:
            return
        hot = HOT_CYAN if color == CYAN else HOT_PINK
        tail = min(self.unit * 3.2, max(size, self.unit))
        flight = (size + tail) / (size / duration if duration else SPEED)
        path, gap = path_data(points), num(size + tail * 3)
        lines, lamps, timing = self.lines, self.lamps, delay(start)
        if turn:
            lines, lamps = turn.lines, turn.lamps
            timing = f"--d:{num(start)}s;animation-timing-function:steps({max(2, round(flight * TRAIL_FPS))},end)"
            turn.end = max(turn.end, start + flight + .02)

        def strokes(kind, offset, items):
            paths = "".join(f'<path d="{path}" stroke="{ink}" stroke-width="{num(width)}" stroke-opacity="{opacity}" stroke-dasharray="{dash}"/>'
                            for dash, width, opacity, ink in items)
            return f'<g class="{kind} fly" style="--a:{num(offset)}px;--b:{num(offset - size - tail)}px;--t:{num(flight)}s;{timing}">{paths}</g>'

        def tail_end(share):
            return f"0 {num(tail * (1 - share))} {num(tail * share)} {gap}"

        dot = f".1 {gap}"
        lines.append(strokes("l", tail, [(tail_end(1), 1.5, .5, color), (tail_end(.5), 6, .3, color), (tail_end(.3), 1.8, 1, hot)]))
        lines.append(strokes("l dot", .1, [(dot, 11, .3, color), (dot, 4.5, 1, hot)]))
        if lamp:
            halo = ((150, .05), (118, .06), (88, .08), (60, .1), (34, .14))
            lamps.append(strokes("l dot", .1, [(dot, width, opacity, color) for width, opacity in halo]))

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

    def flash_on_arrival(self, kind, start, flash, offset=0, attrs=""):
        slot = f"<!--{len(self.flashes)}-->"
        self.flashes.append((kind, slot, flash, offset))
        self.body[start:] = [f"<g{attrs}>", slot, *self.body[start:], "</g>"]

    def schedule_loop(self, order, seed, first, pause=(4, 9)):
        rng, remaining, at, count, arrivals = random.Random(seed), {}, 0, 0, []
        self.defs.append(f'<g>{cue("playing", f"{num(first - LEAD_IN)}s;loop.end", TRAIL_LOOP, "loop")}</g>')
        while True:
            kind = order[count % len(order)]
            pool = remaining.get(kind) or [target for target in self.targets if target[0] == kind]
            _, way, parts, duration, color = pool.pop(rng.randrange(len(pool)))
            remaining[kind] = pool
            travel = path_length(way) / SPEED
            if at + travel + duration > TRAIL_LOOP - 1:
                break
            turn = SimpleNamespace(lines=[], lamps=[], end=0)
            self.comet(way, 0, color=color, turn=turn)
            for part in parts:
                self.comet(part, travel, duration, color, lamp=len(parts) == 1, turn=turn)
            start = cue("go", f"loop.begin+{num(at)}s", turn.end)
            for layer, comets in ((self.lines, turn.lines), (self.lamps, turn.lamps)):
                layer.append(f'<g class="turn">{start}{"".join(comets)}</g>')
            arrivals.append((kind, at + travel + duration))
            at += travel + duration + rng.uniform(*pause)
            count += 1
        self.cue_flashes(arrivals)

    def cue_flashes(self, arrivals):
        for kind, slot, (name, frames, duration), offset in self.flashes:
            begins = ";".join(f"loop.begin+{num(end + offset)}s" for arrived, end in arrivals if arrived == kind)
            self.body[self.body.index(slot)] = cue(name, begins, duration) if begins else ""
            if begins and name not in self.played:
                self.played.add(name)
                steps = " ".join(f"{seconds / duration * 100:.1f}% {{ {style} }}" for seconds, style in frames)
                self.animate(f"      .{name} {{ animation: {name} {duration}s step-end; }}", f"    @keyframes {name} {{ {steps} }}")

    def svg(self, title, description=""):
        unit, x, y = self.unit, self.grid_x % self.unit, (self.grid_y - self.top) % self.unit
        inset, cell = num(GRID_WIDTH / 2), unit - GRID_WIDTH
        motion = CSS_MOTION + "\n".join(self.motion)
        keyframes = CSS_KEYFRAMES + "\n".join(self.keyframes)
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
