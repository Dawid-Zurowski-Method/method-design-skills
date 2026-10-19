#!/usr/bin/env python3
"""Inventory a V3 (or V4) Method screen JSON: every interactive element, plus anything the screen
shows or hides depending on the accounting version.

Usage:
  python3 v3_inventory.py <screen.json> [--version-label QBO] [<other-version.json> --version-label Xero ...]
  python3 v3_inventory.py <screen.json> --json      # machine-readable output

Accepts both a raw export ({"controls": ...}) and a designer API capture ({"Data": {"screen": ...}}).
With two or more files (one per accounting version), also prints which elements exist on which version.
"""
import json, re, sys
from collections import defaultdict

INTERACTIVE = {"TXT", "TXA", "DRP", "DTP", "CHK", "TGL", "RAD", "BTN", "BGR", "BGI", "EDT", "ADR",
               "TAG", "DOC", "SIG", "SYW", "GRD", "PIC"}
# Accounting versions and the AccountingSoftware system value each one reports.
# ASSUMPTION (verify once PL-66761 ships): QBO = "QuickBooks Online", QBOG = "QuickBooks Online Global",
# QBDT = "QuickBooks Desktop", Xero = "Xero". The raw condition is always printed next to the reading.
VERSIONS = {"QBO": "QuickBooks Online", "QBOG": "QuickBooks Online Global", "QBDT": "QuickBooks Desktop", "Xero": "Xero"}
ALL = frozenset(VERSIONS)
OPS = {4: "==", 5: "!=", 10: "CONTAINS", 11: "STARTS WITH", 12: "ENDS WITH", 13: "DOES NOT CONTAIN",
       17: "IN LIST", 18: "NOT IN LIST", 2: "AND", 3: "OR"}


def load(path):
    d = json.load(open(path, encoding="utf-8"))
    if isinstance(d, dict) and "Data" in d and isinstance(d["Data"], dict) and "screen" in d["Data"]:
        d = d["Data"]["screen"]
    if not isinstance(d, dict) or "controls" not in d:
        raise SystemExit(f"{path}: not a screen export (no 'controls'); skip it")
    return d


def label(c):
    return (c.get("caption") or "").strip() or c.get("name") or c.get("id", "")[:8]


def _match(op, value):
    """Versions whose AccountingSoftware value satisfies `AccountingSoftware <op> value`, or None if unknown."""
    v = (value or "").strip()
    out = set()
    for k, real in VERSIONS.items():
        r = real.lower(); x = v.lower()
        if op == 4: ok = r == x
        elif op == 5: ok = r != x
        elif op == 10: ok = x in r
        elif op == 11: ok = r.startswith(x)
        elif op == 12: ok = r.endswith(x)
        elif op == 13: ok = x not in r
        elif op == 17: ok = r in [i.strip().lower() for i in x.split(",")]
        elif op == 18: ok = r not in [i.strip().lower() for i in x.split(",")]
        else: return None
        if ok: out.add(k)
    return frozenset(out)


def read_condition(expr):
    """Turn an If...then ExpressionList into (readable text, versions-if-true or None)."""
    toks = []
    for e in expr or []:
        if e.get("Source"):
            src = e["Source"]
            toks.append(("val", src.get("Value"), src.get("ValueType")))
        elif e.get("Operation") is not None:
            toks.append(("op", e["Operation"]))
    text = " ".join(
        (f"[{t[1]}]" if t[0] == "val" and t[2] == 6 else f'"{t[1]}"' if t[0] == "val" else OPS.get(t[1], "")).strip()
        for t in toks).replace("  ", " ").strip()
    if "AccountingSoftware" not in text:
        return text, None
    # Simple single comparisons and AND/OR chains of them, all on AccountingSoftware.
    sets, joins, i = [], [], 0
    core = [t for t in toks if not (t[0] == "op" and t[1] in (0, 1))]
    while i < len(core):
        t = core[i]
        if t[0] == "val" and t[1] == "AccountingSoftware" and i + 1 < len(core) and core[i + 1][0] == "op":
            op = core[i + 1][1]
            val = core[i + 2][1] if i + 2 < len(core) and core[i + 2][0] == "val" else ""
            m = _match(op, val)
            if m is None:
                return text, None
            sets.append(m); i += 3 if val else 2
        elif t[0] == "op" and t[1] in (2, 3):
            joins.append(t[1]); i += 1
        else:
            return text + "  (mixed with other conditions)", None
    if not sets:
        return text, None
    res = sets[0]
    for j, st in zip(joins, sets[1:]):
        res = res & st if j == 2 else res | st
    return text, frozenset(res)


def walk_conditions(obj, found, scope):
    """Follow If...then branches. `scope` is the set of accounting versions the current branch runs on
    (or None when no accounting condition applies). Record every Show/Hide Controls action under one."""
    if isinstance(obj, list):
        for v in obj:
            walk_conditions(v, found, scope)
        return
    if not isinstance(obj, dict):
        return
    if obj.get("Type") == "If...then":
        text, true_set = read_condition(obj.get("ExpressionList"))
        if true_set is not None:
            base, prev = (scope[0], scope[1] + " > ") if scope else (ALL, "")
            walk_conditions(obj.get("ActionSetOnTrue"), found, (base & true_set, prev + text))
            walk_conditions(obj.get("ActionSetOnFalse"), found, (base - true_set, prev + "NOT " + text))
        else:
            walk_conditions(obj.get("ActionSetOnTrue"), found, scope)
            walk_conditions(obj.get("ActionSetOnFalse"), found, scope)
        return
    if obj.get("Type") == "Show/Hide Controls" and scope is not None:
        versions, cond = scope
        for ctu in obj.get("ControlsToUpdate") or []:
            mode = {0: "hide", 1: "show", 2: "toggle"}.get(ctu.get("ToggleOptions"), "show/hide")
            found[ctu.get("ControlId")].add((mode, tuple(sorted(versions)), cond))
    for v in obj.values():
        if isinstance(v, (dict, list)):
            walk_conditions(v, found, scope)


def summarize(rules, starts_visible):
    """Best reading of which versions show the control, plus the raw rules."""
    shown = set(ALL) if starts_visible else set()
    for mode, vers, _ in sorted(rules, key=lambda r: r[0] != "hide"):
        if mode == "show": shown |= set(vers)
        elif mode == "hide": shown -= set(vers)
    order = ["QBO", "QBOG", "QBDT", "Xero"]
    reading = "all versions" if shown == set(ALL) else ("none" if not shown else ", ".join(v for v in order if v in shown))
    raw = sorted({f"{m} on {'/'.join(v) or 'no version'} ({c})" for m, v, c in rules})
    return reading, raw


def inventory(path):
    s = load(path)
    controls = s.get("controls") or []
    byid = {c.get("id"): c for c in controls}
    edt_cols = {}
    for c in controls:
        if c.get("Type") == "EDT":
            for col in c.get("columns") or []:
                cid = col.get("controlId") or col.get("id")
                edt_cols[cid] = f"{label(c)} > {col.get('caption') or col.get('name') or cid}"
    conds = defaultdict(set)
    walk_conditions(s.get("actionSets") or {}, conds, None)
    walk_conditions(s.get("events") or {}, conds, None)
    items = []
    for c in controls:
        t = c.get("Type")
        if t not in INTERACTIVE:
            continue
        items.append({
            "id": c.get("id"), "type": t, "name": c.get("name"), "caption": label(c),
            "field": (c.get("model") or {}).get("viewName") if isinstance(c.get("model"), dict) else None,
            "visible": c.get("visible", True),
            "accounting": summarize(conds[c.get("id")], c.get("visible", True) is not False) if c.get("id") in conds else None,
        })
    cond_cols = [{"column": edt_cols[k], "accounting": summarize(v, True)} for k, v in conds.items() if k in edt_cols]
    unknown = [k for k in conds if k not in byid and k not in edt_cols]
    return {"screen": s.get("name"), "file": path, "interactive": items, "conditional_columns": cond_cols,
            "conditional_unknown_ids": unknown,
            "uses_accounting_logic": "AccountingSoftware" in json.dumps(s.get("actionSets") or {})}


def key(i):
    """Match the same element across versions by type + visible label (names differ between versions)."""
    cap = re.sub(r"[^a-z0-9]+", " ", (i["caption"] or i["name"] or "").lower()).strip()
    return (i["type"], cap)


def main(argv):
    as_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    files, labels = [], []
    i = 0
    while i < len(argv):
        if argv[i] == "--version-label":
            labels[-1] = argv[i + 1]; i += 2; continue
        files.append(argv[i]); labels.append(f"v{len(files)}"); i += 1
    if not files:
        print(__doc__); return 2
    invs = [inventory(f) for f in files]
    if as_json:
        print(json.dumps({"labels": labels, "inventories": invs}, indent=1)); return 0
    for lab, inv in zip(labels, invs):
        print(f"=== {inv['screen']}  [{lab}]  {len(inv['interactive'])} interactive elements  "
              f"accounting logic on screen: {'yes' if inv['uses_accounting_logic'] else 'no'}")
        for it in inv["interactive"]:
            extra = f" | ACCOUNTING: shown on {it['accounting'][0]}  <- " + "; ".join(it["accounting"][1]) if it["accounting"] else ""
            hidden = "" if it["visible"] is not False else " (starts hidden)"
            print(f"  {it['type']:4} {it['caption']!s:40.40} name={it['name']} view={it['field']}{hidden}{extra}")
        for col in inv["conditional_columns"]:
            print(f"  COL  {col['column']} | ACCOUNTING: shown on {col['accounting'][0]}  <- {'; '.join(col['accounting'][1])}")
        if inv["conditional_unknown_ids"]:
            print(f"  note: {len(inv['conditional_unknown_ids'])} accounting-conditional ids not found in controls")
    if len(invs) > 1:
        print("=== Presence by accounting version")
        allk = {}
        for lab, inv in zip(labels, invs):
            for it in inv["interactive"]:
                allk.setdefault(key(it), {"caption": it["caption"], "type": it["type"], "on": set()})["on"].add(lab)
        for k, v in sorted(allk.items(), key=lambda kv: (len(kv[1]["on"]), kv[1]["caption"])):
            if len(v["on"]) < len(labels):
                print(f"  {v['type']:4} {v['caption']!s:40.40} only on: {', '.join(sorted(v['on']))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
