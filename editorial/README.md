# Domestic-first daily edition

For each country, select from stories dated to yesterday in that country's edition timezone. Cluster articles about the same event, not just the same person or broad topic. Use the country's own participating publishers for scoring, then report each event in English with original source attribution.

## Eligibility comes first

- Include stories primarily about events in the country or with material direct domestic consequences for its people or institutions. Domestic policy and international agreements with direct domestic impact qualify; a foreign headline merely popular with local searchers does not.
- The narrow international exception is a confirmed start or end of a war involving the country as a direct party. Keep such stories out of unrelated countries’ slots. If they qualify for both directly involved countries, allow distinct local perspectives, not copied text.
- With unclear geographic fit, insufficient source coverage, or only one independent report, withhold the ranked lead and show a coverage gap instead of picking a foreign story.

## Rank eligible stories within each country

Initial weights: 70% share of monitored independent publishers, 20% prominence on local homepages, 10% locally measured search interest for the exact event. Handle outlet ownership and duplicate wire copies before counting. Search popularity is a secondary signal, never eligibility. All score inputs are relative within the country. Rank each country's leads then order the default headlines by normalized local coverage; describe the order as relative local attention, never as worldwide readership. Keep a country filter and source attribution. Treat these weights as initial test values, not validated metrics.

The included code scores already clustered and verified inputs. Live ingest/archiving, geographic verification, story clustering, deduplicating wire reports, translation, and unattended publication are not yet connected. Do not apply these scores retroactively to the static sample, which has only one sample article per country.

## Daily link collection (pilot)

`python3 editorial/collect_daily.py --output review/daily-candidates.json` checks yesterday’s edition date against each story’s local publication date in the configured market timezone and emits a row for every entry in the directory. It distinguishes unconfigured markets from markets with no verified link. It collects feed headline, timestamp and credit metadata, and verifies that the direct publisher page is an article. It does not save article bodies or bypass paywalls. URL validity does not establish domestic relevance or independent reporting.

The initial source list covers six markets, not 199. It is an editable pilot registry; verify publisher feed usage terms before scaling. Sources with no accessible prior-day item remain gaps. RSS feeds are shallow, so a daily snapshot can miss earlier stories; feed order is not audience size. A GitHub Actions schedule at 12:20 UTC (once on the default branch) uploads a review artifact only. It neither commits nor publishes.

To prepare an edition, make a review JSON with `date` (YYYY-MM-DD) and `stories` (one per country). Each story needs `code`, `lead_url`, `corroborating_urls`, `title`, `brief`, `topic`, `domestic_basis`, and `same_event_and_independent_confirmed: true`. URLs must be verified in that day's report. Check that two independently reported articles cover the same domestic event; syndicated wire copies don't count. Leave countries with no eligible selection unmatched rather than promoting a single-source item. Run:

```sh
python3 editorial/prepare_edition.py review/daily-candidates.json review/decisions.json --output review/edition.json
python3 build.py --edition review/edition.json
```

Use `--pages` only when explicitly preparing a reviewed edition for GitHub Pages. The publisher remains a manual step.
