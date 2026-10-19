#!/usr/bin/env python3
"""Find and extract the original V3 screen JSON(s) for a screen being migrated.

Usage: python3 fetch_v3.py "<screen words>" [out_dir]
   e.g. python3 fetch_v3.py "new edit estimate"

Downloads the "v3-screen-exports.zip" attachment from the V4 Screen Migration Confluence page once
(cached in ~/.cache/method-v4/), then lists the screens whose file name or screen name matches every
word, and extracts the matches to out_dir. Same credentials as fetch_guide.py.
Exit 2 = no credentials, 1 = fetch failed, 3 = no match.
"""
import json, os, re, sys, tempfile, zipfile, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_guide import BASE, PAGE_ID, creds, get  # noqa: E402
import base64  # noqa: E402

ZIP_NAME = "v3-screen-exports.zip"
CACHE = os.path.expanduser("~/.cache/method-v4")


def main():
    if len(sys.argv) < 2:
        print(__doc__); return 2
    words = [w for w in re.split(r"[\s/_-]+", sys.argv[1].lower()) if w]
    out = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="v3-screen-")
    email, token = creds()
    if not (email and token):
        print("NO_CREDENTIALS: download v3-screen-exports.zip from the Confluence page and attach the screen JSON")
        return 2
    auth = base64.b64encode(f"{email}:{token}".encode()).decode()
    try:
        atts = get(f"{BASE}/rest/api/content/{PAGE_ID}/child/attachment?filename={ZIP_NAME}&expand=version", auth)["results"]
    except Exception as e:  # noqa: BLE001
        print(f"FETCH_FAILED: {e}"); return 1
    if not atts:
        print(f"FETCH_FAILED: {ZIP_NAME} is not attached to the page"); return 1
    att = atts[0]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"v3-screen-exports-v{att['version']['number']}.zip")
    if not os.path.exists(path):
        open(path, "wb").write(get(BASE + att["_links"]["download"], auth, raw=True))
    z = zipfile.ZipFile(path)
    hits = []
    for n in z.namelist():
        if not n.endswith(".json") or "/" not in n:
            continue
        fname = n.rsplit("/", 1)[-1].lower()
        if all(w in fname for w in words):
            hits.append(n)
    if not hits:  # fall back to the screen name inside each file
        for n in z.namelist():
            if n.endswith(".json"):
                try:
                    d = json.loads(z.read(n))
                    nm = (d.get("Data", {}).get("screen", {}) or {}).get("name", "") if isinstance(d, dict) else ""
                except Exception:  # noqa: BLE001
                    continue
                if nm and all(w in nm.lower() for w in words):
                    hits.append(n)
    if not hits:
        print("NO_MATCH: try fewer or different words; see screen-index.md in the zip"); return 3
    os.makedirs(out, exist_ok=True)
    for n in hits[:12]:
        dest = os.path.join(out, n.rsplit("/", 1)[-1])
        if not os.path.realpath(dest).startswith(os.path.realpath(out)):
            continue
        open(dest, "wb").write(z.read(n))
        try:
            nm = json.load(open(dest)).get("Data", {}).get("screen", {}).get("name", "")
        except Exception:  # noqa: BLE001
            nm = ""
        print(f"match: {dest}  ({nm})")
    if len(hits) > 12:
        print(f"... {len(hits) - 12} more matches; narrow the words")
    return 0


if __name__ == "__main__":
    sys.exit(main())
