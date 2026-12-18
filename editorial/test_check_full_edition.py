import unittest
from check_full_edition import check

class GateTests(unittest.TestCase):
    def setUp(self):
        self.src = 'https://publisher.example/story'
        self.lic = 'https://publisher.example/reuse'
        self.directory = [{'code':'XK'}, {'code':'US'}]
        self.stories = [{'code':c['code'],'sources':[{'url':self.src, 'published':'2026-12-16'}],
                         'full_english':{'paragraphs':['text'], 'reuse':'CC-BY-4.0', 'evidence_url':self.lic}}
                        for c in self.directory]
        self.edition = {'date':'2026-12-16','stories':self.stories}
        self.reviews = {c['code']:dict(source_url=self.src,rights_url=self.lic,permission='copy',
                        rights_verified=True,domestic_verified=True,complete_text_verified=True,
                        conditions_met=True) for c in self.directory}
    def test_all_reviewed(self):
        self.assertEqual(check(self.directory,self.edition,self.reviews), {})
    def test_missing_row_is_a_gap(self):
        self.stories.pop()
        self.assertEqual(check(self.directory,self.edition,self.reviews), {'US':['no article']})
    def test_links_and_history_do_not_substitute_for_evidence(self):
        self.reviews['US']['rights_url'] = 'https://unrelated.example'
        self.stories[0]['sources'][0]['published']='2026-12-15'
        self.assertEqual(set(check(self.directory,self.edition,self.reviews)), {'US','XK'})
    def test_preview_never_passes(self):
        self.edition['sample'] = True
        self.assertIn('preview',check(self.directory,self.edition,self.reviews))
