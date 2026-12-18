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
    "APO-PRESS-RELEASE": "https://www.africa-newsroom.com/africarc?type=e",
    "APO-RELEASE-TERMS": "https://www.africa-newsroom.com/africarc?type=r",
    "AZ-OFFICIAL-TEXT": "https://copat.gov.az/docs/Qanunvericilik/Qanunlar/English/Law-Copyright%20and%20related%20rights.pdf?_t=1539265273#page=9",
    "CC-BY-2.0": "https://creativecommons.org/licenses/by/2.0/",
    "CC-BY-3.0": "https://creativecommons.org/licenses/by/3.0/",
    "CC-BY-NC-ND-3.0-US": "https://creativecommons.org/licenses/by-nc-nd/3.0/us/",
    "CN-OFFICIAL-TEXT": "https://www.ncac.gov.cn/xxfb/flfg/flfg_532/202103/t20210309_50530.html",
    "GEOSTAT-TERMS": "https://www.geostat.ge/index.php/en/page/monacemta-gamoyenebis-pirobebi",
    "GOV-PL-OFFICIAL-MATERIALS": "https://www.gov.pl/web/gov/prawa-autorskie",
    "KG-NIA-TERMS": "https://invest.gov.kg/en/terms",
    "MV-PRESIDENCY-PD": "https://presidency.gov.mv/Home/CopyrightPolicy/",
    "NSO-MALTA-TERMS": "https://nso.gov.mt/access-and-re-use-of-data/",
    "PH-GOV-NONCOMMERCIAL": "https://elibrary.judiciary.gov.ph/thebookshelf/showdocs/2/4371",
    "SERVINDI-BY-NC-SA": "https://www.servindi.org/institucional",
    "STATISTICS-DENMARK-TERMS": "https://www.dst.dk/en/presse/kildeangivelse",
    "STATISTIK-AUSTRIA-TERMS": "https://www.statistik.at/fileadmin/announcement/2026/12/20261217VPINovember2026EN.pdf",
    "TH-OFFICIAL-TEXT": "https://www.wipo.int/wipolex/en/legislation/details/3801",
    "TONGA-OFFICIAL-TEXT": "https://www.wipo.int/wipolex/en/legislation/details/21343",
    "US-GOV-PUBLIC-DOMAIN": "https://www.law.cornell.edu/uscode/text/17/105",
    "UZ-REPUBLISH-TERMS": "https://republish.uz/en/obshestvo/news-56406/",
    "CC-BY-4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC-BY-SA-4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "ETALAB-2.0": "https://www.etalab.gouv.fr/licence-ouverte-open-licence",
    "PDL-1.0-JP": "https://www.digital.go.jp/en/resources/open_data/public_data_license_v1.0",
    "TW-MOI-OPEN": "https://www.moi.gov.tw/cp.aspx?n=10954",
    "OGL-3.0": "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
    "CC-BY-ND-4.0": "https://creativecommons.org/licenses/by-nd/4.0/",
    "CC-BY-NC-ND-4.0": "https://creativecommons.org/licenses/by-nc-nd/4.0/",
    "SANEWS-PERMISSION": "https://www.sanews.gov.za/content/sa-news",
    "SURS-TERMS": "https://www.stat.si/StatWeb/En/StaticPages/Index/Copyright",
    "ELSTAT-TERMS": "https://www.statistics.gr/documents/20181/1412250/Copyright_Reuse_Policy_EN.pdf",
    "INEGI-TERMS": "https://www.inegi.org.mx/contenidos/inegi/doc/terminos_info.pdf",
    "DANE-TERMS": "https://www.dane.gov.co/index.php/terminos-y-condiciones",
    "PIB-TERMS": "https://www.pib.gov.in/content/3604_2_CopyrightPolicy.aspx?lang=1&reg=3",
    "DZS-TERMS": "https://dzs.gov.hr/terms-of-use/805",
    "KOGL-TYPE-1": "https://www.kogl.or.kr/info/license.do?lCode=1",
    "STATCAN-OPEN": "https://www.statcan.gc.ca/en/terms-conditions/open-licence",
    "US-CENSUS-PUBLIC-DOMAIN": "https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title17-section105",
    "AGENCIA-BRASIL-TERMS": "https://agenciabrasil.ebc.com.br/sobre",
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
    if (kind not in REUSE and kind != "permission") or "-ND-" in kind:
        raise ValueError("Full translations require adaptation-compatible rights or permission")
    reuse = ('Republished in translation with permission.' if kind == "permission" else
             f'Original text: <a rel="license" href="{REUSE[kind]}">{kind}</a>.')
    if kind in {"CC-BY-SA-4.0", "SERVINDI-BY-NC-SA"}:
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


def render_body(paragraphs, links):
    """Render approved text with original links, never publisher HTML."""
    if not isinstance(links, list):
        raise ValueError("Article links must be a list")
    by_paragraph = {}
    for link in links:
        index, start, end = [link[k] for k in ("paragraph", "start", "end")]
        if (not all(type(x) is int for x in (index, start, end))
            or not (0 <= index < len(paragraphs))
            or not (0 <= start < end <= len(paragraphs[index]))):
            raise ValueError("Invalid article link span")
        by_paragraph.setdefault(index, []).append((start, end, https_link(link["url"])))
    output = []
    for i, para in enumerate(paragraphs):
        pointer = 0
        parts = []
        for start, end, url in sorted(by_paragraph.get(i, [])):
            if start < pointer:
                raise ValueError("Overlapping article link spans")
            parts.extend((escape(para[pointer:start]), f'<a href="{url}">{escape(para[start:end])}</a>'))
            pointer = end
        parts.append(escape(para[pointer:]))
        output.append("<p>" + "".join(parts) + "</p>")
    return "".join(output)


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
        byline = (f'By {primary["author"]} · {primary["label"]}'
                  if primary.get("author") else f'Original source: {primary["label"]}')
        if primary.get("published"):
            byline += f' · {primary["published"]}'
        mode, action, paragraphs, acknowledgement = story_content(story, primary, sample)
        story["action"] = action
        story["paragraphs"] = paragraphs
        story["credit_text"] = (f'{mode} · {primary["label"]} · {primary.get("published", stamp.isoformat())}')
        english = story.get("full_english") or story.get("translation") or {}
        story["links"] = english.get("links", [])
        story["author"] = primary.get("author") or primary["label"]
        story["source_url"] = primary["url"]
        story["rights_url"] = english.get("evidence_url")
        story["reuse_code"] = english.get("reuse")
        story["rights_note"] = english.get("presentation_note")
        body = render_body(paragraphs, story["links"])
        canonical = f'<link rel="canonical" href="{https_link(primary["url"])}">' if english.get("canonical_source") else ""
        files[story["href"]] = render(brief, **common, ROOT="../../", BYLINE=escape(byline),
                                      BODY=body, CANONICAL=canonical, SOURCES="".join(credits), MODE=mode,
                                      ACKNOWLEDGEMENT=acknowledgement, **{
                                          key.upper(): escape(story[key]) for key in ("title", "country", "region", "topic")
                                      })
    # Escape '<' so text cannot close the JSON script element.
    cards = [{key: story[key] for key in ("code", "country", "region", "topic", "title", "brief", "href", "action", "paragraphs", "credit_text", "links", "author", "source_url", "rights_url", "reuse_code", "rights_note")}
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
