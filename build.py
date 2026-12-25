"""Build the dashboard: template.html + a data file + photo.jpg -> one HTML file.

    python3 build.py                  # data.json (your real numbers) -> index.html
    python3 build.py --sample         # data.sample.json -> sample.html
"""
import base64
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sample = "--sample" in sys.argv[1:]
source = HERE / ("data.sample.json" if sample else "data.json")
target = HERE / ("sample.html" if sample else "index.html")

if not source.exists():
    sys.exit(f"{source.name} is missing. Run with --sample to use the sample data.")

data = json.loads(source.read_text(encoding="utf-8"))
page = (HERE / "template.html").read_text(encoding="utf-8")

photo = HERE / "photo.jpg"
if photo.exists():
    encoded = base64.b64encode(photo.read_bytes()).decode()
    page = page.replace(
        "</style>",
        f"#bg i{{background-image:url(data:image/jpeg;base64,{encoded})}}\n</style>",
        1,
    )
else:
    data["photoCredit"] = ""

# One key per line keeps the DATA object easy to find and replace by hand.
rows = (f"{json.dumps(k)}:{json.dumps(v, separators=(',', ':'), ensure_ascii=False)}" for k, v in data.items())
block = "{\n" + ",\n".join(rows) + "\n}"
page = page.replace("/*TITLE*/", html.escape(data["title"])).replace("/*DATA*/", block.replace("</", "<\\/"))

target.write_text(page, encoding="utf-8")
print(f"Wrote {target.name} ({len(page) // 1024} KB)")
