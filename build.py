"""Build a static reading edition with no dependencies or network access."""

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
    "ETALAB-2.0": "https://www.etalab.gouv.fr/licence-ouverte-open-licence",
    "PDL-1.0-JP": "https://www.digital.go.jp/en/resources/open_data/public_data_license_v1.0",
    "TW-MOI-OPEN": "https://www.moi.gov.tw/cp.aspx?n=10954",
    "DESTATIS-TERMS": "https://www.destatis.de/EN/Service/Legal-Notice/CopyrightGeneral.html",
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
            f'<a href="{evidence}">Reuse source</a>.' + (" " + escape(required_text(translation, "presentation_note")) if translation.get("presentation_note") else ""))


def story_content(story, primary, sample=True):
    if "translation" not in story and "full_english" not in story:
        return ("Coverage gap", "", [],
                "No full English article was cleared for this country in this edition.")
    if "full_english" in story:
        if "translation" in story or primary.get("language") != "English":
            raise ValueError("English-original mode requires one English source")
        original = story["full_english"]
        paragraphs = original.get("paragraphs")
        if (not isinstance(paragraphs, list) or not paragraphs or
                not all(isinstance(p, str) and p.strip() for p in paragraphs)):
            raise ValueError("An English original requires the complete article text")
        reuse = required_text(original, "reuse")
        if reuse not in REUSE:
            raise ValueError("English original must use supported reuse terms")
        evidence = https_link(required_text(original, "evidence_url"))
        author = escape(required_text(primary, "author"))
        source = escape(primary["label"])
        note = f'Reproduced in its original English from {source}, by {author}. '
        note += f'Original text: <a rel="license" href="{REUSE[reuse]}">{reuse}</a>. '
        note += f'<a href="{evidence}">Reuse source</a>.'
        if original.get("presentation_note"):
            note += " " + escape(required_text(original, "presentation_note"))
        return ("Full English article", "Read the full article", paragraphs, note)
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
        story["paragraphs"] = paragraphs
        story["credit_text"] = (f'{mode} · {primary["label"]} · {primary.get("published", stamp.isoformat())}')
        body = "".join(f"<p>{escape(p)}</p>" for p in paragraphs)
        files[story["href"]] = render(brief, **common, ROOT="../../", BYLINE=escape(byline),
                                      BODY=body, SOURCES="".join(credits), MODE=mode,
                                      ACKNOWLEDGEMENT=acknowledgement, **{
                                          key.upper(): escape(story[key]) for key in ("title", "country", "region", "topic")
                                      })
    # Escape '<' so text cannot close the JSON script element.
    cards = [{key: story[key] for key in ("code", "country", "region", "topic", "title", "brief", "href", "action", "paragraphs", "credit_text")}
             for story in stories if story["paragraphs"]]
    payload = json.dumps(cards, ensure_ascii=False).replace("<", "\\u003c")
    files["index.html"] = render((ROOT / "templates/home.html").read_text(), **common, ROOT="", STORIES=payload, EDITION_NOTE=("This preview demonstrates full-text reading with cleared sources; it is not a national readership ranking." if sample else "This edition shows only full English texts cleared for reuse, not a ranking of national readership."), COUNTRIES=json.dumps(countries, ensure_ascii=False).replace("<", "\\u003c"))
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
