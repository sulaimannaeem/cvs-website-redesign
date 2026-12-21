# CVS website redesign

Static site for Central Ventilation Systems (cvshvac.com), SpaceX-style dark design.

- `site/` – built site (deploy this folder)
- `_src/` – generator: `python3 build_site.py` rebuilds all pages from `content.json` / `products.json`
- Preview: `cd site && python3 -m http.server 8787`
- Images live in `site/assets/img/` (cutouts in `img/cut/`, made by `_src/cutout.py`)

## Product Lab
`/product-lab/` is an interactive building showing where every product is installed, with a fire-scenario mode and a guided tour. Pin positions, zones and the "where it goes" copy live in `_src/lab.py` (`PLACES`, `ZONES`). The build fails if a product has no pin.

## Arabic site (`/ar/`)
`python3 _src/build_site.py` builds the English site and then the Arabic copy under `site/ar/` (right-to-left, IBM Plex Sans Arabic).
Translations live in `_src/i18n/ar.json`. After changing English copy:
1. `python3 _src/i18n.py extract` lists new or changed strings in `_src/i18n/todo/`.
2. Translate them into `_src/i18n/done/ar_*.json` (`{"id": "arabic"}`), following `_src/i18n/GLOSSARY.md`.
3. Rebuild. Untranslated strings fall back to English and are listed in `_src/i18n/missing.txt`.
Document titles (PDFs) stay in English. Hand-written overrides, such as the homepage headline, are in `OVERRIDES` in `i18n.py`.

## Publishing (GitHub Pages)
Live at https://sulaimannaeem.github.io/cvs-website-redesign/ (served from the `gh-pages` branch).
Pages serves the site under `/cvs-website-redesign/`, so publish the rewritten copy rather than `site/` itself:
`python3 _src/deploy_pages.py /cvs-website-redesign _pages`, then commit the contents of `_pages/` to the `gh-pages` branch and push.
