import unittest
from editorial.edition_review import ROOT, read, review

class EditionTests(unittest.TestCase):
    def setUp(self):
        self.directory = read(ROOT/"content/countries.json")
        self.edition = read(ROOT/"content/editions/2026-12-17.json")
        self.audit = read(ROOT/"content/editions/2026-12-17.rights.json")

    def test_reviewed_edition_preserves_baseline_and_grows(self):
        codes = review(self.directory,self.edition,self.audit)
        self.assertGreater(len(codes), 25)
        self.assertTrue(codes.issuperset({"AR","AU","BR","CA","CO","DE","EC","FR","GB","GR","HR","IE","IN","IS","JP","KR","MX","NL","NO","NZ","SE","SI","TW","US","ZA"}))

    def test_mismatching_date_or_permission_is_rejected(self):
        self.edition["stories"][0]["sources"][0]["published"]="2026-12-16"
        with self.assertRaises(ValueError): review(self.directory,self.edition,self.audit)
        self.edition["stories"][0]["sources"][0]["published"]="2026-12-17"
        self.audit["NL"]["permission"]="copy"
        with self.assertRaises(ValueError): review(self.directory,self.edition,self.audit)
