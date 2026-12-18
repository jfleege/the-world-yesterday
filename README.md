# The World, Yesterday

A starter for a daily English-language briefing on local news around the world.

```sh
python3 build.py
python3 -m http.server 8000 --directory dist
```

Open http://localhost:8000. No API key, npm install, or external assets required. Serve `dist/` on other static hosts.

- `templates/` and `assets/`: responsive three-column edition, shared masthead, country search, region filters, and dated standalone briefs.
- `content/sample-edition.json`: twelve labeled demo stories, not measured popularity rankings. Edit the fixture to try a different edition.
- `editorial/`: prototype domestic-first scoring for preverified inputs. Live collection, deduplication, schedule, and publication are not wired up.

Keep briefs in original English wording. Link to each source in its original language. Source fields include `label`, `url`, `language`, and optional verified `author` and `published`; omit missing credits instead of inventing them. Do not reproduce complete articles, translations, or photos without reuse rights.

Test: `python3 -m unittest discover -s editorial` and `python3 -m unittest test_build`.

The shared masthead uses a custom hand-lettered SVG. Story headings keep the site’s serif font.

## GitHub Pages

This repository publishes from `main` / `(root)`. After changing edition content or templates, run `python3 build.py --pages` and commit the regenerated `index.html` and `briefs/` alongside the source changes. The `.nojekyll` marker serves the generated HTML directly.

The searchable directory uses the [UN roster](https://www.un.org/en/about-us/member-states) as its 195-entry baseline (193 members plus two observer states), with Taiwan, Kosovo, Cook Islands, and Niue as additional editorial entries. A listing is not a claim about political status or an indication that a story is available. The static sample edition still contains 12 briefs.

### Full translations

A verified story may provide `translation` with English `paragraphs`, a `translator` credit, `reuse` (`CC-BY-4.0`, `CC-BY-SA-4.0`, `CC0-1.0`, or `permission`), and a public HTTPS `evidence_url` for the rights claim. Add the original `title`, `author`, `language`, and original URL to its first source. Verify the license or written permission applies to the specific original article and permits public translation and republication before including it. Do not add blog posts with unknown rights, no-derivatives terms, or publisher photographs. Entries without permission remain original English summaries. The current sample edition contains no full translations.

### Full-text reader preview

Run `python3 build.py --edition review/edition-dec16-preview.json` for the Dec. 16 rights-cleared layout preview. It includes two openly licensed **official publications**, not an independently ranked news edition. The main view shows complete article text; the right rail alone shows brief teasers. Countries without a cleared full English text retain their directory entry and show a coverage gap. The historical sample is not treated as cleared full text. Do not publish an article until text reuse, translation (when needed), attribution, link retention, and any source-specific conditions have been reviewed for that work.

### Worldwide edition release gate

The workflow is rights first for all 199 directory entries, including already-English sources:

1. Find domestic reporting on the target date in the source's local calendar. Distinguish independently reported news from government releases, partner copy, and syndicated rewrites. Never present coverage as a national readership ranking without evidence.
2. Record the article URL, publication time/date, byline, source language, rights evidence, applicable attribution and inline-link requirements, and any commercial, image, or derivative restrictions.
3. Use the full original English story only if unchanged online reproduction is expressly permitted. Use a complete English translation for non-English text only where adaptation is permitted; mark it and preserve the original link and applicable credits. No license from being free to read or link; omit third-party media unless independently cleared.
4. Verify the rendered article and all source conditions. The main reader is full text only, with summaries in the right rail; a country without a cleared text remains an explicit gap.
5. Run `python3 editorial/check_full_edition.py EDITION.json RIGHTS-REVIEW.json`. A local test build or a source candidate does not count toward readiness. Do not create the commit or draft PR until all 199 entries for the edition pass; use no automatic merge or deployment.

`review/worldwide-coverage-2026-12-16.csv` is a review ledger, not a publishable edition.

## Rights-first reading editions

Dated articles and per-article reviews live under `content/editions/`. Run
`python3 editorial/edition_review.py --date 2026-12-17 --preview dist`
for a local reader. The displayed article body is complete English prose;
source tables, graphics and attachments stay with the originating publisher.
A partial edition is not a worldwide release.

Daily rights-first edition review runs on the default branch after merge. It
collects dated links from the configured feeds, tracks the 38 historical leads
in the coverage report, and includes a reader for any checked-in, validated
texts for that date. Historical examples never qualify as current articles.
A feed match is not a license, a translation, or proof of popularity. Markets
without a configured feed require manual discovery. This workflow does not
copy unreviewed text, call a translation service, commit, or deploy.
