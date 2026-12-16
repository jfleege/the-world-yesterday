"""Rank pre-clustered, editorially verified stories for a completed local day.

The input feed builder is responsible for canonical event IDs, known wire-copy IDs,
publisher ownership, geographic verification and separating search relevance from
geographic eligibility. The scorer does not infer geography from RSS or clicks.
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

@dataclass(frozen=True)
class Story:
    id: str
    domestic: frozenset[str]       # countries materially and primarily affected
    war_transition: str | None = None  # verified start/end, not commentary/escalation
    direct_parties: frozenset[str] = frozenset()
    verified: bool = False

    def eligible(self, country):
        return self.verified and (
            country in self.domestic or
            (self.war_transition in ('start', 'end') and country in self.direct_parties)
        )

@dataclass(frozen=True)
class Article:
    story_id: str
    edition_country: str
    owner: str
    published_at: datetime
    reporting_id: str  # shared ID for identical wire or republished copy
    homepage_lead: bool = False

@dataclass(frozen=True)
class Score:
    story_id: str
    score: float
    independent_reports: int
    observed_outlets: int

def rank_local(country: str, day: date, timezone: str,
               stories: list[Story], articles: list[Article],
               completed_owner_feeds: set[str],
               trends: dict[str, float] | None = None) -> list[Score]:
    """Country/day specific trends are validated percentiles, never raw views.
    completed_owner_feeds only includes owner groups with usable coverage for that day.
    """
    if len(completed_owner_feeds) < 3:
        return []
    tz=ZoneInfo(timezone)
    eligible={s.id for s in stories if s.eligible(country)}
    groups=defaultdict(list)
    for a in articles:
        if a.published_at.tzinfo is None:
            raise ValueError('Published timestamp must include a timezone')
        if (a.edition_country == country and a.owner in completed_owner_feeds
            and a.story_id in eligible and a.published_at.astimezone(tz).date() == day):
            groups[a.story_id].append(a)
    n=len(completed_owner_feeds)
    scores=[]
    for event, group in groups.items():
        # Largest set of source/copy pairs with no repeated owner or reporting ID.
        def independent(rows):
            options=defaultdict(set)
            for a in rows:
                options[a.owner].add(a.reporting_id)
            occupied={}
            def allocate(owner, seen):
                for copy in sorted(options[owner]):
                    if copy not in seen:
                        seen.add(copy)
                        if copy not in occupied or allocate(occupied[copy], seen):
                            occupied[copy]=owner
                            return True
                return False
            return sum(allocate(o, set()) for o in sorted(options))
        count=independent(group)
        if count < 2:
            continue
        leads=independent([a for a in group if a.homepage_lead])
        attention=max(0.,min(1.,(trends or {}).get(event,0.)))
        rating=0.70*count/n+0.20*leads/n+0.10*attention
        scores.append(Score(event, rating, count, n))
    return sorted(scores,key=lambda s:(-s.score,-s.independent_reports,s.story_id))
