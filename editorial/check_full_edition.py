"""Fail closed: no worldwide edition is ready with any coverage/review gaps."""
from collections import Counter
from datetime import date
from pathlib import Path
import argparse
import json
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]

def is_https(value):
    if not isinstance(value, str):
        return False
    u = urlsplit(value)
    return u.scheme == "https" and bool(u.hostname) and not u.username and not u.password

def check(directory, edition, reviews):
    day = date.fromisoformat(edition["date"]).isoformat()
    roster = {c["code"] for c in directory}
    if len(directory) != len(roster):
        raise ValueError("Directory has duplicate country codes")
    rows = edition["stories"]
    counts = Counter(r["code"] for r in rows)
    failures = {}
    for row in rows:
        code = row["code"]
        audit = reviews.get(code, {})
        src = (row.get("sources") or [{}])[0]
        english, translated = row.get("full_english"), row.get("translation")
        record = english or translated or {}
        expected_mode = "copy" if english else "translate"
        issues = []
        if code not in roster or counts[code] != 1:
            issues.append("unknown or duplicate directory entry")
        if bool(english) == bool(translated) or not record.get("paragraphs"):
            issues.append("missing one complete English article or translation")
        if not is_https(src.get("url")) or src.get("published") != day:
            issues.append("source URL or local publication date not verified")
        if not is_https(record.get("evidence_url")) or not record.get("reuse"):
            issues.append("missing rights evidence")
        if (audit.get("source_url"), audit.get("rights_url"), audit.get("permission")) != (
            src.get("url"), record.get("evidence_url"), expected_mode
        ):
            issues.append("rights review does not cover the matching source and use")
        if not all(audit.get(k) is True for k in ("rights_verified", "domestic_verified", "complete_text_verified", "conditions_met")):
            issues.append("source, rights, completeness, or license conditions not reviewed")
        if issues:
            failures[code] = issues
    for code in sorted(roster - counts.keys()):
        failures[code] = ["no article"]
    if edition.get("sample", False):
        failures["preview"] = ["preview editions cannot pass the release gate"]
    return failures

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("edition", type=Path)
    p.add_argument("reviews", type=Path)
    a = p.parse_args()
    directory = json.loads((ROOT / "content/countries.json").read_text())
    result = check(directory, json.loads(a.edition.read_text()), json.loads(a.reviews.read_text()))
    print(json.dumps({"directory_count": len(directory), "unresolved": result}, indent=2))
    raise SystemExit(bool(result))
