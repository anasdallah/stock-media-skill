"""Validate key resolution: env > config file > bundled, plus setup/keys commands."""
import importlib, io, json, os, stat, sys, tempfile

FAILS = []
def check(label, cond, extra=""):
    print(("PASS  " if cond else "FAIL  ") + label + ("" if cond else "  <- " + str(extra)))
    if not cond:
        FAILS.append(label)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))

def fresh(env):
    """Reimport the module with a controlled environment."""
    for k in ("PEXELS_API_KEY", "PIXABAY_API_KEY", "COVERR_API_KEY",
              "STOCK_MEDIA_CONFIG", "STOCK_MEDIA_IGNORE_BUNDLED"):
        os.environ.pop(k, None)
    os.environ.update(env)
    if "stock_media" in sys.modules:
        del sys.modules["stock_media"]
    return importlib.import_module("stock_media")

def run(mod, argv):
    buf, err = io.StringIO(), io.StringIO()
    o, e = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = buf, err
    try:
        code = mod.main(argv)
    finally:
        sys.stdout, sys.stderr = o, e
    return code, buf.getvalue(), err.getvalue()

tmp = tempfile.mkdtemp()
cfg_path = os.path.join(tmp, "cfg", "config.json")

print("=== tier 3: bundled default ===")
sm = fresh({"STOCK_MEDIA_CONFIG": cfg_path})
key, origin = sm.resolve_key("pexels")
if sm.BUNDLED_KEYS.get("pexels"):
    check("bundled key found", key == sm.BUNDLED_KEYS["pexels"])
    check("origin reported as bundled", origin == "bundled default", origin)
else:
    check("public build ships no key", key is None, key)
    check("no phantom origin", origin is None, origin)
check("no config file created just by reading", not os.path.exists(cfg_path))

print("\n=== tier 2: config file beats bundled ===")
sm.save_config({"pexels": "USER_PEXELS_KEY"})
check("config file created", os.path.exists(cfg_path))
mode = stat.S_IMODE(os.stat(cfg_path).st_mode)
check("written 0600 (secrets)", mode == 0o600, oct(mode))
key, origin = sm.resolve_key("pexels")
check("config key wins over bundled", key == "USER_PEXELS_KEY", key)
check("origin names the config file", "config file" in origin, origin)
sm.BUNDLED_KEYS["coverr"] = sm.BUNDLED_KEYS["coverr"] or "TEST_BUNDLED"
check("other sources fall through to bundled", sm.resolve_key("coverr")[1] == "bundled default")

print("\n=== tier 1: env var beats everything ===")
sm = fresh({"STOCK_MEDIA_CONFIG": cfg_path, "PEXELS_API_KEY": "ENV_KEY"})
key, origin = sm.resolve_key("pexels")
check("env wins over config file", key == "ENV_KEY", key)
check("origin names the env var", "PEXELS_API_KEY" in origin, origin)
sm.BUNDLED_KEYS["pixabay"] = sm.BUNDLED_KEYS["pixabay"] or "TEST_BUNDLED"
check("untouched source falls through to bundled",
      sm.resolve_key("pixabay")[1] == "bundled default")

print("\n=== persistence across 'sessions' ===")
sm = fresh({"STOCK_MEDIA_CONFIG": cfg_path})
check("saved key survives reimport", sm.resolve_key("pexels")[0] == "USER_PEXELS_KEY")

print("\n=== shared build: bundled keys blanked ===")
sm = fresh({"STOCK_MEDIA_CONFIG": os.path.join(tmp, "empty", "c.json"),
            "STOCK_MEDIA_IGNORE_BUNDLED": "1"})
key, origin = sm.resolve_key("coverr")
check("no key resolves", key is None and origin is None, (key, origin))
try:
    sm.get_key("coverr")
    check("get_key raises when unset", False, "no exception")
except SystemExit as exc:
    msg = str(exc)
    check("get_key raises when unset", True)
    check("error is machine-taggable", msg.startswith("NO_KEY:coverr"), msg[:40])
    check("error says where to get a key", "coverr.co" in msg, msg[:80])
    check("error gives the exact fix command", "setup --coverr" in msg, msg)

print("\n=== keys command ===")
sm = fresh({"STOCK_MEDIA_CONFIG": cfg_path})
code, out, err = run(sm, ["keys"])
check("keys exits 0", code == 0)
check("reports configured sources", "OK" in out, out)
check("masks the key", "USER_PEXELS_KEY" not in out, out)
check("shows a masked form", "…" in out, out)
code, out, err = run(sm, ["keys", "--json"])
data = json.loads(out)
check("json has all 3 sources", sorted(data["sources"]) == ["coverr", "pexels", "pixabay"])
check("json marks configured", data["sources"]["pexels"]["configured"] is True)
check("json never leaks full key", "USER_PEXELS_KEY" not in out)

print("\n=== keys command on a bare install ===")
bare = os.path.join(tmp, "bare", "c.json")
sm2 = fresh({"STOCK_MEDIA_CONFIG": bare, "STOCK_MEDIA_IGNORE_BUNDLED": "1"})
code, out, err = run(sm2, ["keys"])
check("flags all as MISSING", out.count("MISSING") == 3, out)
check("tells user where to sign up", "pexels.com/api/new" in out, out)
check("notes config not yet created", "not created yet" in out, out)

print("\n=== setup command ===")
sm2 = fresh({"STOCK_MEDIA_CONFIG": bare, "STOCK_MEDIA_IGNORE_BUNDLED": "1"})
code, out, err = run(sm2, ["setup", "--pexels", "AAA", "--coverr", "BBB"])
check("setup exits 0", code == 0, err)
saved = json.load(open(bare))
check("both keys persisted", saved == {"pexels": "AAA", "coverr": "BBB"}, saved)
code, out, err = run(sm2, ["setup", "--pixabay", "CCC"])
saved = json.load(open(bare))
check("second setup merges, not overwrites", saved.get("pexels") == "AAA", saved)
check("new key added", saved.get("pixabay") == "CCC", saved)
sm2 = fresh({"STOCK_MEDIA_CONFIG": bare, "STOCK_MEDIA_IGNORE_BUNDLED": "1"})
code, out, err = run(sm2, ["keys"])
check("all 3 now OK after setup", out.count("OK") == 3, out)

print("\n=== setup with no args is helpful, not silent ===")
code, out, err = run(sm2, ["setup"])
check("exits 1", code == 1)
check("explains what to do", "setup --pexels" in err, err)
check("lists all signup URLs", err.count("http") >= 2 or "coverr.co" in err, err)

print("\n=== setup --path ===")
code, out, err = run(sm2, ["setup", "--path"])
check("prints config location", bare in out, out)

print("\n=== masking ===")
check("long key masked", sm.mask("abcdefghijklmnopqrstuvwx") == "abcd…uvwx")
check("short key fully hidden", sm.mask("abc") == "***")
check("none stays none", sm.mask(None) is None)

print("\n=== bad-key error names the source ===")
sm3 = fresh({"STOCK_MEDIA_CONFIG": cfg_path})
import urllib.error
def boom(*a, **k):
    raise urllib.error.HTTPError("https://api.pexels.com/v1/search", 401,
                                 "Unauthorized", {}, io.BytesIO(b"bad key"))
orig = sm3.urllib.request.urlopen
sm3.urllib.request.urlopen = boom
try:
    sm3.http_json("https://api.pexels.com/v1/search?query=x", use_cache=False)
    check("401 raises", False)
except SystemExit as exc:
    m = str(exc)
    check("401 raises", True)
    check("tagged BAD_KEY:pexels", m.startswith("BAD_KEY:pexels"), m[:40])
    check("names current key origin", "config file" in m, m[:200])
    check("gives fix command", "setup --pexels" in m, m[:250])
sm3.urllib.request.urlopen = orig

print("\n" + ("ALL PASS" if not FAILS else f"{len(FAILS)} FAILURES: {FAILS}"))
sys.exit(1 if FAILS else 0)
