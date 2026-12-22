from types import SimpleNamespace

import content
from lettering import NeonWord, wrap_evenly
from scene import DIM_TEXT, PALE_PINK
from sections import BODY_AT, LINE_DELAY, Section

WIDE = SimpleNamespace(
    suffix="", side_column=True,
    width=846, unit=28, left=31, top=3, columns=28, bracket_column=9, text_column=10,
    name_line=6, role_line=9, role_rise=9, role_width=356, role_inset=36, cursor=(28, 6),
    heading_size=50, heading_leading=47, project_size=35, subtitle_size=23, text_size=20, link_size=27,
    baseline_gap=9, marker=10, thin=2, thick=3, tick=14, list_inset=28,
    about_line=12, heading_rows=4, work_rows=2, section_gap=3, project_gap=3,
    cycle_drop=2, lane_drop=1, loop_rows=4, step_columns=5, contact_column=10, bottom_rows=2)
PHONE = SimpleNamespace(
    suffix="-phone", side_column=False,
    width=548, unit=38, left=27, top=27, columns=13, bracket_column=13, text_column=0,
    name_line=2, role_line=4, role_rise=0, role_width=250, role_inset=34, cursor=(24, 5),
    heading_size=58, heading_leading=0, project_size=42, subtitle_size=30, text_size=26.25, link_size=30,
    baseline_gap=12, marker=14, thin=2, thick=3, tick=18, list_inset=38,
    about_line=6, heading_rows=4, work_rows=4, section_gap=2, project_gap=3,
    cycle_drop=2, lane_drop=1, loop_rows=5, contact_column=4, bottom_rows=1.5)

for layout in (WIDE, PHONE):
    layout.right = layout.left + layout.columns * layout.unit
    layout.name_word = NeonWord(content.NAME, "audiowide", layout.right - layout.left, layout.left, layout.top + layout.name_line * layout.unit)
    layout.role_word = NeonWord(content.ROLE, "bruno", layout.role_width, layout.right - layout.role_inset - layout.role_width,
                                layout.top + layout.role_line * layout.unit - layout.role_rise)


def wrap_in_column(layout, text, inset=0):
    column = layout.right - layout.left - layout.text_column * layout.unit
    return wrap_evenly(text, column + 1 - inset, layout.text_size)


def wrap_texts(layout):
    return SimpleNamespace(
        about=wrap_in_column(layout, content.ABOUT),
        study=wrap_in_column(layout, content.STUDY),
        bia=wrap_in_column(layout, content.BIA),
        bia_prize=content.BIA_PRIZE if layout.side_column else wrap_in_column(layout, " ".join(content.BIA_PRIZE)),
        bia_list=[wrap_in_column(layout, item, layout.list_inset) for item in content.BIA_LIST],
        unforget=wrap_in_column(layout, content.UNFORGET),
        unforget_idea=content.UNFORGET_IDEA_WIDE if layout.side_column else content.UNFORGET_IDEA_PHONE,
        unforget_origin=wrap_in_column(layout, content.UNFORGET_ORIGIN))


def place_rows(layout, texts):
    rows = SimpleNamespace(about=layout.about_line)
    rows.study = rows.about + layout.heading_rows + len(texts.about) + 1
    rows.work = rows.study + len(texts.study) - 1 + layout.section_gap
    rows.bia = rows.work + layout.work_rows
    if layout.side_column:
        place_wide_projects(layout, texts, rows)
    else:
        place_phone_projects(layout, texts, rows)
    rows.how = max(rows.unforget_text + len(texts.unforget) - 1, rows.unforget_notes[-1][0]) + layout.section_gap
    rows.split = rows.how + layout.heading_rows + (0 if layout.side_column else 2)
    rows.contact = rows.split + layout.cycle_drop + layout.loop_rows + layout.section_gap
    rows.links = [rows.contact + layout.heading_rows + 2 * i for i in range(len(content.CONTACTS))]
    rows.cuts = [None, *(line - 1.5 for line in (rows.work, rows.unforget, rows.how, rows.contact)),
                 *(line + .5 for line in rows.links[:-1]), rows.links[-1] + layout.bottom_rows]
    return rows


def place_wide_projects(layout, texts, rows):
    project, stack = content.BIA_NOTES_WIDE
    rows.bia_text = rows.bia + 2
    place_bia_details(layout, texts, rows)
    rows.bia_notes = [*enumerate(project, rows.bia_text), *enumerate(stack, rows.bia_prize)]
    since, stack, repository = content.UNFORGET_NOTES_WIDE
    rows.unforget_idea = rows.unforget + 2
    place_unforget_details(texts, rows)
    rows.unforget_notes = [*enumerate(since, rows.unforget_idea), *enumerate(stack, rows.unforget_text),
                           *enumerate(repository, rows.unforget_text + len(stack) + 1)]


def place_phone_projects(layout, texts, rows):
    rows.bia_notes = [*enumerate(content.BIA_NOTES_PHONE, rows.bia + 2)]
    rows.bia_text = rows.bia_notes[-1][0] + 2
    place_bia_details(layout, texts, rows)
    notes = [line for note in content.UNFORGET_NOTES_PHONE for line in wrap_in_column(layout, note)]
    rows.unforget_notes = [*enumerate(notes, rows.unforget + 2)]
    rows.unforget_idea = rows.unforget_notes[-1][0] + 2
    place_unforget_details(texts, rows)


def place_bia_details(layout, texts, rows):
    rows.bia_prize = rows.bia_text + len(texts.bia) + 1
    rows.bia_list_title = rows.bia_prize + len(texts.bia_prize) + 1
    rows.bia_list = rows.bia_list_title + 1
    rows.unforget = rows.bia_list + sum(map(len, texts.bia_list)) - 1 + layout.project_gap


def place_unforget_details(texts, rows):
    rows.unforget_origin = rows.unforget_idea + len(texts.unforget_idea)
    rows.unforget_text = rows.unforget_origin + len(texts.unforget_origin) + 1


def draw_top(section, texts, rows):
    section.name()
    section.role()
    section.rows(texts.about, rows.about + section.layout.heading_rows, section.heading([content.ABOUT_HEADING], rows.about))
    section.rows(texts.study, rows.study, BODY_AT + LINE_DELAY * len(texts.about), DIM_TEXT)
    section.schedule_loop(["bracket", "name", "role", "bracket", "role"], seed=4, first=6.6)
    return section.svg(content.TOP_TITLE, content.ALT_ABOUT)


def draw_bia(section, texts, rows):
    section.heading([content.WORK_HEADING], rows.work)
    section.project(content.BIA_TITLE, rows.bia, rows.bia_notes, content.BIA_SITE)
    section.rows(texts.bia, rows.bia_text, BODY_AT)
    section.rows(texts.bia_prize, rows.bia_prize, BODY_AT + .15, PALE_PINK)
    section.subtitle(content.BIA_LIST_TITLE, rows.bia_list_title, BODY_AT + .15)
    section.branch(texts.bia_list, rows.bia_list, BODY_AT + .1)
    section.schedule_loop(["branch", "project", "bracket", "link"], seed=6, first=8.5)
    return section.svg(content.BIA_TITLE, content.ALT_BIA)


def draw_unforget(section, texts, rows):
    section.project(content.UNFORGET_TITLE, rows.unforget, rows.unforget_notes)
    section.rows(texts.unforget_idea, rows.unforget_idea, BODY_AT)
    section.rows(texts.unforget_origin, rows.unforget_origin, BODY_AT + LINE_DELAY, DIM_TEXT)
    section.rows(texts.unforget, rows.unforget_text, BODY_AT + .1)
    section.schedule_loop(["project"], seed=7, first=11, pause=(10, 15))
    return section.svg(content.UNFORGET_TITLE, content.ALT_UNFORGET)


def draw_how(section, rows):
    heading = content.HOW_HEADING_WIDE if section.layout.side_column else content.HOW_HEADING_PHONE
    section.cycle(rows.split, section.heading(heading, rows.how) + .1)
    section.schedule_loop(["track", "ai", "bracket"], seed=8, first=10.5)
    return section.svg(content.HOW_TITLE, content.ALT_HOW)


def draw_contact(section, rows, i):
    layout, (_, label, value, _) = section.layout, content.CONTACTS[i]
    if i == 0:
        section.heading([content.CONTACT_HEADING], rows.contact)
    at = BODY_AT + i * LINE_DELAY
    section.label(label, rows.links[i], at, layout.contact_column)
    section.link(value, section.column_x(layout.contact_column), rows.links[i], at + .1, layout.link_size, "saira")
    section.schedule_loop(["link"] if i else ["link", "bracket"], seed=9 + i, first=9 + i * 5.3, pause=(7 + i * 2, 13 + i * 3))
    return section.svg(f"{label}: {value}")


def draw_page(layout):
    texts = wrap_texts(layout)
    rows = place_rows(layout, texts)
    seeds = (11, 21, 31, 41, 51, 52, 53)
    sections = [Section(layout, first_line, last_line, seed)
                for first_line, last_line, seed in zip(rows.cuts, rows.cuts[1:], seeds)]
    top, bia, unforget, how, *contacts = sections
    images = {
        "top": draw_top(top, texts, rows),
        "bia": draw_bia(bia, texts, rows),
        "unforget": draw_unforget(unforget, texts, rows),
        "how": draw_how(how, rows),
    }
    for i, section in enumerate(contacts):
        name = content.CONTACTS[i][0]
        images[name] = draw_contact(section, rows, i)
    return images
