"""Build a standalone Monday demo from the local SCO installation."""

import json
import os
from pathlib import Path
import shutil
import sys
import zipfile
from urllib.request import urlopen

from iris.planner import expiry_first, optimize


def export(output):
    port = os.getenv("DRYSHIFT_PORT", "8094")
    with urlopen(f"http://127.0.0.1:{port}/api/board", timeout=30) as response:
        board = json.load(response)
    if board["weather"]["mode"] != "replay":
        raise ValueError("Select Monday replay in the dashboard first")
    lots = board["lots"]
    exposed = [lot for lot in lots if lot["exposed"]]
    positions = {lot["id"]: i for i, lot in enumerate(lots)}

    def policy_pair(spaces, minutes):
        return [
            [positions[uid] for uid in policy(exposed, spaces, minutes)]
            for policy in (optimize, expiry_first)
        ]

    plans = [
        [policy_pair(slots, minutes) for minutes in range(121)] for slots in range(41)
    ]
    web = Path(__file__).parent / "web"
    output.mkdir(exist_ok=True, parents=True)
    for name in [
        "app.js",
        "map.js",
        "replay.js",
        "style.css",
        "geist.woff2",
        "OFL.txt",
    ]:
        shutil.copyfile(web / name, output / name)
    html = (web / "index.html").read_text()
    banner = """<body data-demo>
    <div class="demo">Interactive SCO snapshot · Monday replay only ·
    <a href="https://github.com/himanshu748/dryshift">Run with live weather</a></div>"""
    (output / "index.html").write_text(html.replace("<body>", banner))
    (output / "monday.json").write_text(
        json.dumps({"board": board, "plans": plans}, separators=(",", ":"))
    )
    (output / ".nojekyll").touch()
    with zipfile.ZipFile(Path(__file__).parent / "data/crunchco.zip") as source:
        (output / "DATA_LICENSE.txt").write_bytes(source.read("LICENSE"))
    shutil.copyfile(Path(__file__).parent / "LICENSE", output / "LICENSE")


if __name__ == "__main__":
    export(Path(sys.argv[1]))
