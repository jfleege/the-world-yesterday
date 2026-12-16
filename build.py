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


REUSE = {
    "CC-BY-4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC-BY-SA-4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
}


def https_link(value):
    url = urlsplit(value)
    if url.scheme != "https" or not url.hostname or url.username or url.password:
        raise ValueError("Credits must use ordinary HTTPS links")
    return escape(value)


def required_text(record, key):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Full translation requires {key}")
    return value


def translation_credit(translation, primary):
    author, title, language = (required_text(primary, key) for key in ("author", "title", "language"))
    translator = required_text(translation, "translator")
    kind = required_text(translation, "reuse")
    evidence = https_link(required_text(translation, "evidence_url"))
    if kind not in REUSE and kind != "permission":
        raise ValueError("Full translations require adaptation-compatible rights or permission")
    reuse = ('Republished in translation with permission.' if kind == "permission" else
             f'Original text: <a rel="license" href="{REUSE[kind]}">{kind}</a>.')
    if kind == "CC-BY-SA-4.0":
        reuse += f' English translation: <a rel="license" href="{REUSE[kind]}">{kind}</a>.'
    return (f'Translated into English by {escape(translator)} from '
            f'<cite>{escape(title)}</cite> ({escape(language)}), by {escape(author)} '
            f'for {escape(primary["label"])}. {reuse} '
            f'<a href="{evidence}">Reuse source</a>.')


def story_content(story, primary, sample=True):
    if "translation" not in story:
        return ("Sample English brief" if sample else "English brief", "Read the brief",
                [story["brief"], *story.get("context", [])],
                "This English brief summarizes reporting from the sources below. It is not a full translation of the original article.")
    translation = story["translation"]
    paras = translation.get("paragraphs")
    if not isinstance(paras, list) or not paras or not all(isinstance(p, str) and p.strip() for p in paras):
        raise ValueError("Full translation requires nonempty text paragraphs")
    return ("Full English translation", "Read the translation", paras, translation_credit(translation, primary))


def build(output: Path, edition_path: Path = ROOT / "content/sample-edition.json") -> None:
    edition = json.loads(edition_path.read_text())
    stamp = date.fromisoformat(edition["date"])
    stories = edition["stories"]
    sample = edition.get("sample", True)
    countries = json.loads((ROOT / "content/countries.json").read_text())
    by_code = {country["code"]: country for country in countries}
    if len(by_code) != len(countries):
        raise ValueError("Duplicate code in the country directory")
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
        if code not in by_code or story["region"] != by_code[code]["region"]:
            raise ValueError(f"Story does not match directory entry: {code}")
        story["href"] = f"briefs/{stamp.isoformat()}/{code.lower()}.html"
        primary, *rest = story["sources"]
        credits = []
        for source in (primary, *rest):
            source_url = https_link(source["url"])
            label = " · ".join(source[k] for k in ("label", "author", "published", "language") if source.get(k))
            credits.append(f'<li>{escape(label)}<br><a href="{source_url}">Read the original ↗</a></li>')
        byline = (f'Original reporting by {primary["author"]} for {primary["label"]}'
                  if primary.get("author") else f'Original source: {primary["label"]}')
        if primary.get("published"):
            byline += f' · {primary["published"]}'
        mode, action, paragraphs, acknowledgement = story_content(story, primary, sample)
        story["action"] = action
        body = "".join(f"<p>{escape(p)}</p>" for p in paragraphs)
        files[story["href"]] = render(brief, **common, ROOT="../../", BYLINE=escape(byline),
                                      BODY=body, SOURCES="".join(credits), MODE=mode,
                                      ACKNOWLEDGEMENT=acknowledgement, **{
                                          key.upper(): escape(story[key]) for key in ("title", "country", "region", "topic")
                                      })
    # Escape '<' so text cannot close the JSON script element.
    cards = [{key: story[key] for key in ("code", "country", "region", "topic", "title", "brief", "href", "action")}
             for story in stories]
    payload = json.dumps(cards, ensure_ascii=False).replace("<", "\\u003c")
    files["index.html"] = render((ROOT / "templates/home.html").read_text(), **common, ROOT="", STORIES=payload, EDITION_NOTE=("This sample edition illustrates the layout. These stories are not verified national rankings." if sample else "This edition features selected stories from monitored local publishers, not a ranking of national readership."), COUNTRIES=json.dumps(countries, ensure_ascii=False).replace("<", "\\u003c"))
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
    parser.add_argument("--edition", type=Path, default=ROOT / "content/sample-edition.json")
    args = parser.parse_args()
    build(ROOT if args.pages else ROOT / "dist", args.edition)
