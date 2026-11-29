"""Scan apps/<folder>/ and write apps.json, which the homepage reads to list the apps.

Each app folder needs an index.html (or at least one .html file). The title, author and
one-line description are read from <title>, <meta name="author"> and
<meta name="description"> in that file. Folders starting with "_" are skipped.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPS = ROOT / "apps"
NAME_OK = re.compile(r"^[A-Za-z]+-[A-Za-z0-9]+$")   # YourName-AppName


def meta(text, name):
    for tag in re.findall(r"<meta\b[^>]*>", text, flags=re.I):
        attrs = dict((k.lower(), v) for k, _, v in re.findall(r'(\w+)\s*=\s*(["\'])(.*?)\2', tag, flags=re.S))
        if attrs.get("name", "").lower() == name:
            return html.unescape(attrs.get("content", "")).strip()
    return ""


apps = []
for folder in sorted(p for p in APPS.iterdir() if p.is_dir()) if APPS.exists() else []:
    if folder.name.startswith(("_", ".")):
        continue
    page = folder / "index.html"
    if not page.exists():
        pages = sorted(folder.glob("*.html"))
        if not pages:
            continue
        page = pages[0]
    text = page.read_text(encoding="utf-8", errors="ignore")[:50000]
    m = re.search(r"<title[^>]*>(.*?)</title>", text, flags=re.I | re.S)
    title = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip() if m else ""
    author = meta(text, "author") or re.sub(r"(?<=[a-z])(?=[A-Z])", " ", folder.name.split("-")[0])
    apps.append({
        "folder": folder.name,
        "url": f"apps/{folder.name}/{page.name}",
        "title": title or folder.name.replace("-", " "),
        "author": author,
        "description": meta(text, "description"),
        "name_ok": bool(NAME_OK.match(folder.name)),
    })

(ROOT / "apps.json").write_text(json.dumps(apps, indent=2), encoding="utf-8")
print(f"Listed {len(apps)} apps")
