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
