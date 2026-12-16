import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from build import build, story_content


class BuildTests(TestCase):
    def test_every_country_links_to_standalone_brief(self):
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
            self.assertEqual(len(entries), 12)
            self.assertEqual(len({row["href"] for row in entries}), 12)
            fixture = Path(__file__).resolve().parent / "content/sample-edition.json"
            sources = {s["code"]: s["sources"] for s in json.loads(fixture.read_text())["stories"]}
            for row in entries:
                f = out / row["href"]
                html = f.read_text()
                self.assertIn("Sources &amp; credits", html)
                self.assertIn("not a full translation", html)
                self.assertIn(sources[row["code"]][0]["url"], html)
                self.assertIn(sources[row["code"]][0]["language"], html)
                for target in re.findall(r'(?:href|src)="(\.\./[^"]+)"', html):
                    self.assertTrue((f.parent / target).is_file(), target)
                self.assertNotIn("@@", html)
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
