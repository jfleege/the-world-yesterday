"""Build the static sample edition with no dependencies or network access."""

import argparse
import json
import re
from datetime import date
from html import escape
from pathlib import Path
from shutil import copytree
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent


def build(output: Path) -> None:
    edition = json.loads((ROOT / "content/sample-edition.json").read_text())
    stamp = date.fromisoformat(edition["date"])
    stories = edition["stories"]
    files = {}
    ids = set()

    def render(template, **data):
        return re.sub(r"@@([A-Z_]+)@@", lambda m: data[m[1]], template)

    common = {"DATE": stamp.isoformat(), "DATE_LABEL": f"{stamp:%B} {stamp.day}, {stamp.year}"}
    brief = (ROOT / "templates/brief.html").read_text()
    for story in stories:
        code = story["code"]
        if not re.fullmatch(r"[A-Z]{2}", code) or code in ids:
            raise ValueError(f"Invalid or duplicate country code: {code}")
        ids.add(code)
        story["href"] = f"briefs/{stamp.isoformat()}/{code.lower()}.html"
        primary, *rest = story["sources"]
        credits = []
        for source in (primary, *rest):
            url = urlsplit(source["url"])
            if url.scheme != "https" or not url.hostname or url.username or url.password:
                raise ValueError("Sources must be ordinary HTTPS publisher links")
            label = " · ".join(source[k] for k in ("label", "author", "published", "language") if source.get(k))
            credits.append(f'<li>{escape(label)}<br><a href="{escape(source["url"])}">Read the original ↗</a></li>')
        byline = (f'Original reporting by {primary["author"]} for {primary["label"]}'
                  if primary.get("author") else f'Original source: {primary["label"]}')
        if primary.get("published"):
            byline += f' · {primary["published"]}'
        body = "".join(f"<p>{escape(p)}</p>" for p in [story["brief"], *story.get("context", [])])
        files[story["href"]] = render(brief, **common, ROOT="../../", BYLINE=escape(byline),
                                      BODY=body, SOURCES="".join(credits), **{
                                          key.upper(): escape(story[key]) for key in ("title", "country", "region", "topic")
                                      })
    # Escape '<' so text cannot close the JSON script element.
    payload = json.dumps(stories, ensure_ascii=False).replace("<", "\\u003c")
    files["index.html"] = render((ROOT / "templates/home.html").read_text(), **common, ROOT="", STORIES=payload)
    for name, html in files.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding="utf-8")
    if output.resolve() != ROOT:
        copytree(ROOT / "assets", output / "assets", dirs_exist_ok=True)
    print(f"Built homepage and {len(stories)} briefs in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", action="store_true", help="Generate pages in the repository root for GitHub Pages")
    build(ROOT if parser.parse_args().pages else ROOT / "dist")
