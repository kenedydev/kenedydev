import content
from geometry import CORNER_FACETS, num, path_length, round_corners
from lettering import glyph_rings, text_width
from scene import (BURST, CURSOR_BLINK, CURSOR_FIRST, CYAN, DIM_TEXT, GLITCH_AGAIN, GLITCH_CYCLE, GLITCH_FIRST, HOT_PINK,
                   PINK, SPEED, TEXT, TWITCH, Scene, cue, delay)

CYAN_TEXT, ROLE_PINK, CORE_PINK, GLITCH_PINK = "#00cfdb", "#ff8cc3", "#ffd3e6", "#ffd3e8"

HEADING_AT, PROJECT_AT, BODY_AT, LINE_DELAY = .9, 1.15, 1.25, .04
NAME_AT = [.95, 1.22, 1.08, 1.34, 1.16, 1.28]
NAME_FROM = ["left", "top", "bottom", "top", "bottom", "right"]
NAME_FILL_AT = [2.02, 2.3, 1.94, 2.16, 2.4, 2.08]
ROLE_AT, ROLE_FILL_AT, ROLE_GLOW_AT = 1.5, 2.24, 2.7

GLITCH_CUTS = [0, .1, .24, .36, .56, .68, .86, 1]
GLITCH_SHIFTS = [(0, -12, 0, 0, 0), (22, 0, -8, 0, 0), (0, 0, 38, 9, 0), (0, 10, 0, 0, 0), (-16, 0, -26, 0, -9), (0, -6, 0, 0, 0), (0, 18, 0, -7, 0)]

DIP = "dip", [(0, "opacity: .35"), (.07, "opacity: 1"), (.14, "opacity: .5"), (.24, "opacity: .8")], .3
FLARE = "flare", [(0, f"fill: {HOT_PINK}")], .5
FLICKER = "flicker", [(0, "opacity: .45"), (.06, "opacity: 1"), (.12, "opacity: .6")], .2


class Section(Scene):
    def __init__(self, layout, first_line, last_line, seed):
        top = 0 if first_line is None else layout.top + round(first_line * layout.unit)
        height = layout.top + round(last_line * layout.unit) - top
        super().__init__(layout.width, height, layout.unit, layout.left, layout.top, top, seed)
        self.layout = layout

    def line_y(self, line):
        return self.layout.top + line * self.layout.unit

    def baseline(self, line):
        return self.line_y(line) - self.layout.baseline_gap

    def column_x(self, column):
        return self.layout.left + column * self.layout.unit

    def name(self):
        word = self.layout.name_word
        for i, rings in enumerate(word.rings()):
            for j, ring in enumerate(rings):
                self.draw_ring(ring, "right" if j else NAME_FROM[i], NAME_AT[i] + j * .15, .5 if j else .75, kind=None if j else "name")
        reach = 52 * word.width / 812
        halos, faces = [], []
        for i, path in word.letters.items():
            timing = f'style="{delay(NAME_FILL_AT[i])}"'
            halos.append(f'<g class="on" {timing}>{word.glow(reach, (.75, .5, .34), PINK, [i])}</g>')
            faces.append(f'<path class="on" d="{path}" fill="{PINK}" {timing}/>')
        core = f'<g class="on" style="{delay(max(NAME_FILL_AT) + .12)}">{word.core(CORE_PINK, .8, .95)}</g>'
        burst = cue("burst", f"{GLITCH_FIRST}s;glitch.end+{num(GLITCH_CYCLE - BURST)}s", BURST, "glitch")
        twitch = cue("twitch", f"glitch.begin+{GLITCH_AGAIN}s", TWITCH)
        self.add(f'<g>{burst}{twitch}<g>{"".join(halos)}</g><g class="whole">{"".join(faces)}{core}</g>{self.name_glitch(word)}</g>')

    def name_glitch(self, word):
        x, y, width, height = word.x, word.y, word.width, word.height
        self.defs.append(f'<path id="n" d="{"".join(word.letters.values())}"/>')
        bands, last = [], len(GLITCH_SHIFTS) - 1
        for i, shifts in enumerate(GLITCH_SHIFTS):
            top = y + height * GLITCH_CUTS[i] - (6 if i == 0 else 0)
            bottom = y + height * GLITCH_CUTS[i + 1] + (6 if i == last else 0)
            self.defs.append(f'<clipPath id="c{i}"><rect x="{num(x - 60)}" y="{num(top)}" width="{num(width + 120)}" height="{num(bottom - top)}"/></clipPath>')
            bands.append(f'<g clip-path="url(#c{i})"><g class="b{i}" style="transform:translateX({shifts[-1]}px)"><use class="gc" href="#n" fill="{CYAN}"/>'
                         f'<use class="gw" href="#n" fill="{GLITCH_PINK}"/><use href="#n" fill="{PINK}"/></g></g>')
            steps = " ".join(f"{percent}% {{ transform: translateX({shift}px); }}" for percent, shift in zip((0, 21.7, 43.5, 69.6), shifts))
            self.animate(f"      .burst .b{i} {{ animation: b{i} {BURST}s step-end; }}", f"    @keyframes b{i} {{ {steps} }}")
        scanlines = "".join(f"M{num(x - 20)} {num(y + down)}h{num(width + 40)}" for down in range(2, int(height), 5))
        return (f'<g class="glitch">{"".join(bands)}<path d="{scanlines}" stroke="#000" stroke-opacity=".28" stroke-width="1.5"/>'
                 f'<g class="flash"><rect x="{num(x - 34)}" y="{num(y + height * .3)}" width="{num(width + 68)}" height="3" fill="#fff" opacity=".8"/>'
                 f'<rect x="{num(x + width * .45)}" y="{num(y + height * .3 + 8)}" width="{num(width * .4)}" height="6" fill="{CYAN}" opacity=".8"/></g></g>')

    def role(self):
        layout, word = self.layout, self.layout.role_word
        for i, rings in enumerate(word.rings()):
            wait = i * 7 % 10 * .045
            for j, ring in enumerate(rings):
                side = ("bottom" if i % 2 else "right") if j else ("bottom", "left", "bottom", "right")[i % 4]
                self.draw_ring(ring, side, ROLE_AT + wait + j * .12, .5, lamp=not j, kind=None if j else "role")
            if i in word.letters:
                self.add(f'<path class="on" d="{word.letters[i]}" fill="{ROLE_PINK}" style="{delay(ROLE_FILL_AT + wait)}"/>')
        timing = f'style="{delay(ROLE_GLOW_AT)}"'
        reach = 20 * layout.name_word.width / 812
        cursor_width, cursor_height = layout.cursor
        self.body.insert(0, f'<g class="on" {timing}>{word.glow(reach, (.95, .6, .35), PINK)}</g>')
        self.add(f'<g class="on" {timing}>{word.core("#ffffff", .5, 1)}</g>')
        blink = cue("off", f"{CURSOR_FIRST}s;cursor.end+{CURSOR_BLINK}s", CURSOR_BLINK, "cursor")
        self.add(f'<g class="on" {timing}><rect x="{num(layout.right - cursor_width)}" y="{num(word.baseline - cursor_height)}" '
                 f'width="{cursor_width}" height="{cursor_height}" fill="{PINK}">{blink}</rect></g>')

    def heading(self, title, line):
        layout, y = self.layout, self.line_y(line)
        left, unit, marker = layout.left, layout.unit, layout.marker
        x = self.column_x(layout.bracket_column)
        if layout.side_column:
            end = y + layout.heading_rows * unit - unit / 2
            way = [(-40, y - unit), (left - unit, y - unit), (left - unit, y), (left, y)]
        else:
            end = y + 2 * unit
            way = [(-40, y), (left, y)]
        bracket = round_corners([(left, y), (x, y), (x, end)], unit)
        done = self.draw_wire(bracket, way, HEADING_AT, path_length(bracket) / SPEED, .85, layout.thin, "bracket")
        start = len(self.body)
        for i, part in enumerate(title):
            self.text(part, left - layout.heading_size * .04, y + 2 * unit + i * layout.heading_leading, layout.heading_size, done - .1 + i * .08, font="saira")
        self.flash_on_arrival("bracket", start, DIP)
        start = len(self.body)
        self.add(f'<rect class="on" x="{num(x - marker / 2)}" y="{num(end - marker / 2)}" width="{marker}" height="{marker}" style="{delay(done)}"/>')
        self.flash_on_arrival("bracket", start, FLARE, attrs=f' fill="{PINK}"')
        return done + .1

    def project(self, title, line, notes, site=None):
        layout, y = self.layout, self.line_y(line)
        size = layout.project_size
        x = left = self.column_x(layout.text_column) - size * .05
        for i, c in enumerate(title):
            if c != " ":
                for j, ring in enumerate(glyph_rings(c, x, y, size, "saira", steps=2)):
                    self.draw_ring(ring, ("top", "right", "bottom")[i % 3], PROJECT_AT - .3 + i * .05 + j * .05, .35, lamp=False, kind=None if j else "project")
            x += text_width(c, size, "saira")
        start = len(self.body)
        self.text(title, left, y, size, PROJECT_AT + .3, font="saira")
        self.flash_on_arrival("project", start, DIP)
        if site:
            self.link(site, layout.right - text_width(site, layout.text_size), line, PROJECT_AT + .25, layout.text_size)
        for i, (row, note) in enumerate(notes):
            self.label(note, row, PROJECT_AT + .1 + i * LINE_DELAY, layout.bracket_column)

    def label(self, text, line, at, end_column, fill=DIM_TEXT):
        self.text(text, self.layout.left, self.baseline(line), self.layout.text_size, at, fill, limit=self.column_x(end_column))

    def rows(self, lines, line, at, fill=TEXT):
        layout = self.layout
        self.paragraph(lines, self.column_x(layout.text_column), self.baseline(line), layout.text_size, layout.unit, at, LINE_DELAY, fill)

    def subtitle(self, text, line, at):
        size = self.layout.subtitle_size
        self.text(text, self.column_x(self.layout.text_column) - size * .04, self.baseline(line), size, at, font="saira")

    def link(self, text, x, line, at, size, font="mono"):
        layout, y = self.layout, self.line_y(line)
        end = x + text_width(text, size, font)
        start = len(self.body)
        self.text(text, x, self.baseline(line), size, at, font=font)
        self.flash_on_arrival("link", start, FLICKER)
        self.draw_wire([(end, y), (x, y)], [(layout.width + 40, y), (end, y)], at - .1, .35, .9, layout.thin, "link")

    def branch(self, items, line, arrive):
        layout, unit, duration = self.layout, self.layout.unit, .4
        x, top, bottom = self.column_x(layout.text_column), self.line_y(line - 1), self.line_y(line - 1 + sum(map(len, items)))
        way = round_corners([(-40, top - unit), (x, top - unit), (x, top)], unit)[:-1]
        self.draw_wire([(x, top), (x, bottom)], way, arrive, duration, .7, layout.thin, "branch")
        row = 0
        for item in items:
            y = top + (row + .5) * unit
            at = arrive + duration * (y - top) / (bottom - top)
            self.trail([(x, y), (x + layout.tick, y)], at, .06, PINK, .7, 1, layout.thin, comet=False)
            start = len(self.body)
            self.paragraph(item, x + layout.list_inset, self.baseline(line + row), layout.text_size, unit, at + .1, LINE_DELAY)
            self.flash_on_arrival("branch", start, FLICKER, at - arrive - duration)
            row += len(item)

    def cycle(self, line, arrive):
        layout = self.layout
        steps_line = line + layout.cycle_drop
        x = self.column_x(layout.text_column + 2)
        widths = [text_width(step, layout.text_size) for step in content.STEPS]
        lefts = self.step_positions(widths, x)
        steps_at, duration = self.cycle_track(line, steps_line, x, lefts[0], arrive)
        self.cycle_labels(line, steps_line, x, lefts, widths, arrive, steps_at, duration)
        self.ai_lane(line, steps_line + layout.lane_drop, x, arrive + .2)

    def step_positions(self, widths, x):
        layout = self.layout
        if layout.side_column:
            return [x + i * layout.step_columns * layout.unit - width / 2 for i, width in enumerate(widths)]
        first = x - widths[0] / 2
        gap = (layout.right - layout.thick * 3 - first - sum(widths)) / 3
        return [first + sum(widths[:i]) + gap * i for i in range(len(widths))]

    def cycle_track(self, line, steps_line, x, first_step, arrive):
        layout, unit, thick, right = self.layout, self.layout.unit, self.layout.thick, self.layout.right
        split_y, steps_y, return_y = self.line_y(line), self.line_y(steps_line), self.line_y(steps_line + layout.loop_rows)
        start_y = split_y + thick * 1.5
        down_tip_y = self.line_y(steps_line - 1) - layout.thin
        up_tip_y = steps_y + unit * .32
        loop = round_corners([(x, steps_y), (right, steps_y), (right, return_y), (x, return_y), (x, up_tip_y + 1)], unit)
        track, turn = [(x, start_y), *loop], CORNER_FACETS + 2
        way = [(layout.width + 40, split_y), (x, split_y), (x, start_y)]
        duration = path_length(track) / SPEED
        steps_at = arrive + path_length(track[:2]) / SPEED
        turn_at = arrive + path_length(track[:turn + 1]) / SPEED
        self.trail(way, arrive - path_length(way) / SPEED)
        self.trail([(x, start_y), (x, down_tip_y)], arrive, (down_tip_y - start_y) / SPEED, PINK, 1, 1, thick, comet=False)
        self.trail([(first_step, steps_y), *loop[1:turn]], steps_at, turn_at - steps_at, PINK, 1, 1, thick, comet=False)
        self.trail(track[turn:], turn_at, arrive + duration - turn_at, PINK, .7, 1, thick, comet=False)
        self.arrowhead(x, down_tip_y, -1, steps_at, 1)
        self.arrowhead(x, up_tip_y, 1, arrive + duration, .8)
        self.comet(track, arrive, duration)
        self.targets.append(("track", way, [track], duration, PINK))
        return steps_at, duration

    def arrowhead(self, x, y, wing_side, at, rest):
        barb = self.layout.text_size * .42
        wing_y = y + wing_side * barb
        self.trail([(x - barb, wing_y), (x, y), (x + barb, wing_y)], at, .1, PINK, rest, 1, self.layout.thick, comet=False)

    def cycle_labels(self, line, steps_line, x, lefts, widths, arrive, steps_at, duration):
        layout, size, y = self.layout, self.layout.text_size, self.baseline(steps_line)
        start = len(self.body)
        self.text(content.SPLIT, lefts[0], self.baseline(line), size, arrive - .1)
        self.flash_on_arrival("track", start, FLICKER, -duration)
        for step, left, width in zip(content.STEPS, lefts, widths):
            at = steps_at + max(0, left + width / 2 - x) / SPEED
            start = len(self.body)
            self.text(step, left, y, size, at)
            self.flash_on_arrival("track", start, FLICKER, at - arrive - duration)
        half, middle = size * .2, y - size * .27
        for left, width, following in zip(lefts, widths, lefts[1:]):
            tip = (left + width + following) / 2
            chevron = [(tip - half * .6, middle - half), (tip + half * .6, middle), (tip - half * .6, middle + half)]
            self.trail(chevron, steps_at + (tip - x) / SPEED, .08, PINK, 1, 1, layout.thick - .5, comet=False)
        retry = [" ".join(content.RETRY)] if layout.side_column else content.RETRY
        retry_line = steps_line + (layout.lane_drop + layout.loop_rows + 2 - len(retry)) / 2
        start = len(self.body)
        self.paragraph(retry, x + layout.unit, self.baseline(retry_line), size, layout.unit, arrive + duration * .8, LINE_DELAY)
        self.flash_on_arrival("track", start, FLICKER, -.3)

    def ai_lane(self, line, lane_line, crossing, arrive):
        layout, unit = self.layout, self.layout.unit
        x, top, y = self.column_x(layout.text_column), self.line_y(line - 1), self.line_y(lane_line)
        end, gap = layout.right - unit, unit * .36
        lane = round_corners([(x, top), (x, y), (end, y)], unit)
        way = [(x, self.top - 40), (x, top)] if layout.side_column else [(-40, top), (x, top)]
        duration = path_length(lane) / SPEED
        before, after = [*lane[:-1], (crossing - gap, y)], [(crossing + gap, y), (end, y)]
        self.trail(way, arrive - path_length(way) / SPEED, color=CYAN)
        self.trail(before, arrive, path_length(before) / SPEED, CYAN, .8, 1, layout.thin, comet=False)
        self.trail(after, arrive + (path_length(before) + 2 * gap) / SPEED, path_length(after) / SPEED, CYAN, .8, 1, layout.thin, comet=False)
        self.comet(lane, arrive, duration, CYAN)
        self.targets.append(("ai", way, [lane], duration, CYAN))
        start = len(self.body)
        self.label(content.AI, line + (layout.cycle_drop if layout.side_column else -2), arrive + .1, layout.bracket_column, CYAN_TEXT)
        self.flash_on_arrival("ai", start, FLICKER, -duration)
