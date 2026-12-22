import sys
from html import escape
from pathlib import Path

import content
from page import PHONE, WIDE, draw_page

ROOT = Path(__file__).resolve().parent.parent
PHONE_MAX_WINDOW = 1011


def attribute(text):
    return escape(text, quote=False).replace('"', "&quot;")


def picture(name, alt, url=None):
    lines = ["<picture>",
             f'  <source media="(max-width: {PHONE_MAX_WINDOW}px)" srcset="./assets/{name}{PHONE.suffix}.svg">',
             f'  <img src="./assets/{name}{WIDE.suffix}.svg" width="100%" align="top" alt="{attribute(alt)}">',
             "</picture>"]
    if url:
        lines = [f'<a href="{attribute(url)}">', *(f"  {line}" for line in lines), "</a>"]
    return "".join(f"  {line}\n" for line in lines)


def readme():
    pictures = [picture("top", f"{content.TOP_TITLE}. {content.ALT_ABOUT}"),
                picture("bia", content.ALT_BIA, content.BIA_URL),
                picture("unforget", content.ALT_UNFORGET),
                picture("how", content.ALT_HOW),
                *(picture(name, f"{label}: {value}", url) for name, label, value, url in content.CONTACTS)]
    return f'<p align="center">\n{"".join(pictures)}</p>\n'


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    for layout in (WIDE, PHONE):
        for name, svg in draw_page(layout).items():
            (assets / f"{name}{layout.suffix}.svg").write_text(svg)
    (out / "README.md").write_text(readme())


if __name__ == "__main__":
    main()
