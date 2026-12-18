import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from build import build, story_content, render_body


class BuildTests(TestCase):
    def test_country_directory_excludes_unlicensed_articles(self):
        with TemporaryDirectory() as folder:
            out = Path(folder)
            build(out)
            home = (out / "index.html").read_text()
            payload = re.search(r'id="edition-data">(.*?)</script>', home)[1]
            entries = json.loads(payload)
            directory = json.loads(re.search(r'id="country-data">(.*?)</script>', home)[1])
            self.assertEqual(len(directory), 199)
            self.assertEqual(len({row["code"] for row in directory}), 199)
            self.assertEqual({row["code"] for row in directory if row.get("additional")}, {"TW", "XK", "CK", "NU"})
            self.assertTrue({"PS", "VA", "SS", "TL"}.issubset({row["code"] for row in directory}))
            self.assertTrue({row["code"] for row in entries}.issubset({row["code"] for row in directory}))
            self.assertEqual(entries, [])
            legacy = (out / "briefs/2026-12-15/kr.html").read_text()
            self.assertIn("No full English article was cleared", legacy)
            self.assertNotIn("shopping", legacy)
            self.assertTrue((out / "assets/twy.svg").is_file())
            self.assertNotIn("@@", home)


    def test_full_translation_credits_author_and_reuse(self):
        primary = {"label": "Example News", "author": "A. Reporter", "title": "Une nouvelle", "language": "French"}
        translation = {"translator": "TWY", "reuse": "CC-BY-SA-4.0",
                       "evidence_url": "https://example.org/licence", "paragraphs": ["Example translation."]}
        mode, action, paragraphs, credit = story_content({"translation": translation}, primary)
        self.assertEqual(mode, "Full English translation")
        self.assertEqual(action, "Read the translation")
        self.assertEqual(paragraphs, translation["paragraphs"])
        for detail in ("A. Reporter", "Une nouvelle", "French", "TWY", "CC-BY-SA-4.0"):
            self.assertIn(detail, credit)
        self.assertIn("English translation:", credit)

    def test_no_derivatives_is_not_allowed(self):
        primary = {"label": "Example News", "author": "A. Reporter", "title": "Une nouvelle", "language": "French"}
        with self.assertRaisesRegex(ValueError, "adaptation-compatible"):
            story_content({"translation": {"translator": "TWY", "reuse": "CC-BY-ND-4.0",
                                           "evidence_url": "https://example.org/licence",
                                           "paragraphs": ["Example translation."]}}, primary)

    def test_english_original_with_reuse_rights(self):
        primary = {"label": "Example News", "author": "Reporter", "language": "English"}
        article = {"paragraphs": ["Entire original text."], "reuse": "CC-BY-4.0",
                   "evidence_url": "https://example.org/terms"}
        mode, _, paragraphs, credit = story_content({"full_english": article}, primary)
        self.assertEqual(mode, "Full English article")
        self.assertEqual(paragraphs, article["paragraphs"])
        self.assertIn("CC-BY-4.0", credit)
        article["reuse"] = "unknown"
        with self.assertRaises(ValueError):
            story_content({"full_english": article}, primary)

    def test_original_links_render_without_allowing_raw_html(self):
        text = "Learn more <here>"
        result = render_body([text], [dict(paragraph=0,start=6,end=10,url="https://example.org/a?b=1&c=2")])
        self.assertIn('href="https://example.org/a?b=1&amp;c=2">more</a>', result)
        self.assertIn('&lt;here&gt;', result)
        with self.assertRaises(ValueError):
            render_body([text], [dict(paragraph=0,start=6,end=10,url="javascript:alert(1)")])
        with self.assertRaises(ValueError):
            render_body([text], [dict(paragraph=1,start=6,end=10,url="https://example.org")])
