"""Offline validation: mock http_json, check URLs built + results normalized."""
import json, sys, io, os

# Dummy keys so search paths run without real credentials. This suite mocks all
# HTTP, so the values only need to be non-empty.
os.environ.setdefault("PEXELS_API_KEY", "TEST_PEXELS")
os.environ.setdefault("PIXABAY_API_KEY", "TEST_PIXABAY")
os.environ.setdefault("COVERR_API_KEY", "TEST_COVERR")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import stock_media as sm

CALLS = []

PEXELS_PHOTO = {"photos": [{
    "id": 2014422, "width": 3024, "height": 2016,
    "url": "https://www.pexels.com/photo/brown-rocks-2014422/",
    "photographer": "Joey Farina", "photographer_url": "https://www.pexels.com/@joey",
    "alt": "Brown Rocks During Golden Hour",
    "src": {"original": "https://images.pexels.com/photos/2014422/x.jpeg",
            "medium": "https://images.pexels.com/photos/2014422/x.jpeg?h=350"}}]}

PEXELS_VIDEO = {"videos": [{
    "id": 1448735, "width": 4096, "height": 2160, "duration": 32,
    "url": "https://www.pexels.com/video/video-of-forest-1448735/",
    "image": "https://images.pexels.com/videos/1448735/free-video.jpg",
    "user": {"id": 574687, "name": "Ruvim Miksanskiy", "url": "https://www.pexels.com/@digitech"},
    "video_files": [
        {"id": 1, "quality": "sd", "width": 640, "height": 338, "link": "https://x/sd.mp4"},
        {"id": 2, "quality": "hd", "width": 4096, "height": 2160, "link": "https://x/4k.mp4"},
        {"id": 3, "quality": "hls", "width": None, "height": None, "link": "https://x/x.m3u8"}],
    "video_pictures": [{"id": 9, "picture": "https://x/p0.jpg", "nr": 0}]}]}

PIXABAY_IMG = {"total": 5, "totalHits": 5, "hits": [{
    "id": 195893, "pageURL": "https://pixabay.com/en/blossom-195893/", "type": "photo",
    "tags": "blossom, bloom, flower", "previewURL": "https://cdn.pixabay.com/p_150.jpg",
    "webformatURL": "https://cdn.pixabay.com/p_640.jpg",
    "largeImageURL": "https://cdn.pixabay.com/p_1280.jpg",
    "imageWidth": 4000, "imageHeight": 2250, "user_id": 48777, "user": "Josch13"}]}

PIXABAY_VID = {"hits": [{
    "id": 125, "pageURL": "https://pixabay.com/videos/id-125/", "type": "film",
    "tags": "flowers, yellow", "duration": 12, "user": "Coverr", "user_id": 1281706,
    "videos": {"large": {"url": "https://cdn/large.mp4", "width": 1920, "height": 1080,
                         "size": 6615235, "thumbnail": "https://cdn/large.jpg"},
               "tiny": {"url": "https://cdn/tiny.mp4", "width": 480, "height": 270,
                        "size": 426799, "thumbnail": "https://cdn/tiny.jpg"}}}]}

COVERR_VID = {"page": 0, "pages": 5, "total": 90, "hits": [{
    "id": "S1YbPl1NfI", "title": "Cutting Wood With a Circular Saw",
    "poster": "https://storage.coverr.co/p/abc", "thumbnail": "https://storage.coverr.co/t/abc",
    "description": "close-up", "is_vertical": False, "tags": ["saw", "wood"],
    "duration": 11.625, "max_height": 1152, "max_width": 2048,
    "urls": {"mp4": "https://storage.coverr.co/videos/abc?token=t",
             "mp4_download": "https://storage.coverr.co/videos/abc/download?token=t"}}]}

COVERR_COLL = {"hits": [{"id": "kJibI2VztM", "title": "Paris Is For Lovers",
    "slug": "paris-is-for-lovers", "description": "Paris...", "tags": ["paris"],
    "videos": ["a", "b", "c"]}]}

COVERR_CAT = {"hits": [{"id": "8XEAeHkazU", "name": "Business & Work",
    "slug": "business-work", "description": "Business videos", "tags": ["business"]}]}

PEXELS_COLL = {"collections": [{"id": "9mp14cx", "title": "Cool Cats", "description": None,
    "private": False, "media_count": 6, "photos_count": 5, "videos_count": 1}]}


def fake_http_json(url, headers=None, use_cache=True, retries=3):
    CALLS.append((url, dict(headers or {})))
    if "api.pexels.com/v1/videos" in url:
        return PEXELS_VIDEO
    if "api.pexels.com/v1/collections" in url:
        return PEXELS_COLL
    if "api.pexels.com" in url:
        return PEXELS_PHOTO
    if "pixabay.com/api/videos" in url:
        return PIXABAY_VID
    if "pixabay.com/api" in url:
        return PIXABAY_IMG
    if "coverr.co/collections" in url:
        return COVERR_COLL
    if "coverr.co/categories" in url:
        return COVERR_CAT
    if "coverr.co" in url:
        return COVERR_VID
    raise AssertionError("unexpected url " + url)


sm.http_json = fake_http_json

FAILS = []
def check(label, cond, extra=""):
    print(("PASS  " if cond else "FAIL  ") + label + ("" if cond else "  <- " + str(extra)))
    if not cond:
        FAILS.append(label)


def run(argv):
    CALLS.clear()
    buf = io.StringIO()
    old = sys.stdout
    sys.stdout = buf
    try:
        code = sm.main(argv)
    finally:
        sys.stdout = old
    out = buf.getvalue()
    try:
        parsed = json.loads(out)
    except ValueError:
        parsed = None
    return code, out, parsed


print("=== routing ===")
check("photo -> pexels first", sm.route("photo", "auto") == ["pexels", "pixabay"], sm.route("photo","auto"))
check("vector -> pixabay only", sm.route("vector", "auto") == ["pixabay"])
check("background -> coverr first", sm.route("background", "auto")[0] == "coverr")
check("transparent forces pixabay", sm.route("photo", "auto", transparent=True) == ["pixabay"])
check("explicit source overrides", sm.route("photo", "coverr") == ["coverr"])

print("\n=== photo search (auto -> pexels) ===")
code, out, res = run(["search", "coffee shop", "--type", "photo", "--limit", "3"])
url = CALLS[0][0]
check("hits pexels /v1/search", url.startswith("https://api.pexels.com/v1/search?"), url)
check("query encoded", "query=coffee+shop" in url, url)
check("per_page respected", "per_page=3" in url, url)
check("auth header sent", CALLS[0][1].get("Authorization") == sm.get_key("pexels"))
check("stops after first hit (1 call)", len(CALLS) == 1, CALLS)
r = res[0]
check("normalized source", r["source"] == "pexels")
check("orientation computed", r["orientation"] == "landscape", r["orientation"])
check("download_url = original", r["download_url"].endswith("x.jpeg"), r["download_url"])
check("attribution built", r["attribution"] == "Photo by Joey Farina on Pexels", r["attribution"])
check("license note present", bool(r["license_note"]))

print("\n=== video search (auto -> pexels) ===")
code, out, res = run(["search", "forest", "--type", "video", "--limit", "2"])
check("uses /v1/videos/search", "api.pexels.com/v1/videos/search" in CALLS[0][0], CALLS[0][0])
r = res[0]
check("picks highest-res non-hls file", r["download_url"] == "https://x/4k.mp4", r["download_url"])
check("duration carried", r["duration"] == 32)

print("\n=== duration filter ===")
code, out, res = run(["search", "forest", "--type", "video", "--max-duration", "10"])
check("filters out 32s clip -> falls through to next source", res is not None)
check("tried pexels then pixabay", len(CALLS) >= 2, [c[0][:45] for c in CALLS])

print("\n=== background -> coverr ===")
code, out, res = run(["search", "city night", "--type", "background", "--limit", "2"])
u = CALLS[0][0]
check("hits coverr /videos", u.startswith("https://api.coverr.co/videos?"), u)
check("urls=true set (needed for download links)", "urls=true" in u, u)
check("api_key in query", "api_key=" + sm.get_key("coverr") in u, u)
r = res[0]
check("prefers mp4_download", r["download_url"].endswith("/download?token=t"), r["download_url"])
check("coverr license note mentions stats", "download-stats" in r["license_note"])

print("\n=== vector -> pixabay ===")
code, out, res = run(["search", "arrow icon", "--type", "vector", "--limit", "4"])
u = CALLS[0][0]
check("image_type=vector", "image_type=vector" in u, u)
check("safesearch on by default", "safesearch=true" in u, u)
check("key in query", "key=" + sm.get_key("pixabay") in u, u)

print("\n=== transparent flag ===")
code, out, res = run(["search", "logo", "--type", "illustration", "--transparent"])
check("colors=transparent", "colors=transparent" in CALLS[0][0], CALLS[0][0])
check("routed to pixabay only", len(CALLS) == 1)

print("\n=== pixabay per_page floor ===")
code, out, res = run(["search", "x", "--type", "vector", "--limit", "1"])
check("limit 1 raised to 3 (API minimum)", "per_page=3" in CALLS[0][0], CALLS[0][0])

print("\n=== pixabay video best-stream pick ===")
code, out, res = run(["search", "flowers", "--type", "video", "--source", "pixabay"])
check("picks large over tiny", res[0]["download_url"] == "https://cdn/large.mp4", res[0]["download_url"])
check("thumbnail as preview", res[0]["preview_url"] == "https://cdn/large.jpg")

print("\n=== all-sources merge ===")
code, out, res = run(["search", "ocean", "--type", "video", "--all-sources"])
srcs = sorted({r["source"] for r in res})
check("merged 3 sources", srcs == ["coverr", "pexels", "pixabay"], srcs)

print("\n=== curated (no query) ===")
code, out, res = run(["search", "--type", "photo", "--limit", "5"])
check("uses /curated when no query", "api.pexels.com/v1/curated" in CALLS[0][0], CALLS[0][0])

print("\n=== collections & categories ===")
code, out, res = run(["collections", "--source", "pexels"])
check("pexels featured collections", "collections/featured" in CALLS[0][0], CALLS[0][0])
check("collection fields", res[0]["media_count"] == 6)
code, out, res = run(["collections", "--source", "coverr"])
check("coverr collections", "api.coverr.co/collections" in CALLS[0][0], CALLS[0][0])
check("coverr page is 0-indexed", "page=0" in CALLS[0][0], CALLS[0][0])
check("video_count derived", res[0]["video_count"] == 3)
code, out, res = run(["categories"])
check("coverr categories", "api.coverr.co/categories" in CALLS[0][0], CALLS[0][0])
check("category name", res[0]["name"] == "Business & Work")
code, out, res = run(["collection-media", "9mp14cx", "--source", "pexels", "--type", "photo"])
check("type mapped to 'photos'", "type=photos" in CALLS[0][0], CALLS[0][0])

print("\n=== get by id ===")
code, out, res = run(["get", "pexels", "2014422", "--type", "photo"])
check("photos/:id endpoint", "api.pexels.com/v1/photos/2014422" in CALLS[0][0], CALLS[0][0])
code, out, res = run(["get", "pexels", "1448735", "--type", "video"])
check("videos/videos/:id endpoint", "/videos/videos/1448735" in CALLS[0][0], CALLS[0][0])

print("\n=== no results path ===")
sm.http_json = lambda url, headers=None, use_cache=True, retries=3: {"photos": [], "hits": []}
code, out, res = run(["search", "zzzz", "--type", "photo"])
check("exit code 1 on empty", code == 1, code)
check("reports sources tried", "sources_tried" in out, out[:120])
check("gives a hint", "hint" in out)
sm.http_json = fake_http_json

print("\n=== helpers ===")
check("slugify", sm.slugify("Cutting Wood With a Circular Saw!") == "cutting-wood-with-a-circular-saw", sm.slugify("Cutting Wood With a Circular Saw!"))
check("ext from mp4 url", sm.guess_ext("https://x/a/b.mp4?token=1", "video") == ".mp4")
check("ext fallback video", sm.guess_ext("https://storage.coverr.co/videos/abc/download?token=t", "video") == ".mp4")
check("ext fallback photo", sm.guess_ext("https://images.pexels.com/photos/1/x", "photo") == ".jpg")
check("orient square", sm._orient(1000, 1000) == "square")
check("orient portrait", sm._orient(1080, 1920) == "portrait")

print("\n=== download + credits (mocked fetch) ===")
import tempfile
tmp = tempfile.mkdtemp()
sm.download_file = lambda url, dest: (open(dest, "wb").write(b"x" * 100), 100)[1]
sm.coverr_ping_download = lambda vid: True
code, out, res = run(["search", "city", "--type", "background", "--limit", "1", "--download", tmp])
files = sorted(os.listdir(tmp))
check("file written", any(f.endswith(".mp4") for f in files), files)
check("filename has source+id", any(f.startswith("coverr-S1YbPl1NfI-") for f in files), files)
check("CREDITS.md written", "CREDITS.md" in files, files)
credits = open(os.path.join(tmp, "CREDITS.md")).read()
check("credits mention Coverr", "Coverr" in credits, credits)
check("local_path in output", res[0].get("local_path"), res[0])
check("coverr stats pinged", res[0].get("stats_pinged") is True, res[0])

print("\n" + ("ALL PASS" if not FAILS else f"{len(FAILS)} FAILURES: {FAILS}"))
sys.exit(1 if FAILS else 0)
