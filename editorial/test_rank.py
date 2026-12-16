import unittest
from datetime import datetime, date, timezone
from rank import Story, Article, rank_local

class RankingTests(unittest.TestCase):
    d=date(2026,12,15)
    now=datetime(2026,12,15,22,tzinfo=timezone.utc)
    owners={'A','B','C','D'}
    def story(self,key,countries=('CA',),**kw):
        return Story(key,frozenset(countries),**({'verified':True}|kw))
    def article(self,key,owner,copy=None,lead=False,dt=None):
        return Article(key,'CA',owner,dt or self.now,copy or owner,lead)
    def rank(self, stories, articles, owners=None, trends=None):
        return rank_local('CA',self.d,'America/Toronto',stories,articles,
                          self.owners if owners is None else owners,trends)
    def test_foreign_viral_does_not_qualify(self):
        local=self.story('budget')
        foreign=self.story('foreign',('JP',))
        a=[self.article('budget','A'),self.article('budget','B')]
        a.extend(self.article('foreign',o,lead=True) for o in self.owners)
        self.assertEqual([x.story_id for x in self.rank([local,foreign],a,trends={'foreign':1})],['budget'])
    def test_war_exception_requires_verification_and_direct_party(self):
        yes=self.story('ceasefire',(),war_transition='end',direct_parties=frozenset(('CA','US')))
        no=self.story('waronset',(),war_transition='start',direct_parties=frozenset(('JP','US')))
        unverified=self.story('rumor',(),war_transition='start',direct_parties=frozenset(('CA','US')),verified=False)
        self.assertTrue(yes.eligible('CA'))
        self.assertFalse(no.eligible('CA'))
        self.assertFalse(unverified.eligible('CA'))
    def test_wire_duplicates_and_common_ownership(self):
        a=[self.article('domestic','A','wire'),self.article('domestic','B','wire'),self.article('domestic','C','original'),self.article('domestic','C','another')]
        self.assertEqual(self.rank([self.story('domestic')],a)[0].independent_reports,2)
    def test_previous_local_date_and_low_coverage(self):
        # 01:00 UTC Dec 16 remains Dec 15 Toronto; 08:00 UTC Dec 16 does not.
        a=[self.article('domestic','A'),self.article('domestic','B',dt=datetime(2026,12,16,1,tzinfo=timezone.utc)),
           self.article('domestic','C',dt=datetime(2026,12,16,8,tzinfo=timezone.utc))]
        self.assertEqual(self.rank([self.story('domestic')],a)[0].independent_reports,2)
        self.assertEqual(self.rank([self.story('domestic')],a,{'A','B'}),[])
    def test_breadth_beats_high_search_interest(self):
        a=[self.article('coverage',o) for o in ('A','B','C')]+[self.article('viral',o) for o in ('C','D')]
        self.assertEqual(self.rank([self.story('coverage'),self.story('viral')],a,trends={'viral':1})[0].story_id,'coverage')
if __name__=='__main__': unittest.main()
