import unittest
from editorial.edition_review import ROOT, read, review

class EditionTests(unittest.TestCase):
    def setUp(self):
        self.directory = read(ROOT/"content/countries.json")
        self.edition = read(ROOT/"content/editions/2026-12-17.json")
        self.audit = read(ROOT/"content/editions/2026-12-17.rights.json")

    def test_seven_only(self):
        self.assertEqual(review(self.directory,self.edition,self.audit), {"DE","FR","JP","NL","NZ","SE","TW"})

    def test_mismatching_date_or_permission_is_rejected(self):
        self.edition["stories"][0]["sources"][0]["published"]="2026-12-16"
        with self.assertRaises(ValueError): review(self.directory,self.edition,self.audit)
        self.edition["stories"][0]["sources"][0]["published"]="2026-12-17"
        self.audit["NL"]["permission"]="copy"
        with self.assertRaises(ValueError): review(self.directory,self.edition,self.audit)
