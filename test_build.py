import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from build import build


class BuildTests(TestCase):
    def test_every_country_links_to_standalone_brief(self):
        with TemporaryDirectory() as folder:
            out = Path(folder)
            build(out)
            home = (out / "index.html").read_text()
            payload = re.search(r'id="edition-data">(.*?)</script>', home)[1]
            entries = json.loads(payload)
            self.assertEqual(len(entries), 12)
            self.assertEqual(len({row["href"] for row in entries}), 12)
            for row in entries:
                f = out / row["href"]
                html = f.read_text()
                self.assertIn("Sources &amp; credits", html)
                self.assertIn("not a full translation", html)
                self.assertIn(row["sources"][0]["url"], html)
                self.assertIn(row["sources"][0]["language"], html)
                for target in re.findall(r'(?:href|src)="(\.\./[^"]+)"', html):
                    self.assertTrue((f.parent / target).is_file(), target)
                self.assertNotIn("@@", html)
            self.assertTrue((out / "assets/twy.svg").is_file())
            self.assertNotIn("@@", home)
