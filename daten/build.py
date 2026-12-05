#!/usr/bin/env python3
"""Merge the researched calendars and render a printable HTML overview + CSV pivot."""
import csv, datetime as dt, html, json, sys
from collections import defaultdict
from pathlib import Path

SRC = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else SRC / "out"
OUT.mkdir(parents=True, exist_ok=True)

COLS = [  # key, header, sport class
    ("Alpin_Damen", "Alpin Damen", "alpin"),
    ("Alpin_Herren", "Alpin Herren", "alpin"),
    ("Springen_Damen", "Skispringen Damen", "spr"),
    ("Springen_Herren", "Skispringen Herren", "spr"),
    ("Kombi_Damen", "Kombination Damen", "kombi"),
    ("Kombi_Herren", "Kombination Herren", "kombi"),
    ("Biathlon", "Biathlon", "bia"),
]
# which columns an entry's category lands in
ROUTE = {
    "Alpin_Mixed": ["Alpin_Damen", "Alpin_Herren"],
    "Springen_Mixed": ["Springen_Damen", "Springen_Herren"],
    "Kombi_Mixed": ["Kombi_Damen", "Kombi_Herren"],
    "Biathlon_Damen": ["Biathlon"], "Biathlon_Herren": ["Biathlon"], "Biathlon_Mixed": ["Biathlon"],
}
WD = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
MONTHS = ["Jänner", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember"]
BIG = {"Weltmeisterschaft", "Vierschanzentournee", "Weltcup-Finale"}

events = []
for f in ["alpin.json", "springen.json", "kombi.json", "biathlon.json"]:
    p = SRC / f
    if p.exists():
        events += json.loads(p.read_text())
import re
# research notes carry provenance chatter; keep only what helps a reader
NOISE = re.compile(r"lt\.|Wikipedia|FIS|sportschau|Recherche|eBilet|schneehoehen|zählt nicht|Stand |Ortszeit|"
                   r"echo24|Quelle|vorläufig|unklar|inoffiziell|Format|Start steht|Sieg", re.I)
def clean_note(n):
    if not n:
        return None
    parts = [p.strip() for p in re.split(r";\s*", n) if p.strip() and not NOISE.search(p)]
    return "; ".join(parts) or None

for e in events:
    e["d"] = dt.date.fromisoformat(e["date"])
    e["note"] = clean_note(e.get("note"))
    if e.get("status") == "verschoben":
        e["status"] = "geplant"
    if e.get("event") == "Saisonauftakt":
        e["event"] = None

today = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.date.today()
season = [e for e in events if e.get("status") != "abgesagt" or True]

by_day = defaultdict(lambda: defaultdict(list))
for e in events:
    for col in ROUTE.get(e["category"], [e["category"]]):
        by_day[e["d"]][col].append(e)

def gender_tag(e):
    c = e["category"]
    if c.startswith("Biathlon"):
        return {"Biathlon_Damen": "D", "Biathlon_Herren": "H", "Biathlon_Mixed": "Mix"}[c]
    return "Mix" if c.endswith("Mixed") else None

def cell(items):
    items = sorted(items, key=lambda e: (e.get("time") or "99:99"))
    out = []
    for e in items:
        cls = ["ev"]
        st = e.get("status")
        if st == "abgesagt": cls.append("cx")
        if e.get("event") in BIG: cls.append("big")
        if e.get("nation") == "AUT": cls.append("aut")
        t = f'<span class="t">{e["time"]}</span> ' if e.get("time") else ""
        g = gender_tag(e)
        g = f'<span class="g g{g}">{g}</span> ' if g else ""
        ev = e.get("event")
        evh = f'<span class="tag">{html.escape(ev)}</span>' if ev and ev not in ("Nachtslalom", "Nacht-Riesenslalom") else ""
        if ev in ("Nachtslalom", "Nacht-Riesenslalom"): evh = '<span class="tag">Nachtrennen</span>'
        note = e.get("note")
        noteh = f'<span class="note">{html.escape(note)}</span>' if note else ""
        if st == "abgesagt" and not note: noteh = '<span class="note">abgesagt</span>'
        out.append(
            f'<div class="{" ".join(cls)}">{t}{g}<b>{html.escape(e["discipline"])}</b> '
            f'<span class="pl">{html.escape(e["place"])}&nbsp;<span class="nat">{e["nation"]}</span></span>'
            f'{evh}{noteh}</div>')
    return "".join(out)

days = sorted(by_day)
rows = []
cur_month = None
for d in days:
    if (d.year, d.month) != cur_month:
        cur_month = (d.year, d.month)
        rows.append(f'<tr class="month" data-past="{int(dt.date(d.year, d.month, 28) < today and (d.year, d.month) != (today.year, today.month))}">'
                    f'<th colspan="{len(COLS)+1}">{MONTHS[d.month-1]} {d.year}</th></tr>')
    cls = ["day"]
    if d.weekday() >= 5: cls.append("we")
    if d < today: cls.append("past")
    if d == today: cls.append("today")
    kw = d.isocalendar()[1]
    tds = "".join(f'<td class="c-{k} {s}">{cell(by_day[d][k])}</td>' for k, _, s in COLS)
    rows.append(f'<tr class="{" ".join(cls)}" data-kw="{kw}" data-d="{d.isoformat()}"><th class="date"><span class="wd">{WD[d.weekday()]}</span> '
                f'{d:%d.%m.}</th>{tds}</tr>')

counts = defaultdict(int)
for e in events:
    if e.get("status") != "abgesagt":
        counts[e["category"].split("_")[0]] += 1
first, last = min(e["d"] for e in events), max(e["d"] for e in events)

ths = "".join(f'<th class="c-{k} {s}">{h}</th>' for k, h, s in COLS)
toggles = "".join(f'<label><input type="checkbox" checked data-col="{k}"> {h}</label>' for k, h, _ in COLS)

page = (SRC / "template.html").read_text()
page = (page.replace("{{THEAD}}", ths)
            .replace("{{ROWS}}", "\n".join(rows))
            .replace("{{TOGGLES}}", toggles)
            .replace("{{RANGE}}", f"{first:%d.%m.%Y} – {last:%d.%m.%Y}")
            .replace("{{STAND}}", f"{today:%d.%m.%Y}")
            .replace("{{COUNTS}}", " · ".join(f"{n} {k}" for k, n in [
                ("Alpin", counts["Alpin"]), ("Skispringen", counts["Springen"]),
                ("Kombination", counts["Kombi"]), ("Biathlon", counts["Biathlon"])])))
(OUT / "index.html").write_text(page)

# CSV in the layout of last year's pivot (semicolon, BOM, dd.mm.yy)
with open(OUT / "Skiweltcup-Uebersicht-2026-27.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh, delimiter=";")
    w.writerow(["Datum"] + [h for _, h, _ in COLS])
    for e in sorted(events, key=lambda e: (e["d"], e.get("time") or "")):
        txt = " ".join(x for x in [e.get("time") and e["time"] + " -", e["discipline"],
                                   f'{e["place"]} ({e["nation"]})', e.get("event") and f'[{e["event"]}]',
                                   e.get("status") == "abgesagt" and "ABGESAGT"] if x)
        cols = ROUTE.get(e["category"], [e["category"]])
        w.writerow([f'{e["d"]:%d.%m.%y}'] + [txt if k in cols else "" for k, _, _ in COLS])
print(f"{len(events)} events, {len(days)} days, {first}..{last} -> {OUT}")
