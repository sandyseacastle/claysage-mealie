# Mealie: Clay and Sage

A warm, readable theme for [Mealie](https://github.com/mealie-recipes/mealie): paper and ink neutrals, sage for navigation and links, clay for the main buttons, serif titles. It is **only a stylesheet**. It does not replace or patch Mealie, so it keeps working when you update Mealie, and you remove it to go back.

Tested against Mealie v3.33. Light and dark mode, desktop and phone widths.

| Home | Recipe page (dark) |
| --- | --- |
| ![Home, light](docs/preview/home-light.jpg) | ![Recipe page, dark](docs/preview/recipe-dark.jpg) |

## Install: Docker override (recommended)

Adds a small nginx container in front of Mealie. It serves the stylesheet and the fonts (Newsreader and Figtree, bundled, no CDN) and adds one `<link>` tag to Mealie's pages. It also sets Mealie's `THEME_*` colours.

1. Download this repository next to your Mealie `docker-compose.yml`. You need `dist/`, `fonts/` and `docker/`.
2. Copy `docker/docker-compose.override.yml` to the folder with your compose file.
3. Run `docker compose up -d`. Open Mealie on port **9925** (nginx has taken over that port; Mealie's own port mapping is removed by the override, which needs Docker Compose 2.24 or newer).

The override assumes your Mealie service is called `mealie` and listens on 9000, as in Mealie's own example. To turn the theme off, delete the override and run `docker compose up -d --remove-orphans`. After you edit the stylesheet, raise the `?v=` number in `docker/nginx.conf`.

If you already have a reverse proxy, you only need three things from it: serve `dist/mealie-clay-and-sage.css` at `/theme/mealie-clay-and-sage.css`, serve `fonts/` at `/theme/fonts/`, and add `<link rel="stylesheet" href="/theme/mealie-clay-and-sage.css"></head>` to Mealie's HTML. `docker/nginx.conf` shows this for nginx.

## Install: userstyle (browser only)

For one browser, with no server changes. Install the [Stylus](https://add0n.com/stylus.html) extension, then open
`dist/mealie-clay-and-sage.user.css` on GitHub, click **Raw**, and choose **Install**. Edit the style once and change `url-prefix("http://localhost:9925")` to your Mealie address. The userstyle sets the sage and clay colours itself and uses system serif and sans fonts.

Only you see a userstyle. The Docker override changes Mealie for every user.

## What it changes, and what it cannot

It restyles every screen: top bar, sidebar, buttons, chips, fields, cards, the recipe page, the meal planner and shopping lists. A stylesheet cannot change how a page is built. An earlier version that rebuilt the Home, recipe, shopping list, meal planner and cook mode screens in Mealie's source is kept on the `fork-redesign` branch.

Mealie class names can change in an upgrade. If a part of the page looks wrong after an update, the matching rule is in a numbered section of `src/theme.css`.

## Layout

| Path | What |
| --- | --- |
| `dist/` | The files you install. Built from `src/` by `python3 scripts/build.py`. |
| `src/theme.css` | The stylesheet. `palette.css` is the brand colours (userstyle only), `fonts-vars.css` the font stacks (Docker only). |
| `fonts/` | Newsreader and Figtree variable fonts (SIL Open Font License, licences included). |
| `docker/` | nginx config and the compose override. |
| `tests/` | Playwright scripts that check the theme on a running Mealie. |

## Tests

Run against a throwaway Mealie with the public default dev login. Never point them at a real instance.

```sh
pip install playwright httpx && playwright install chromium
python tests/seed_mealie.py                                              # fills a fresh instance on :9000
python tests/check_theme.py --mode docker --base http://localhost:9925   # through the nginx override
python tests/check_theme.py --mode userstyle --base http://localhost:9000
python tests/audit_contrast.py --width 1440                              # text contrast on the main pages
```

Results on stock Mealie v3.33: `check_theme.py` passes in both modes (light and dark). The contrast audit finds no text below WCAG AA at 1440 and 390 px wide except the empty rating stars, which sit at 3.5:1 (the design allows 3:1 for those). nginx was tested with a real nginx process against Mealie. The compose file and Stylus itself were not run.

## Licence

AGPL-3.0, as in `LICENSE` (kept from the Mealie project this started as). The fonts are under the SIL Open Font License; see `fonts/`.
