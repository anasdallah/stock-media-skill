# Stock Media Skill

A [Claude Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview) for finding and downloading royalty-free photos, illustrations, vectors, and video footage from **Pexels**, **Pixabay**, and **Coverr** — through a single command-line interface with one consistent output format.

Ask Claude *"find me a hero image for a fintech landing page"* or *"I need a background video for the site header"* and it picks the right source, searches it, and hands back results or downloaded files with attribution already prepared.

## Why three sources

Each library is good at something the others aren't, so the skill routes by what you're asking for rather than making you choose:

| What you need | Goes to | Why |
|---|---|---|
| Photos | Pexels → Pixabay | Pexels is more consistently curated; Pixabay is a deep fallback |
| Illustrations, vectors, transparent PNGs | Pixabay | The only one of the three that has them |
| General video footage | Pexels → Pixabay → Coverr | Pexels has the largest searchable library with real filters |
| Background loops, hero footage, ambient B-roll | Coverr | Its entire library is built for this |
| Curated collections | Pexels featured, Coverr collections | Pixabay has no collections concept |
| Category browsing | Coverr | Categories are Coverr's browse structure |

Auto-routing stops at the first source that returns results. `--all-sources` queries everything and merges. `--source pexels|pixabay|coverr` overrides entirely.

## Install

### As a Claude Skill

Download `stock-media.skill` from [Releases](../../releases) and open it in Claude — the file card shows a **Save skill** button.

Or clone into your skills directory:

```bash
git clone https://github.com/YOUR_USERNAME/stock-media-skill.git ~/.claude/skills/stock-media
```

### As a standalone CLI

No dependencies beyond Python 3.8+. The script uses only the standard library.

```bash
git clone https://github.com/YOUR_USERNAME/stock-media-skill.git
cd stock-media-skill
python3 scripts/stock_media.py keys
```

## Setup

You need at least one API key. Get whichever matches what you'll search for:

| Source | Where | Speed |
|---|---|---|
| Pexels | https://www.pexels.com/api/new/ | Instant, free |
| Pixabay | Register at https://pixabay.com/accounts/register/, key appears at https://pixabay.com/api/docs/ | Instant, free |
| Coverr | Email team@coverr.co describing your use case | Manual approval |

Save them once:

```bash
python3 scripts/stock_media.py setup --pexels YOUR_KEY
python3 scripts/stock_media.py setup --pixabay YOUR_KEY --coverr YOUR_KEY
```

Keys persist in `~/.config/stock-media/config.json` (written `0600`) and are reused from then on. `setup` merges, so you can add sources one at a time.

Check what's configured — values are masked, so the output is safe to share:

```bash
$ python3 scripts/stock_media.py keys
config file: /home/you/.config/stock-media/config.json

  pexels   OK    a1b2…y9z0  via config file /home/you/.config/stock-media/config.json
  pixabay  MISSING — https://pixabay.com/accounts/register/ ...
  coverr   MISSING — email team@coverr.co describing your use case
```

Keys resolve per source in this order:

1. Environment variable — `PEXELS_API_KEY`, `PIXABAY_API_KEY`, `COVERR_API_KEY`
2. Config file — `~/.config/stock-media/config.json`
3. Bundled default — empty in this repo by design

Missing keys produce a tagged error (`NO_KEY:pexels`) naming the signup URL and the exact fix command, and only for the source your task actually needs. A photo search never asks for a Coverr key.

## Usage

```bash
# Search — omit the query for curated/popular picks
search [QUERY] --type photo|illustration|vector|video|background

# One item by id
get pexels|pixabay|coverr <id> --type photo|video

# A URL you already have
download <url> <folder> [--source coverr --id <id>]

# Browse
collections [--source pexels|coverr] [--mine]
collection-media <id> [--source pexels|coverr] [--type photo|video]
categories                       # Coverr only
category-videos <id|slug> [--query ...]

# Keys and limits
keys
setup --pexels K --pixabay K --coverr K
quota
```

Search flags: `--limit`, `--page`, `--orientation`, `--size`, `--color`, `--transparent`, `--category`, `--min-width`, `--min-height`, `--min-duration`, `--max-duration`, `--editors-choice`, `--no-safesearch`, `--order`, `--lang`, `--all-sources`, `--download FOLDER`, `--table`, `--no-cache`.

### Examples

```bash
# Landing page hero
python3 scripts/stock_media.py search "modern office finance" --type photo \
  --orientation landscape --min-width 1920 --limit 6 --table

# Background video for a site header
python3 scripts/stock_media.py search "abstract technology" --type background \
  --orientation landscape --max-duration 20 --limit 5

# Transparent PNG icons
python3 scripts/stock_media.py search "arrow" --type vector --transparent --limit 10

# Download into a project folder
python3 scripts/stock_media.py search "nature landscape" --type video \
  --limit 5 --download ./assets/video

# Browse Coverr's curated collections
python3 scripts/stock_media.py collections --source coverr --table
```

## Output

Every result, from every source, comes back in the same shape:

```json
{
  "source": "pexels", "id": 2014422, "type": "photo",
  "title": "Brown Rocks During Golden Hour", "tags": [],
  "width": 3024, "height": 2016, "duration": null, "orientation": "landscape",
  "page_url": "https://www.pexels.com/photo/...",
  "preview_url": "https://images.pexels.com/...?h=350",
  "download_url": "https://images.pexels.com/photos/2014422/x.jpeg",
  "author": "Joey Farina", "author_url": "https://www.pexels.com/@joey",
  "attribution": "Photo by Joey Farina on Pexels",
  "license_note": "Free to use. Credit Pexels and the photographer where possible."
}
```

No branching on which API answered. For videos, the highest-resolution non-HLS rendition is already selected.

`--table` gives one compact line per result instead of JSON.

## Attribution

`--download` writes a `CREDITS.md` next to the files with one line per asset. Files are named `{source}-{id}-{slug}.{ext}` so provenance survives ending up in an assets folder six months later.

All three sources ask for credit. Pexels wants a prominent link back plus the photographer's name; Pixabay asks that you show where results came from; Coverr has its own [license terms](https://coverr.co/license).

## Provider quirks handled for you

Three things that silently break naive integrations:

- **Coverr's `urls=true`** — omit it and every download link is missing from list responses, with no error. Always sent.
- **Coverr's download ping** — `PATCH /videos/:id/stats/downloads` is required, not optional, and Coverr says it checks that partners implement it. Fired automatically on download.
- **Pixabay's 24-hour caching requirement** — stated in their terms. Implemented as a real cache in `~/.cache/stock-media`, which also protects your Pexels 200/hour budget. `--no-cache` to bypass.

Also handled: Pixabay rejects `per_page` below 3 (clamped), Coverr paginates from 0 while the others start at 1 (normalized), Pexels' `/videos/search` has no duration filter (applied client-side), and Pixabay's `large` video stream is sometimes an empty URL (picks by actual pixel count instead of by name).

## Rate limits

| Source | Limit |
|---|---|
| Pexels | 200/hour, 20,000/month |
| Pixabay | 100/minute |
| Coverr | None published |

429s are retried with exponential backoff. Prefer fewer calls with a larger `--limit` over many small ones. `quota` shows the rate-limit headers from the last live request.

## Documentation

- [`SKILL.md`](SKILL.md) — the skill instructions Claude reads
- [`references/pexels.md`](references/pexels.md) — parameters, resources, collections, locales
- [`references/pixabay.md`](references/pixabay.md) — image types, categories, colors, full-access caveat
- [`references/coverr.md`](references/coverr.md) — signed URLs, download ping, 0-indexed pagination

## Tests

99 offline checks. All HTTP is mocked, so no API keys or network are needed:

```bash
python3 tests/test_search.py   # routing, URL construction, normalization, downloads
python3 tests/test_keys.py     # key resolution, precedence, persistence, setup
```

## Notes

Pixabay's terms prohibit permanently hotlinking their URLs in a shipped app — download and self-host anything beyond a temporary preview. Pexels and Coverr are more relaxed, but self-hosting is the safer default for all three. Pexels also prohibits replicating core Pexels functionality (a wallpaper app is their stated example).

Pixabay's `fullHDURL` and `imageURL` (true originals) require an account approved for full API access. Without it the ceiling is `largeImageURL` at 1280px — fine for web, thin for print.

## License

MIT — see [LICENSE](LICENSE). This covers the skill code only. Media retrieved through these APIs is governed by each provider's own license.
