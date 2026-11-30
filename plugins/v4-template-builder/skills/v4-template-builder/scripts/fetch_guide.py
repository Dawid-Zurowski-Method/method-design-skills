#!/usr/bin/env python3
"""Fetch the live V4 design principles from Confluence.

Usage: python3 fetch_guide.py [out_dir]
Needs ATLASSIAN_EMAIL + ATLASSIAN_API_TOKEN (env) or ~/.config/method-v4/credentials (email=..., token=...).
Writes page.md, guide.md, the reference template JSON, v4_check.py and tree.py to out_dir and prints a summary.
Exit 2 = no credentials, 1 = fetch failed.
"""
import base64, html, json, os, re, sys, tempfile, urllib.parse, urllib.request

BASE = "https://method.atlassian.net/wiki"
PAGE_ID = "1338474556"
SAS_PAGE_ID = "1403584513"  # No-code Screen Review: V4 Stock Apps Standards (only review checklist for stock app screens)


def creds():
    email, token = os.environ.get("ATLASSIAN_EMAIL"), os.environ.get("ATLASSIAN_API_TOKEN")
    path = os.path.expanduser("~/.config/method-v4/credentials")
    if not (email and token) and os.path.exists(path):
        kv = dict(l.strip().split("=", 1) for l in open(path) if "=" in l)
        email, token = kv.get("email"), kv.get("token")
    return email, token


def get(url, auth, raw=False):
    req = urllib.request.Request(url, headers={"Authorization": "Basic " + auth, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data if raw else json.loads(data)


def to_text(storage):
    s = re.sub(r"<(h[1-6])[^>]*>", "\n\n## ", storage)
    s = re.sub(r"<li[^>]*>", "\n- ", s)
    s = re.sub(r"<(p|br|tr)[^>]*/?>", "\n", s)
    s = re.sub(r"<!\[CDATA\[.*?\]\]>", "", s, flags=re.S)
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return re.sub(r"\n\s*\n+", "\n\n", s).strip()


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="v4-guide-")
    os.makedirs(out, exist_ok=True)
    email, token = creds()
    if not (email and token):
        print("NO_CREDENTIALS: set ATLASSIAN_EMAIL/ATLASSIAN_API_TOKEN or ~/.config/method-v4/credentials")
        sys.exit(2)
    auth = base64.b64encode(f"{email}:{token}".encode()).decode()
    try:
        page = get(f"{BASE}/rest/api/content/{PAGE_ID}?expand=body.storage,version", auth)
        storage = page["body"]["storage"]["value"]
        atts = get(f"{BASE}/rest/api/content/{PAGE_ID}/child/attachment?limit=100&expand=version", auth)["results"]
    except Exception as e:  # noqa: BLE001
        print(f"FETCH_FAILED: {e}")
        sys.exit(1)

    open(os.path.join(out, "page.md"), "w").write(to_text(storage))
    # Method AI principles: own section on the page, owned by NCNG. Rules are the bullets under "Rules".
    ai = re.search(r"<h1[^>]*>\s*Method AI principles\s*</h1>(.*?)(?=<h1[^>]*>|$)", storage, re.S)
    ai_rules = []
    if ai:
        rules_part = ai.group(1).split("<strong>Rules</strong>", 1)[-1]
        ai_rules = [r for r in (to_text(li) for li in re.findall(r"<li[^>]*>(.*?)</li>", rules_part, re.S))
                    if r and "not filled in yet" not in r.lower()]
        open(os.path.join(out, "method_ai.md"), "w").write(
            "# Method AI principles (live)\n\n" + ("\n".join(f"- {r}" for r in ai_rules) or "(none published yet)") + "\n")
    # The page decides which files are current: use the attachments it references, newest version.
    referenced = re.findall(r'ri:filename="([^"]+)"', storage)
    by_title = {a["title"]: a for a in atts}

    def pick(ext):
        for name in referenced:
            if name.lower().endswith(ext) and name in by_title:
                return by_title[name]
        cands = [a for a in atts if a["title"].lower().endswith(ext)]
        return max(cands, key=lambda a: a["version"]["when"]) if cands else None

    result = {"page_version": page["version"]["number"], "page_updated": page["version"]["when"][:10], "out_dir": out,
              "method_ai_rules": len(ai_rules) if ai else "SECTION MISSING"}
    md, js = pick(".md"), pick(".json")
    if md:
        text = get(BASE + md["_links"]["download"], auth, raw=True).decode("utf-8")
        open(os.path.join(out, "guide.md"), "w").write(text)
        m = re.search(r"Version\s+([\d.]+)", text)
        result.update(guide_file=md["title"], guide_version=m.group(1) if m else "?")
        for name in ("v4_check.py", "tree.py"):
            m = re.search(r"###\s+" + re.escape(name) + r"\s*\n```python\n(.*?)\n```", text, re.S)
            if m:
                open(os.path.join(out, name), "w").write(m.group(1) + "\n")
                result[name] = os.path.join(out, name)
    if js:
        dest = os.path.join(out, js["title"].replace("/", "-"))
        open(dest, "wb").write(get(BASE + js["_links"]["download"], auth, raw=True))
        result["template_json"] = dest
    try:
        sas = get(f"{BASE}/rest/api/content/{SAS_PAGE_ID}?expand=body.storage,version", auth)
        sas_text = to_text(sas["body"]["storage"]["value"])
        open(os.path.join(out, "sas.md"), "w").write(sas_text)
        m = re.search(r"Version:\s*([\d.]+)", sas_text)
        result.update(sas=os.path.join(out, "sas.md"), sas_version=m.group(1) if m else f"page v{sas['version']['number']}")
    except Exception as e:  # noqa: BLE001
        result["sas"] = f"FETCH_FAILED ({e}); read page {SAS_PAGE_ID} with the connector"
    for k, v in result.items():
        print(f"{k}: {v}")
    if not md:
        print("WARNING: no MD guide attachment found on the page")


if __name__ == "__main__":
    main()
