#!/usr/bin/env python3
"""Build the Absolute Escapes Meta Ads dashboard from a month data file.

usage: python3 build.py data/YYYY-MM.json OUT_DIR
writes OUT_DIR/dashboard.html (fragment, for the Artifact publish)
   and OUT_DIR/index.html     (full standalone document, for Netlify and the repo copy)
Exits non-zero, printing every problem, if the numbers don't reconcile.
"""
import json, sys, os, datetime

here = os.path.dirname(os.path.abspath(__file__))
src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src))
errs, warns = [], []

def close(a, b, tol, what):
    if abs(a - b) > tol:
        errs.append(f"{what}: {a:.2f} vs {b:.2f}")

A, C = d["account"], d["campaigns"]
S = [c for c in C if c["group"] == "signup"]
need_c = ["name", "label", "full", "group", "status", "spend", "impressions", "clicks", "link_clicks", "registrations"]
for c in C:
    for k in need_c:
        if k not in c:
            errs.append(f"campaign {c.get('name')}: missing {k}")
    if c["group"] == "traffic" and not c.get("lpv"):
        errs.append(f"traffic campaign {c['name']}: missing lpv")
for k in ["spend", "impressions", "reach", "frequency", "clicks", "link_clicks", "registrations"]:
    if k not in A:
        errs.append(f"account: missing {k}")
if errs:
    print("\n".join(errs)); sys.exit(1)

close(sum(c["spend"] for c in C), A["spend"], 0.10, "campaign spend total vs account spend")
close(sum(c["clicks"] for c in C), A["clicks"], 3, "campaign clicks vs account clicks")
close(sum(c["impressions"] for c in C), A["impressions"], 5, "campaign impressions vs account impressions")
if sum(c["registrations"] for c in C) != A["registrations"]:
    errs.append(f"campaign registrations {sum(c['registrations'] for c in C)} != account {A['registrations']}")

# daily: one row per day, contiguous, start..end
st = datetime.date.fromisoformat(d["period"]["start"]); en = datetime.date.fromisoformat(d["period"]["end"])
dates = [x["date"] for x in d["daily"]]
want = [(st + datetime.timedelta(i)).isoformat() for i in range((en - st).days + 1)]
if dates != want:
    errs.append(f"daily dates don't run {want[0]}..{want[-1]} one per day (got {len(dates)} rows)")
labels = {c["label"] for c in S}
for x in d["daily"]:
    for k in x["regs"]:
        if k not in labels:
            errs.append(f"daily {x['date']}: regs key '{k}' is not a sign-up campaign label")
# daily regs cover the sign-up campaigns only (traffic campaigns can record the odd registration)
if sum(sum(x["regs"].values()) for x in d["daily"]) != sum(c["registrations"] for c in S):
    errs.append(f"daily registrations {sum(sum(x['regs'].values()) for x in d['daily'])} != sign-up campaigns {sum(c['registrations'] for c in S)}")
close(sum(x["spend"] for x in d["daily"]), sum(c["spend"] for c in S), 0.15, "daily WHW spend vs sign-up campaign spend")
for c in S:
    dr = sum(x["regs"].get(c["label"], 0) for x in d["daily"])
    if dr != c["registrations"]:
        errs.append(f"daily regs for {c['label']} = {dr}, campaign total = {c['registrations']}")

# ads: per campaign, ad registrations can't exceed the campaign's
for c in S:
    ar = sum(a["registrations"] for a in d["ads"] if a["campaign"].split(" · ")[0] == c["label"])
    if ar > c["registrations"]:
        errs.append(f"ads under {c['label']} have {ar} registrations, campaign has {c['registrations']}")
for a in d["ads"]:
    if a["campaign"].split(" · ")[0] not in labels:
        errs.append(f"ad {a['name']}: campaign '{a['campaign']}' should start with a sign-up campaign label")
for m in d.get("markers", []):
    if m["date"] not in want:
        warns.append(f"marker {m['label']} ({m['date']}) is outside the period and won't show")
if not d.get("notes"):
    errs.append("no notes")

for w in warns: print("warning:", w)
if errs:
    print("\n".join("ERROR: " + e for e in errs)); sys.exit(1)

tpl = open(os.path.join(here, "template.html")).read()
month = st.strftime("%B")
frag = tpl.replace("<title>Absolute Escapes Meta Ads</title>", f"<title>Absolute Escapes Meta Ads · {month}</title>", 1)
frag = frag.replace("__DATA__", json.dumps(d, ensure_ascii=False).replace("</", "<\\/"), 1)
i = frag.index("</style>") + len("</style>")
doc = ('<!doctype html>\n<html lang="en-GB">\n<head>\n<meta charset="utf-8">\n'
       '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
       + frag[:i] + '\n</head>\n<body style="margin:0">\n' + frag[i:].lstrip("\n") + '\n</body>\n</html>\n')
os.makedirs(out, exist_ok=True)
open(os.path.join(out, "dashboard.html"), "w").write(frag)
open(os.path.join(out, "index.html"), "w").write(doc)
regs = A["registrations"]; sS = sum(c["spend"] for c in S); rS = sum(c["registrations"] for c in S)
print(f"ok: {d['period']['start']}..{d['period']['end']} · spend £{A['spend']:.2f} · {regs} registrations · £{sS/rS:.2f} per reg (WHW)" if rS else "ok")
