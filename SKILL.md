---
name: stock-media
description: Find and download royalty-free photos, illustrations, vectors, and video footage from Pexels, Pixabay, and Coverr via their APIs, with keys already configured. Use this skill whenever a task needs real stock imagery or footage — hero images and background video for a landing page, B-roll for a video project, illustrations or transparent PNGs for a deck or app UI, photos for a blog post or marketing page, placeholder media for a prototype, or browsing curated collections and categories. Trigger it even when the request never says "stock photo" and never names a provider. Phrases like "find me a picture of X", "I need footage of Y", "grab some images for this page", "add a background video", or "download a few icons" all mean this skill. Also use it when someone asks which source to use for a given kind of media, or asks about attribution and licensing for media pulled from these three sites.
---

# Stock Media

Search and download royalty-free media from three complementary sources through one CLI. Every result comes back in the same normalized shape regardless of which API produced it, so you never have to remember whose JSON puts the download link where.

Keys resolve from environment variable → config file → bundled default, per source. If a source has no key the script says exactly which one and how to fix it; see [API keys](#api-keys). Run `keys` to check.

## Quick start

```bash
python3 scripts/stock_media.py search "coffee shop interior" --type photo --limit 5
```

Returns JSON. Read it, pick what fits, then either hand the person the URLs or download the ones you want:

```bash
python3 scripts/stock_media.py search "coffee shop interior" --type photo --limit 3 --download ./assets
```

## Choosing a source

Leave `--source` alone and the script routes by media type. The routing exists because the three libraries genuinely differ — knowing why helps when a search comes back thin:

| What's needed | Goes to | Reasoning |
|---|---|---|
| Photos | Pexels → Pixabay | Pexels is more consistently curated; Pixabay is a deep fallback |
| Illustrations, vectors, transparent PNGs | Pixabay | The only one of the three that has them |
| General video footage | Pexels → Pixabay → Coverr | Pexels has the largest searchable library with real filters |
| Background loops, hero footage, ambient B-roll | Coverr → Pexels | Coverr's whole library is designed for exactly this |
| Curated collections | Pexels featured, Coverr collections | Pixabay has no collections concept |
| Category browsing | Coverr | Coverr's categories are its browse structure |

Use `--type background` for the "video behind a landing page headline" case — it routes to Coverr first. Use `--type video` for everything else.

Auto-routing stops at the first source that returns anything. Pass `--all-sources` to query every compatible source and merge, which is worth doing when someone wants variety or when the first source's results are all wrong.

Override with `--source pexels|pixabay|coverr` whenever the person names one.

## Commands

```bash
# Search. Omit the query for curated/popular picks.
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

# Rate limit headers from the last live call
quota

# Key management (see "API keys" below)
keys                             # what's configured, and from where
setup --pexels K --pixabay K --coverr K
```

Useful flags on `search`: `--limit`, `--page`, `--orientation landscape|portrait|square`, `--min-width`, `--min-height`, `--min-duration`, `--max-duration`, `--color`, `--transparent`, `--category`, `--editors-choice`, `--order`, `--all-sources`, `--download FOLDER`, `--table`.

`--table` gives one compact line per result instead of JSON — good for showing options to a person, whereas the default JSON is better when you need to pull specific URLs out.

Full parameter tables per provider live in `references/`. Read the relevant one when a search needs filtering the flags above don't cover, or when a response field is unfamiliar:
- `references/pexels.md` — photos, videos, collections, sizes, locales
- `references/pixabay.md` — image types, categories, colors, the full-access caveat
- `references/coverr.md` — videos, collections, categories, the download-ping requirement

## Result shape

Every result, from every source:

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

`preview_url` is a small image or poster frame — use it when showing options. `download_url` is the full-quality file. For videos the script has already picked the highest-resolution non-HLS rendition.

## Working with results

**Showing options to a person.** Give them `title`, dimensions, duration, and the `page_url` so they can look before choosing. Don't dump raw JSON at them. If the interface renders images, `preview_url` is what to show.

**Downloading.** `--download FOLDER` saves everything in the result set and writes a `CREDITS.md` alongside it with an attribution line per file. Files are named `{source}-{id}-{slug}.{ext}`, so they're traceable back to their origin later. If someone downloads media for a real project, point them at that CREDITS file — the attribution obligation is real and easy to forget once files are sitting in an assets folder.

**Empty results.** The script exits 1 and reports which sources it tried. Usually the fix is a broader query (two words beat five), a different `--type`, or `--all-sources`. Searching Pixabay in the person's own language via `--lang ar` sometimes surfaces different results than the English equivalent.

## Things that will bite you otherwise

**Pixabay hotlinking.** Pixabay's terms prohibit permanently hotlinking their URLs in a shipped app. For anything beyond a temporary preview, download the file and serve it yourself. Pexels and Coverr are more relaxed, but self-hosting is the safer default for all three.

**Coverr download stats.** Coverr requires a ping to `PATCH /videos/:id/stats/downloads` whenever a video is actually downloaded, and says it checks that partners implement this. The script does it automatically on `--download` and on `download --source coverr --id <id>`. If you ever fetch a Coverr URL by other means, send that ping yourself.

**Pixabay full-resolution access.** `fullHDURL` and `imageURL` only appear for accounts approved for full API access. Without approval the script falls back to `largeImageURL` (max 1280px), which is fine for web but may be too small for print or large-format design. If a person needs true originals, they can request full access from Pixabay.

**Caching.** Responses are cached for 24 hours under `~/.cache/stock-media` (override with `STOCK_MEDIA_CACHE`). This is not just an optimization — Pixabay's terms require caching. Pass `--no-cache` when someone explicitly wants fresh results.

**Rate limits.** Pexels allows 200/hour and 20,000/month; Pixabay 100/minute; Coverr publishes no limit. The script retries 429s with backoff. Batch work into fewer, larger `--limit` calls rather than many small ones.

**Network access.** The script needs outbound HTTPS to `api.pexels.com`, `pixabay.com`, `api.coverr.co`, and their CDNs. Sandboxed environments with domain allowlists will return 403 on everything — that's the environment, not the keys.

## Examples

**"Find me a hero image for a fintech landing page"**
```bash
python3 scripts/stock_media.py search "modern office finance" --type photo \
  --orientation landscape --min-width 1920 --limit 6 --table
```
Show the options, then download the chosen one.

**"I need a background video for the site header"**
```bash
python3 scripts/stock_media.py search "abstract technology" --type background \
  --orientation landscape --max-duration 20 --limit 5
```

**"Get me some transparent icons of arrows"**
```bash
python3 scripts/stock_media.py search "arrow" --type vector --transparent --limit 10
```

**"Download five nature clips into my project"**
```bash
python3 scripts/stock_media.py search "nature landscape" --type video \
  --limit 5 --download ./assets/video
```

**"What curated video collections are there?"**
```bash
python3 scripts/stock_media.py collections --source coverr --table
python3 scripts/stock_media.py collection-media <id> --source coverr --table
```

## API keys

Each source's key is resolved independently, in this order:

1. Environment variable — `PEXELS_API_KEY`, `PIXABAY_API_KEY`, `COVERR_API_KEY`
2. Config file — `~/.config/stock-media/config.json`, written by `setup`
3. Bundled default — constants at the top of the script

```bash
python3 scripts/stock_media.py keys                      # what's configured, and from where
python3 scripts/stock_media.py setup --pexels YOUR_KEY   # save once, persists forever
```

`setup` merges rather than overwrites, so sources can be configured one at a time. The file is written `0600`. `keys` masks every value, so it's safe to show its output to anyone.

### When a key is missing

The script fails with a tagged, actionable message rather than a stack trace:

- `NO_KEY:<source>` — nothing configured for that source
- `BAD_KEY:<source>` — a key exists but the API rejected it (401/403), including where that key came from

Both name the signup URL and the exact `setup` command to run. **Handle these by asking the person for that one key, running `setup`, and retrying** — this is a one-time cost, not something to raise again next session. Only ask for the source the task actually needs: a photo search never needs a Coverr key.

If someone would rather not paste a key into chat, tell them to run the `setup` command themselves in a terminal, or export the environment variable. Don't insist on seeing it.

A failure from one source says nothing about the others — the fallback chain simply moves on, so a search can succeed with two of three keys configured.

### Distribution

This build ships with `BUNDLED_KEYS` empty, so every user configures their own
credentials on first use. That is deliberate: Pexels allows 200 requests/hour
**per key**, so a shared key means everyone competes for one budget and a single
heavy user locks out the rest. Coverr's signed download URLs are bound to the key
too.

If you fork this for a team and want to preload a shared key, fill in
`BUNDLED_KEYS` at the top of `scripts/stock_media.py` — but never commit that
version to a public repository. Set `STOCK_MEDIA_IGNORE_BUNDLED=1` to test the
first-run experience against a build that has them filled in.
