"""Produce a review-only, previous-local-day link report from trusted RSS feeds."""

import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT, MAX_BYTES = 10, 2_000_000


def publisher_url(url, hosts):
    p = urlsplit(url)
    if p.scheme != "https" or p.hostname not in hosts or p.username or p.password or p.port not in (None, 443):
        raise ValueError("not an allowed HTTPS publisher URL")
    return urlunsplit((p.scheme, p.netloc, p.path, p.query, ""))


def fetch(url, hosts, limit=MAX_BYTES):
    class AllowlistedRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return super().redirect_request(req, fp, code, msg, headers, publisher_url(newurl, hosts))

    opener = build_opener(AllowlistedRedirect())
    request = Request(publisher_url(url, hosts), headers={"User-Agent": "TheWorldYesterday/0.1 (+https://github.com/jfleege/the-world-yesterday)"})
    with opener.open(request, timeout=TIMEOUT) as response:
        content = response.read(limit + 1)
        if len(content) > limit:
            raise ValueError("response exceeded byte limit")
        return content, publisher_url(response.geturl(), hosts)


def pub_time(value):
    try:
        dt = parsedate_to_datetime(value)
    except (ValueError, TypeError, OverflowError):
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timestamp has no timezone")
    return dt


def items(feed, target, tz, downloader=fetch):
    feed_url = feed["url"]
    data, _ = downloader(feed_url, set(feed["hosts"]) | {urlsplit(feed_url).hostname})
    tree = ElementTree.fromstring(data)
    atom = "{http://www.w3.org/2005/Atom}"
    entries = tree.findall(".//item") or tree.findall(f".//{atom}entry")
    for rank, item in enumerate(entries):
        try:
            stamp = pub_time(item.findtext("pubDate") or item.findtext(f"{atom}published") or "")
            title = (item.findtext("title") or item.findtext(f"{atom}title") or "").strip()
            link = next((el for el in item.findall(f"{atom}link") if el.get("rel", "alternate") == "alternate"), None)
            raw_link = (item.findtext("link") or (link.get("href","") if link is not None else "")).strip()
            url = publisher_url(raw_link, set(feed["hosts"]))
        except (ValueError, TypeError, OverflowError):
            continue
        if title and stamp.astimezone(tz).date() == target:
            yield {
                "headline_original": title, "url": url, "outlet": feed["outlet"],
                "owner": feed["owner"], "scope": feed["scope"], "published": stamp.isoformat(),
                "feed_order": rank,
                "byline": item.findtext("{http://purl.org/dc/elements/1.1/}creator"),
                "language": tree.findtext(".//language") or tree.get("{http://www.w3.org/XML/1998/namespace}lang"),
            }


class ArticleMeta(HTMLParser):
    def __init__(self):
        super().__init__()
        self.article = False

    def handle_starttag(self, tag, attributes):
        a = dict(attributes)
        if tag == "meta" and a.get("property") == "og:type" and a.get("content") == "article":
            self.article = True


def verify_article(candidate, hosts, downloader=fetch):
    data, final = downloader(candidate["url"], set(hosts))
    html = data.decode("utf-8", errors="replace")
    parser = ArticleMeta()
    parser.feed(html)
    # Reject section and home pages rather than taking any successful HTTP response.
    if not parser.article and not re.search(r'"@type"\s*:\s*"(?:NewsArticle|Article|ReportageNewsArticle)"', html):
        raise ValueError("no article metadata on the publisher page")
    return {**candidate, "url": final, "verified": "publisher_article_metadata"}


def country_report(country, config, as_of, *, check_pages=True, downloader=fetch, edition_date=None):
    entry = {"code": country["code"], "country": country["country"], "candidates": []}
    if not config or not config.get("feeds"):
        return {**entry, "status": "no_configured_local_feeds"}
    zone = ZoneInfo(config["timezone"])
    local_today = as_of.astimezone(zone).date()
    target = edition_date or local_today - timedelta(days=1)
    if target >= local_today:
        return {**entry, "local_date": target.isoformat(), "status": "local_day_not_finished"}
    entry["local_date"] = target.isoformat()
    errors = []
    seen = set()
    for feed in config["feeds"]:
        try:
            for candidate in list(items(feed, target, zone, downloader))[:6]:
                if candidate["url"] in seen:
                    continue
                seen.add(candidate["url"])
                try:
                    entry["candidates"].append(verify_article(candidate, feed["hosts"], downloader) if check_pages else
                                               {**candidate, "verified": "unchecked"})
                except (OSError, ValueError) as exc:
                    errors.append({"outlet": feed["outlet"], "stage": "article", "error": str(exc)})
        except (OSError, ValueError, ElementTree.ParseError) as exc:
            errors.append({"outlet": feed["outlet"], "stage": "feed", "error": str(exc)})
    if errors:
        entry["errors"] = errors
    entry["status"] = ("needs_domestic_and_independence_review" if entry["candidates"]
                       else "no_verified_prior_day_link" if check_pages else "no_eligible_feed_item")
    return entry


def collect(countries, sources, as_of, check_pages=True, edition_date=None):
    with ThreadPoolExecutor(max_workers=6) as pool:
        return list(pool.map(lambda country: country_report(country, sources.get(country["code"]), as_of,
                                                            check_pages=check_pages, edition_date=edition_date), countries))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--as-of", type=datetime.fromisoformat, default=datetime.now(timezone.utc))
    p.add_argument("--edition-date", type=date.fromisoformat, help="Calendar date of the edition; defaults to yesterday UTC")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--feed-only", action="store_true", help="Debugging only; URLs are not verified")
    args = p.parse_args()
    if args.as_of.tzinfo is None:
        p.error("--as-of needs a timezone (for example, +00:00)")
    countries = json.loads((ROOT / "content/countries.json").read_text())
    sources = json.loads((ROOT / "editorial/publishers.json").read_text())
    target = args.edition_date or args.as_of.astimezone(timezone.utc).date() - timedelta(days=1)
    report = collect(countries, sources, args.as_of, check_pages=not args.feed_only, edition_date=target)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"as_of": args.as_of.isoformat(), "edition_date": target.isoformat(), "review_only": True, "countries": report},
                                      ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{sum(bool(r['candidates']) for r in report)}/{len(report)} entries have candidates; no stories published.",
          file=sys.stderr)
