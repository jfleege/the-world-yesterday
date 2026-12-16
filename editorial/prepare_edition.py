"""Turn reviewed daily links and original English summaries into an edition."""

import argparse
import json
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def prepare(report, review, directory):
    issue = date.fromisoformat(review["date"])
    if report.get("edition_date", issue.isoformat()) != issue.isoformat():
        raise ValueError("collector report and reviewed edition dates differ")
    if not report.get("review_only"):
        raise ValueError("expected a daily collector report")
    country_rows = {row["code"]: row for row in report["countries"]}
    stories = []
    used = set()
    for choice in review["stories"]:
        code = choice["code"]
        if code in used:
            raise ValueError(f"duplicate selection: {code}")
        used.add(code)
        row = country_rows[code]
        if date.fromisoformat(row["local_date"]) != issue:
            raise ValueError(f"the reviewed link isn't from the edition date for {code}")
        if not all(isinstance(choice.get(field), str) and choice[field].strip() for field in
                   ("domestic_basis", "title", "brief", "topic")):
            raise ValueError("record domestic relevance and an original English headline and brief")
        candidates = {c["url"]: c for c in row["candidates"] if c["verified"] == "publisher_article_metadata"}
        links = [choice["lead_url"], *choice["corroborating_urls"]]
        sources = [candidates[url] for url in links]
        if (len({s["owner"] for s in sources}) < 2 or
                choice.get("same_event_and_independent_confirmed") is not True):
            raise ValueError("need two independently reported articles on the same event")
        zone = directory[code]
        stories.append(dict(code=code, country=zone["country"], region=zone["region"],
                            title=choice["title"], brief=choice["brief"], topic=choice["topic"],
                            sources=[dict(label=s["outlet"], url=s["url"], author=s["byline"],
                                          title=s["headline_original"], language=s["language"],
                                          published=datetime.fromisoformat(s["published"]).date().isoformat())
                                     for s in sources]))
    return {"date": issue.isoformat(), "sample": False, "stories": stories}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    read = lambda p: json.loads(p.read_text())
    data = read(ROOT / "content/countries.json")
    edition = prepare(read(args.report), read(args.review), {row["code"]: row for row in data})
    args.output.write_text(json.dumps(edition, ensure_ascii=False, indent=2) + "\n")
