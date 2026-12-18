"""Validate reviewed full-text editions and produce a dated coverage report."""
import argparse
import json
from html import escape
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build import build, story_content
from editorial.check_full_edition import check

def review(directory, edition, audits):
    failures = check(directory, edition, audits)
    work = {code: why for code, why in failures.items() if why != ["no article"]}
    codes = {story["code"] for story in edition["stories"]}
    if set(audits) != codes:
        work["audit"] = ["review records do not exactly match submitted articles"]
    for story in edition["stories"]:
        try:
            story_content(story, story["sources"][0], sample=False)
        except (ValueError, KeyError, IndexError) as e:
            work[story["code"]] = [*work.get(story["code"], []), str(e)]
    if work:
        raise ValueError(json.dumps(work, ensure_ascii=False))
    return codes

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--date", type=date.fromisoformat, default=(datetime.now(timezone.utc)-timedelta(days=1)).date())
    cli.add_argument("--report", type=Path, default=ROOT/"review/edition-status.json")
    cli.add_argument("--discovery", type=Path)
    cli.add_argument("--preview", type=Path, help="Optional location for an approved, non-deployed reading preview")
    args = cli.parse_args()
    stamp = args.date.isoformat()
    directory = read(ROOT/"content/countries.json")
    leads = {n["code"]: n for n in read(ROOT/"editorial/reuse-leads.json")}
    candidates = {}
    if args.discovery:
        discovery = read(args.discovery)
        if discovery["edition_date"] != stamp:
            raise ValueError("Discovery date does not match edition date")
        candidates = {r["code"]: r for r in discovery["countries"]}
    approved = set()
    curated = ROOT/"content/editions"
    edition_path = curated/(stamp+".json")
    if edition_path.exists():
        approved = review(directory, read(edition_path), read(curated/(stamp+".rights.json")))
        if args.preview:
            build(args.preview, edition_path)
            # Keep approved older full articles accessible at their dated URLs.
            links = []
            with TemporaryDirectory() as folder:
                for old in sorted(curated.glob("????-??-??.json")):
                    if old.stem >= stamp:
                        continue
                    previous = read(old)
                    review(directory, previous, read(curated/(old.stem+".rights.json")))
                    out = Path(folder)
                    build(out, old)
                    copytree(out/"briefs"/old.stem, args.preview/"briefs"/old.stem, dirs_exist_ok=True)
                    entries = "".join(f'<li><a href="../briefs/{old.stem}/{r["code"].lower()}.html">{escape(r["country"])}: {escape(r["title"])}</a></li>'
                                      for r in previous["stories"])
                    links.append(f'<h2>{old.stem}</h2><ul>{entries}</ul>')
            archive = args.preview/"archive"/"index.html"
            archive.parent.mkdir(exist_ok=True)
            archive.write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Past editions | The World, Yesterday</title><link rel="stylesheet" href="../assets/site.css"><main class="brief-layout"><a href="../index.html">← Current edition</a><h1>Past editions</h1>'+''.join(links)+'</main></html>',encoding="utf-8")
            home = args.preview/"index.html"
            home.write_text(home.read_text(encoding="utf-8").replace('<details><summary>About this edition', '<p><a href="archive/index.html">Past editions</a></p><details><summary>About this edition'),encoding="utf-8")
    entries = []
    for row in directory:
        code = row["code"]
        status = ("full_text_ready" if code in approved else
                  "candidate_requires_rights_review" if candidates.get(code,{}).get("candidates") else
                  "manual_rights_source_review" if code in leads else "no_verified_full_text")
        entries.append(dict(code=code,country=row["country"],status=status,
                            historical_source_lead=leads.get(code),discovery=candidates.get(code)))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(dict(date=stamp,ready=len(approved),source_leads=len(leads),
          directory_size=len(directory),worldwide_ready=len(approved)==len(directory),countries=entries),
          ensure_ascii=False, indent=2)+"\n",encoding="utf-8")
    print(f"{stamp}: {len(approved)}/{len(directory)} reviewed full texts; {len(leads)} historical source leads.")

if __name__=="__main__":
    main()
