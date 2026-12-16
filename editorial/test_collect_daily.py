import unittest
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from collect_daily import country_report, items, publisher_url, verify_article
from prepare_edition import prepare

FEED = {"url": "https://feeds.example.org/rss", "hosts": ["news.example.org"],
        "outlet": "Example News", "owner": "one", "scope": "domestic"}
ARTICLE = "https://news.example.org/story"
COUNTRY = {"code": "CA", "country": "Canada", "region": "Americas"}
RSS = b"""<rss><channel><language>en</language>
<item><title>Local report</title><link>https://news.example.org/story#top</link>
<pubDate>Wed, 16 Dec 2026 02:00:00 GMT</pubDate></item>
<item><title>Too new</title><link>https://news.example.org/new</link>
<pubDate>Wed, 16 Dec 2026 20:00:00 GMT</pubDate></item>
<item><title>Wrong host</title><link>https://example.net/story</link>
<pubDate>Wed, 16 Dec 2026 02:00:00 GMT</pubDate></item>
</channel></rss>"""


def fixture_download(url, hosts):
    if url == FEED["url"]:
        return RSS, url
    return b'<script type="application/ld+json">{"@type": "NewsArticle"}</script>', url


class CollectorTests(unittest.TestCase):
    def test_prior_local_date_and_publisher_origin(self):
        result = list(items(FEED, date(2026, 12, 15), ZoneInfo("America/Toronto"), fixture_download))
        self.assertEqual([r["url"] for r in result], [ARTICLE])
        self.assertEqual(result[0]["language"], "en")

    def test_checks_article_metadata_and_preserves_gaps(self):
        now = datetime(2026, 12, 16, 12, tzinfo=timezone.utc)
        entry = country_report(COUNTRY, {"timezone": "America/Toronto", "feeds": [FEED]}, now,
                               downloader=fixture_download)
        self.assertEqual(entry["status"], "needs_domestic_and_independence_review")
        self.assertEqual(entry["candidates"][0]["verified"], "publisher_article_metadata")
        self.assertEqual(country_report(COUNTRY, None, now)["status"], "no_configured_local_feeds")

    def test_rejects_home_page_and_outside_redirect_targets(self):
        with self.assertRaises(ValueError):
            verify_article({"url": ARTICLE}, FEED["hosts"], lambda url, hosts: (b"<title>Home</title>", url))
        for wrong in ("http://news.example.org/story", "https://news.example.org@127.0.0.1/", "https://news.example.org:8080/"):
            with self.assertRaises(ValueError):
                publisher_url(wrong, set(FEED["hosts"]))

    def test_review_requires_independent_sources(self):
        def candidate(url, owner):
            return dict(url=url, owner=owner, outlet=owner, verified="publisher_article_metadata",
                        published="2026-12-15T12:00:00+00:00", headline_original="A report",
                        byline=None, language="en")
        other = "https://second.example.org/story"
        report = dict(review_only=True, countries=[dict(code="CA", local_date="2026-12-15",
                                                        candidates=[candidate(ARTICLE, "one"),
                                                                    candidate(other, "one")])])
        reviewed = dict(date="2026-12-15", stories=[dict(code="CA", lead_url=ARTICLE, corroborating_urls=[other],
                                                        title="Headline", brief="English text", topic="Policy",
                                                        domestic_basis="Canadian policy", same_event_and_independent_confirmed=True)])
        with self.assertRaises(ValueError):
            prepare(report, reviewed, {"CA": COUNTRY})
        report["countries"][0]["candidates"][1]["owner"] = "two"
        result = prepare(report, reviewed, {"CA": COUNTRY})
        self.assertFalse(result["sample"])
        self.assertEqual([s["url"] for s in result["stories"][0]["sources"]], [ARTICLE, other])
