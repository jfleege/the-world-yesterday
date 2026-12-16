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
