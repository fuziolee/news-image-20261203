# The World Today — 3 December 2026

[![make.fun bounty](https://img.shields.io/badge/make.fun-news--image--20261203-blue)](https://make.fun/bounty/news-image-20261203)
[![Prize $100](https://img.shields.io/badge/prize-%24100-green)](https://make.fun/bounty/news-image-20261203)
[![Deadline 5 Dec 2026](https://img.shields.io/badge/deadline-5_Dec_2026-red)](https://make.fun/bounty/news-image-20261203)

One day of world news, one picture: a dense newspaper front page summing up
Thursday 3 December 2026 — 50 stories across 7 regions, a UTC timeline, a
numbered world map, and a date check. Built for the make.fun bounty
[news-image-20261203](https://make.fun/bounty/news-image-20261203).

## How it works

`main.py` (Python 3.13, standard library only — no Pillow, no network) draws
the whole page from scratch: hand-drawn 5×7 bitmap glyphs, a scanline-filled
world map, and the 50 stories as data in the file. It writes
`/output/entry.png` (1024×1024, under 1 MiB), byte-identical on every run.

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## What's on the page

- **4 hero stories** — tanker hits a mine in the Strait of Hormuz; Russia hits
  a Kyiv shopping centre; Congress passes the Epstein Files Transparency Act II;
  the NSA warns AI can crack encryption.
- **12 small stories** — from Denmark's nuclear pact with France to Nepal
  declaring 3,915 flood dead, and Hakimi keeping the African crown.
- **34 one-liners** — every one measured to fit exactly one line (see
  `check_oneliners()` and the gap-row ink scan in `main.py`).
- **Timeline** — the day in six moments, all times UTC.
- **Map** — where it happened, with a region legend.
- **Date check** — every story happened or was first reported on 3 December 2026.

## License

MIT — see [LICENSE](LICENSE).
