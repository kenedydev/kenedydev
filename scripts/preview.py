import argparse
import base64
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

import websocket
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PAGE = """<!doctype html><meta charset="utf-8"><style>
*{{box-sizing:border-box}}
body{{margin:0;background:{background};font:16px/1.5 sans-serif}}
main{{width:{width}px}}
p{{margin:0 0 16px}}
img{{max-width:100%;box-sizing:content-box;border-style:none}}
</style><main>{readme}</main>"""
MEASURE = """(async () => {
  const images = [...document.images];
  await Promise.all(images.map(image => image.decode().catch(() => {})));
  const broken = images.filter(image => !image.naturalWidth).map(image => image.src);
  return JSON.stringify([document.querySelector('main').scrollHeight, broken]);
})()"""


def parse_options():
    parser = argparse.ArgumentParser(description="Capture a local preview of the profile page.")
    parser.add_argument("out", type=Path, help="PNG file to write")
    parser.add_argument("--root", type=Path, default=ROOT, help="folder with README.md and assets/")
    parser.add_argument("--phone", action="store_true", help="use a phone window")
    parser.add_argument("--width", type=int, help="width of the README column in pixels")
    parser.add_argument("--light", action="store_true", help="use the light theme")
    motion = parser.add_mutually_exclusive_group()
    motion.add_argument("--still", action="store_true", help="show the page without motion")
    motion.add_argument("--live", action="store_true", help="let the page play until each time, to see the recurring trails and glitch")
    parser.add_argument("--times", type=lambda text: [float(t) for t in text.split(",")], default=[5.0],
                        help="seconds to capture, side by side, such as 0.4,0.8,1.2")
    options = parser.parse_args()
    options.width = options.width or (293 if options.phone else 846)
    return options


def freeze(svg, seconds, still, live):
    if live:
        return svg
    svg = re.sub(r"<set [^>]*/>", "", svg)
    if still:
        return svg.replace("prefers-reduced-motion: no-preference", "min-width: 99999px")
    svg = svg.replace("</style>", "*{animation-play-state:paused!important}</style>", 1)
    return re.sub(r"--d:(-?[\d.]+)s", lambda m: f"--d:{float(m[1]) - seconds:.3f}s", svg)


def start_browser(profile):
    command = [os.environ.get("CHROMIUM", "chromium"), "--headless=new", f"--user-data-dir={profile}",
               "--remote-debugging-port=0", "--remote-allow-origins=*", "about:blank"]
    return subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def connect(profile):
    port_file = profile / "DevToolsActivePort"
    for _ in range(400):
        if port_file.exists() and port_file.read_text():
            break
        time.sleep(.05)
    else:
        raise SystemExit("Chromium did not start")
    port = port_file.read_text().split()[0]
    tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json"))
    page = next(tab for tab in tabs if tab["type"] == "page")
    socket, last_id = websocket.create_connection(page["webSocketDebuggerUrl"]), 0

    def call(method, **params):
        nonlocal last_id
        last_id += 1
        socket.send(json.dumps({"id": last_id, "method": method, "params": params}))
        while True:
            reply = json.loads(socket.recv())
            if reply.get("id") == last_id:
                if "error" in reply:
                    raise SystemExit(f"{method}: {reply['error']}")
                return reply["result"]

    return call


def write_page(folder, options, seconds):
    (folder / "assets").mkdir(parents=True)
    for file in (options.root / "assets").glob("*.svg"):
        (folder / "assets" / file.name).write_text(freeze(file.read_text(), seconds, options.still, options.live))
    page = PAGE.format(background="#fff" if options.light else "#0d1117", width=options.width,
                       readme=(options.root / "README.md").read_text())
    (folder / "page.html").write_text(page)


def capture(folder, options, seconds, call):
    window, density = (390, 2) if options.phone else (1440, 1)
    call("Emulation.setDeviceMetricsOverride", width=window, height=4000 if options.live else 1000, deviceScaleFactor=density, mobile=False)
    call("Page.navigate", url=f"file://{folder}/page.html")
    time.sleep(seconds if options.live else .6)
    result = call("Runtime.evaluate", expression=MEASURE, awaitPromise=True)
    height, broken = json.loads(result["result"]["value"])
    if broken:
        raise SystemExit(f"broken images: {broken}")
    clip = {"x": 0, "y": 0, "width": options.width, "height": height, "scale": 1}
    png = call("Page.captureScreenshot", captureBeyondViewport=True, clip=clip)["data"]
    return Image.open(io.BytesIO(base64.b64decode(png))).convert("RGB")


def side_by_side(shots, gap=8):
    width, height = shots[0].size
    sheet = Image.new("RGB", ((width + gap) * len(shots) - gap, height), "#666")
    for i, shot in enumerate(shots):
        sheet.paste(shot, (i * (width + gap), 0))
    return sheet


def main():
    options = parse_options()
    folder = Path(tempfile.mkdtemp())
    browser = start_browser(folder / "profile")
    try:
        call = connect(folder / "profile")
        shots = []
        for i, seconds in enumerate(options.times):
            write_page(folder / str(i), options, seconds)
            shots.append(capture(folder / str(i), options, seconds, call))
    finally:
        browser.terminate()
        browser.wait()
        shutil.rmtree(folder, ignore_errors=True)
    options.out.parent.mkdir(parents=True, exist_ok=True)
    side_by_side(shots).save(options.out)


if __name__ == "__main__":
    main()
