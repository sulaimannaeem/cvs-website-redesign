# CVS website redesign

Static site for Central Ventilation Systems (cvshvac.com), SpaceX-style dark design.

- `site/` – built site (deploy this folder)
- `_src/` – generator: `python3 build_site.py` rebuilds all pages from `content.json` / `products.json`
- Preview: `cd site && python3 -m http.server 8787`
- Images live in `site/assets/img/` (cutouts in `img/cut/`, made by `_src/cutout.py`)
