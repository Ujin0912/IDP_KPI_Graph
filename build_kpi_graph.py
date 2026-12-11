"""
build_kpi_graph.py
--------------------------------------------------------------------
Der Nutzer liefert NUR Messwerte (je Prozess). Das Programm sucht selbst alle KPIs
aus dem Katalog, die daraus berechenbar sind, und zeigt den Graphen in einem
interaktiven PyVis-Fenster (HTML im Browser).

  Das Skript liegt in Tools/; Resources/ und Output/ liegen eine Ebene hoeher (../).

  Resources/kpi_catalogue.csv     : KPI-Vorlagen (Formel, Dimension, Ziel, Ebenen).
                                    Modifizierbar/Anzeigbar mit kpi_catalogue_gui.py
  Resources/measure_catalogue.csv : Messgroessen-Vorlagen.
  Resources/structure.csv         : Struktur Company > Factory > Line > Work Cell > Process
                                    (Spalten node_id;label;level). Die node_id ist der ganze
                                    Pfad, z.B. C1-F1-L1-W1-P1; der Elternknoten ergibt sich
                                    daraus (C1-F1-L1-W1). Eine Spalte parent wird ignoriert.
  Resources/measure_data.csv      : eingereichte Messwerte (je Messgroesse UND Prozess)

  Zeilen, die mit '#' beginnen, gelten in allen CSV-Dateien als auskommentiert und
  werden ignoriert (die Kopfzeile darf nicht auskommentiert werden).

  CONVERT_EXCEL = True (Konfiguration): wandelt vorher die beiden Excel-Kataloge aus
  Resources/ in CSV um und setzt sich danach selbst wieder auf False.

Ebenen:
  - Company > Factory > Line > Work Cell > Process
  - MEASURE_MIN_LEVEL / KPI_MIN_LEVEL (Konfiguration): Messgroessen bzw. KPIs werden erst
    ab dieser Ebene aufwaerts im Graphen angezeigt. Berechnet wird weiterhin mit allem.
    Messgroessen, die nur in ausgeblendete KPIs einfliessen, werden mit ausgeblendet.


Auswahl-Regeln:
  1) RELEVANZ: Ein KPI kommt in den Graphen, wenn ALLE seine Eingaenge berechenbar sind -
     bei einer Summe also alle Kind-Knoten (z.B. alle Work Cells der Linie).
  2) FAKTOR (Standard 0.9): Eine Formel-Kante "Kind -> Eltern" wird nur behalten, wenn das
     Kind den Eltern-KPI um mindestens (1 - Faktor) = 10% beeinflusst (Elastizitaet).
     Summen-Kanten zwischen den Ebenen bleiben sichtbar (siehe PRUNE_SUM_EDGES).

  Der berechnete KPI-Wert nutzt weiterhin ALLE Eingaben (exakt); der Faktor blendet
  nur schwache Einfluesse aus der Darstellung aus. Ausgeblendeter Anteil wird je KPI
  als Tooltip und im Log vermerkt.
"""

import csv
import re
from collections import defaultdict
from pathlib import Path

from pyvis.network import Network      # pip install pyvis

BASE = Path(__file__).resolve().parent   # Projektordner (Skript liegt in Tools/)
RES = BASE / "Resources"
OUT = BASE / "Output"
OUT.mkdir(exist_ok=True)

# --- Konfiguration ---------------------------------------------------------
LEVELS = ["Company", "Factory", "Line", "Work Cell", "Process"]   # Ebenen, von oben nach unten

DIMENSIONS = {
    "Environmental": "#1B9E77",   # gruen
    "Economic":      "#D95F02",   # orange
    "Social":        "#7570B3",   # violett
}
FALLBACK_COLOR = "#999999"
LEVEL_LIGHTEN = 0.15              # pro Struktur-Ebene heller (Company am kraeftigsten)

RELEVANCE_FACTOR = 0.9           # 0.9 => Einfluesse < 10% werden ausgeblendet
MIN_IMPACT = 1 - RELEVANCE_FACTOR
EPS = 1e-3                        # kleine Stoerung fuer die numerische Elastizitaet
PRUNE_SUM_EDGES = False          # True: auch Summen-Kanten unter der Schwelle ausblenden
                                 # (sonst verschwinden z.B. kleine Work Cells aus ihrer Linie)

# Messgroessen erst ab dieser Ebene aufwaerts ANZEIGEN (Berechnung nutzt weiterhin alle).
# "Process" = alle anzeigen, "Work Cell" = Prozess-Messgroessen ausblenden, ...
MEASURE_MIN_LEVEL = "Work Cell"
# Dasselbe fuer KPIs: "Work Cell" = alle anzeigen, "Line" = nur Line, Factory, Company, ...
KPI_MIN_LEVEL = "Work Cell"

MAX_SIZE = 60.0                  # groesster Knoten
MIN_RATIO = 0.25                 # kleinster Knoten = 25% des groessten

# Rahmenfarbe des Knotens = Zielstatus
STATUS_BORDER = {"reached": "#2E7D32", "missed": "#C62828", "no target": "#9E9E9E"}

OPEN_IN_BROWSER = True           # HTML nach dem Erzeugen automatisch oeffnen
# True: vor dem Graphen Resources/kpi_catalogue.xlsx und measure_catalogue.xlsx in CSV
# umwandeln (Tools/excel_to_csv.py). Ueberschreibt die CSVs inkl. GUI-Aenderungen!
# Wird nach erfolgreicher Umwandlung automatisch wieder auf False gesetzt.
CONVERT_EXCEL = False


# --- Hilfen ----------------------------------------------------------------
def read(path):
    """CSV einlesen; Zeilen mit '#' am Anfang (auskommentiert) werden uebersprungen."""
    with open(path, encoding="utf-8") as f:
        lines = (line for line in f if not line.lstrip().startswith("#"))
        return list(csv.DictReader(lines, delimiter=";"))


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#%02X%02X%02X" % rgb


def lighten(rgb, t):
    return tuple(int(round(c + (255 - c) * t)) for c in rgb)


def path(loc):
    """Ort als Pfad, z.B. 'BMW > Car Factory A > Painting Line A'."""
    names = []
    while loc:
        names.append(structure[loc]["label"])
        loc = parent_of[loc]
    return " > ".join(reversed(names))


# --- Optional: Excel-Kataloge vorher in CSV umwandeln ----------------------
def convert_excel_catalogues():
    """Ruft Tools/excel_to_csv.py fuer beide Kataloge auf und setzt danach
    CONVERT_EXCEL in dieser Datei wieder auf False (damit die neuen CSVs beim
    naechsten Lauf nicht erneut ueberschrieben werden)."""
    import sys
    sys.path.insert(0, str(BASE / "Tools"))
    import excel_to_csv                            # pandas wird nur hier gebraucht

    # Beide Excel-Dateien muessen da sein, sonst wird gar nichts umgewandelt
    missing = [p for p in (excel_to_csv.KPI_EXCEL, excel_to_csv.MEASURE_EXCEL) if not p.exists()]
    if missing:
        raise FileNotFoundError("CONVERT_EXCEL = True, aber nicht gefunden: "
                                + ", ".join(str(p) for p in missing))
    excel_to_csv.convert_all()

    # Schalter in dieser Datei zuruecksetzen
    script = Path(__file__).resolve()
    text = script.read_text(encoding="utf-8")
    text = re.sub(r"^CONVERT_EXCEL = True", "CONVERT_EXCEL = False", text, count=1, flags=re.M)
    script.write_text(text, encoding="utf-8")
    print("CONVERT_EXCEL wurde wieder auf False gesetzt.")


if CONVERT_EXCEL:
    convert_excel_catalogues()


# --- Eingaben: Kataloge ----------------------------------------------------
# Jeder Katalog-Eintrag (KPI oder Messgroesse) hat nach dem Einlesen diese Spalten.
COLUMNS = ["label", "node_type", "dimension", "subdimension", "unit",
           "formula", "target", "target_direction", "levels"]


def entry(row):
    """Katalog-Zeile vereinheitlichen: fehlende Spalten werden zu leerem Text."""
    return {col: (row.get(col) or "").strip() for col in COLUMNS}


catalogue = {}                                   # kpi_id / measure_id -> Eintrag

# 1) Messgroessen-Katalog (darf fehlen, solange die Messgroessen noch im KPI-Katalog stehen)
measure_file = RES / "measure_catalogue.csv"
for row in (read(measure_file) if measure_file.exists() else []):
    catalogue[row["measure_id"]] = {**entry(row), "node_type": "Measure"}

# 2) KPI-Katalog dazu (vorerst duerfen dort auch noch Zeilen mit node_type Measure stehen)
for row in read(RES / "kpi_catalogue.csv"):
    if row["kpi_id"] in catalogue:
        raise ValueError(f"ID {row['kpi_id']} steht in beiden Katalogen.")
    catalogue[row["kpi_id"]] = entry(row)

# 3) Ebenen der KPIs als Liste: "Work Cell,Line" -> ["Work Cell", "Line"]
for kid, c in catalogue.items():
    c["levels"] = [lv.strip() for lv in c["levels"].split(",") if lv.strip()]
    if c["formula"] and not c["levels"]:
        raise ValueError(f"KPI {kid}: Spalte 'levels' fehlt oder ist leer.")
    for lv in c["levels"]:
        if lv not in LEVELS:
            raise ValueError(f"KPI {kid}: unbekannte Ebene '{lv}' (erlaubt: {', '.join(LEVELS)}).")

for name, lv in (("MEASURE_MIN_LEVEL", MEASURE_MIN_LEVEL), ("KPI_MIN_LEVEL", KPI_MIN_LEVEL)):
    if lv not in LEVELS:
        raise ValueError(f"{name} '{lv}' unbekannt (erlaubt: {', '.join(LEVELS)}).")

# --- Eingaben: Struktur und Messwerte -------------------------------------
structure = {s["node_id"].strip(): s for s in read(RES / "structure.csv")}
level_of = {nid: s["level"].strip() for nid, s in structure.items()}   # Knoten -> Ebene
# Die node_id ist der ganze Pfad (z.B. C1-F1-L1-W1-P1). Elternknoten = ID ohne letzten Teil.
parent_of = {nid: nid.rsplit("-", 1)[0] if "-" in nid else "" for nid in structure}
children_of = defaultdict(list)                                       # Knoten -> Kind-Knoten
for nid in structure:
    if level_of[nid] not in LEVELS:
        raise ValueError(f"structure.csv: {nid} hat unbekannte Ebene '{level_of[nid]}'.")
    if parent_of[nid]:
        if parent_of[nid] not in structure:
            raise ValueError(f"structure.csv: Elternknoten '{parent_of[nid]}' von {nid} fehlt.")
        children_of[parent_of[nid]].append(nid)

values = defaultdict(dict)                       # values[knoten][messgroesse] = Zahl
for row in read(RES / "measure_data.csv"):
    mid, loc = row["measure_id"], row["location_id"]
    if mid not in catalogue or loc not in structure:
        raise ValueError(f"measure_data.csv: unbekannte Messgroesse '{mid}' oder unbekannter Ort '{loc}'.")
    values[loc][mid] = float(row["value"])

REF = re.compile(r"\{([^}]+)\}")


# --- Berechenbarkeit & Wert (je Knoten) ------------------------------------
# Eine Instanz ist ein Paar (kid, loc), z.B. ("ENV-01", "F1-L1") = Total energy
# consumption der Linie F1-L1. memo/cache merken sich die Ergebnisse je Instanz.
memo, cache = {}, {}


def inputs(kid, loc):
    """Woraus wird kid am Knoten loc berechnet?  Rueckgabe: (art, [(id, knoten), ...])
      "leaf"    : eingereichter Messwert, keine Eingaenge
      "sum"     : Summe derselben ID auf den Kind-Knoten der Struktur
      "formula" : Formel des KPI, alle IDs am selben Knoten
    """
    c = catalogue[kid]
    if not c["formula"]:                                     # Messgroesse
        if kid in values[loc]:
            return "leaf", []
        return "sum", [(kid, ch) for ch in children_of[loc]]
    lower = [ch for ch in children_of[loc] if level_of[ch] in c["levels"]]
    if lower:                                                # KPI gibt es auch eine Ebene tiefer
        return "sum", [(kid, ch) for ch in lower]
    return "formula", [(ref, loc) for ref in REF.findall(c["formula"])]


# kid = kpi-id, loc = Strukturknoten (z.B. F1-L1-W1), memo zeigt, ob die Instanz berechenbar ist
def computable(kid, loc):
    key = (kid, loc)
    if key in memo:
        return memo[key]
    memo[key] = False                                        # Schutz vor Zirkelbezuegen
    c = catalogue.get(kid)
    if c is None:                                            # ID unbekannt
        ok = False
    elif not c["formula"]:                                   # Messgroesse: eingereicht, oder
        kind, refs = inputs(kid, loc)                        # mind. ein Kind-Knoten hat sie
        ok = kind == "leaf" or any(computable(r, l) for r, l in refs)
    elif level_of[loc] not in c["levels"]:                   # KPI auf dieser Ebene nicht vorgesehen
        ok = False
    else:                                                    # KPI: ALLE Eingaenge noetig
        kind, refs = inputs(kid, loc)
        ok = all(computable(r, l) for r, l in refs)
    memo[key] = ok
    return ok


# cache zeigt den Zahlenwert als Zwischenspeicher fuer die jeweilige Instanz
def value(kid, loc):
    key = (kid, loc)
    if key in cache:
        return cache[key]
    kind, refs = inputs(kid, loc)
    if kind == "leaf":
        result = values[loc][kid]
    elif kind == "sum":                                      # nur berechenbare Kinder addieren
        result = sum(value(r, l) for r, l in refs if computable(r, l))
    else:
        expr = REF.sub(lambda m: repr(value(m.group(1), loc)), catalogue[kid]["formula"])
        result = float(eval(expr, {"__builtins__": {}}, {}))
    cache[key] = result
    return result


# Einfluss Kind-Instanz -> Eltern-Instanz
def elasticity(parent, child, kind):
    """Summe : Anteil des Kindes an der Summe.
    Formel: relative Aenderung des Eltern-KPI bei kleiner Aenderung des Kindes."""
    (pk, loc), (ck, cloc) = parent, child
    base, cv = value(pk, loc), value(ck, cloc)
    if cv == 0 or base == 0:
        return 0.0
    if kind == "sum":
        return abs(cv / base)
    bumped = cv * (1 + EPS)
    expr = REF.sub(lambda m: repr(bumped if m.group(1) == ck else value(m.group(1), loc)),
                   catalogue[pk]["formula"])
    newp = float(eval(expr, {"__builtins__": {}}, {}))
    return abs((newp - base) / base / EPS)


# --- Auswahl: relevante, berechenbare Instanzen + starke Kanten ------------
def select():
    # Kandidaten: jeder berechenbare KPI auf jedem Knoten seiner Ebenen (von oben nach unten)
    candidates = [(kid, loc) for loc in structure for kid, c in catalogue.items()
                  if c["formula"] and computable(kid, loc)]
    # Startpunkte: Kandidaten, die kein anderer Kandidat als Eingang braucht
    # (inputs(...)[1] = Liste der Eingaenge)
    used = {ref for kid, loc in candidates for ref in inputs(kid, loc)[1]}
    tops = [cand for cand in candidates if cand not in used]

    kept, edges, pruned = set(), [], []        # edges/pruned: (kind_inst, eltern_inst, einfluss, ...)

    def keep(kid, loc):
        kept.add((kid, loc))
        kind, refs = inputs(kid, loc)
        for ref, rloc in refs:
            if not computable(ref, rloc):
                continue
            e = elasticity((kid, loc), (ref, rloc), kind)
            if e >= MIN_IMPACT or (kind == "sum" and not PRUNE_SUM_EDGES):
                edges.append(((ref, rloc), (kid, loc), e, kind))
                if (ref, rloc) not in kept:
                    keep(ref, rloc)
            else:
                pruned.append(((ref, rloc), (kid, loc), e))   # < 10% -> weglassen

    for kid, loc in tops:
        keep(kid, loc)
    return tops, kept, edges, pruned


# --- Alles zusammenbauen ---------------------------------------------------
tops, kept, edges, pruned = select()


# --- Darstellung: Knoten unterhalb von KPI_MIN_LEVEL / MEASURE_MIN_LEVEL ausblenden ---
def visible(i):
    """KPIs ab KPI_MIN_LEVEL, Messgroessen ab MEASURE_MIN_LEVEL aufwaerts."""
    kid, loc = i
    min_level = KPI_MIN_LEVEL if catalogue[kid]["formula"] else MEASURE_MIN_LEVEL
    return LEVELS.index(level_of[loc]) <= LEVELS.index(min_level)


all_edges = edges                                  # vollstaendig, fuer die Knotengroesse
edges = [e for e in edges if visible(e[0]) and visible(e[1])]

# Kinder je Instanz: sichtbare Kanten fuers Layout, alle Kanten fuer measures_behind
children, children_all = defaultdict(list), defaultdict(list)
for src, tgt, e, kind in edges:
    children[tgt].append(src)
for src, tgt, e, kind in all_edges:
    children_all[tgt].append(src)

# Angezeigt wird alles, was von einem sichtbaren KPI aus ueber sichtbare Kanten erreichbar
# ist. Messgroessen, die nur in ausgeblendete KPIs einfliessen, fallen so mit weg.
shown = set()
stack = [i for i in kept if catalogue[i[0]]["formula"] and visible(i)]
while stack:
    i = stack.pop()
    if i not in shown:
        shown.add(i)
        stack.extend(children[i])
kept = shown
edges = [e for e in edges if e[1] in kept]         # nur Kanten zwischen angezeigten Knoten

rank_memo = {}


def rank(i):
    """Spalte im Layout: 0 = eingereichte Messwerte (links), je Rechenschritt eine Spalte weiter."""
    if i not in rank_memo:
        rank_memo[i] = 0 if not children[i] else 1 + max(rank(ch) for ch in children[i])
    return rank_memo[i]


def leaves(i):
    """Alle eingereichten Messwerte (Blaetter), die ueber behaltene Kanten in i einfliessen -
    auch die durch MEASURE_MIN_LEVEL ausgeblendeten (Knotengroesse bleibt gleich)."""
    if not children_all[i]:
        return {i}
    return set().union(*(leaves(ch) for ch in children_all[i]))


# Layout: x = Rechenschritt, y = Reihenfolge der Blaetter. Jede Instanz wird nur einmal
# platziert - eine Instanz mit mehreren Eltern (z.B. Work-Cell-KPI fuer Line UND Quotient)
# bekommt nur Kanten zu den weiteren Eltern.
pos = {}
y_cursor = [0.0]


def place(i):
    if i in pos:                                   # schon platziert
        return pos[i][1]
    new = [ch for ch in children[i] if ch not in pos]
    if new:                                        # Mitte der neu platzierten Kinder
        y = sum(place(ch) for ch in new) / len(new)
    else:                                          # Blatt (oder alle Kinder schon platziert)
        y = y_cursor[0]
        y_cursor[0] += 90.0
    pos[i] = (rank(i) * 240.0, y)
    return y


for t in tops:
    if t in kept:                                  # ausgeblendete Startpunkte ueberspringen
        place(t)
        y_cursor[0] += 60.0                        # Abstand zwischen den Baeumen
for loc in structure:                              # Absicherung: noch nicht platzierte Knoten
    for kid in catalogue:
        if (kid, loc) in kept and (kid, loc) not in pos:
            place((kid, loc))
            y_cursor[0] += 60.0

# ausgeblendeter Anteil je Eltern-Instanz (additiv, zur Transparenz)
pruned_share = defaultdict(float)
for (rk, rl), (pk, pl), e in pruned:
    p = value(pk, pl)
    pruned_share[(pk, pl)] += abs(value(rk, rl) / p) if p else 0.0

inst = {}                                          # (kid, loc) -> Attribute, oben -> unten sortiert
for loc in structure:
    for kid, c in catalogue.items():
        if (kid, loc) not in kept:
            continue
        val = value(kid, loc)
        tgt = c["target"]
        if not tgt:
            st = "no target"
        else:
            ok = val <= float(tgt) if c["target_direction"] == "min" else val >= float(tgt)
            st = "reached" if ok else "missed"
        base = hex_to_rgb(DIMENSIONS.get(c["dimension"], FALLBACK_COLOR))
        depth = LEVELS.index(level_of[loc])        # Company = 0 ... Process = 4
        inst[(kid, loc)] = {
            "value": val, "status": st, "level": level_of[loc],
            "color": rgb_to_hex(lighten(base, depth * LEVEL_LIGHTEN)),
            "mbehind": len(leaves((kid, loc))),
            "pruned_share": round(pruned_share.get((kid, loc), 0.0), 4),
        }
kept_edges_all = [(src, tgt, round(min(e, 1.0), 4), kind) for src, tgt, e, kind in edges]

# --- Groessen ueber alle behaltenen Knoten normieren -----------------------
if inst:
    counts = [d["mbehind"] for d in inst.values()]
    lo, hi = min(counts), max(counts)
    span = (hi - lo) or 1
    min_size = MAX_SIZE * MIN_RATIO
    for d in inst.values():
        d["size"] = min_size + (d["mbehind"] - lo) / span * (MAX_SIZE - min_size)

# ---------------------------------------------------------------------------
# PyVis-Ausgabe
# ---------------------------------------------------------------------------
net = Network(height="800px", width="100%", directed=True,
              bgcolor="#ffffff", font_color="#222222")
# feste Positionen aus unserem Layout; Knoten/Kanten bewegen sich nicht
net.toggle_physics(False)


def tooltip(kid, loc, d):
    c = catalogue[kid]
    lines = [f"{c['label']} ({kid})",
             f"Typ: {c['node_type']}",
             f"Dimension: {c['dimension']} / {c['subdimension']}",
             f"Wert: {d['value']:,.2f} {c['unit']}",
             f"Ebene: {d['level']}  ({path(loc)})"]
    kind, refs = inputs(kid, loc)
    if kind == "sum":
        n = sum(computable(r, l) for r, l in refs)
        lines.append(f"Berechnung: Summe über {n} × {level_of[refs[0][1]]}")
    elif kind == "formula":
        lines.append(f"Formel: {c['formula']}")
    else:
        lines.append("eingereichter Messwert")
    if c["target"]:
        lines.append(f"Ziel: {c['target']} ({c['target_direction']}) -> {d['status']}")
    if d["pruned_share"]:
        lines.append(f"ausgeblendeter Einfluss: {d['pruned_share']:.0%}")
    return "\n".join(lines)


for (kid, loc), d in inst.items():
    c = catalogue[kid]
    x, y = pos[(kid, loc)]
    net.add_node(
        f"{kid}@{loc}",
        label=f"{c['label']}\n{loc}",
        title=tooltip(kid, loc, d),
        color={"background": d["color"],
               "border": STATUS_BORDER.get(d["status"], "#9E9E9E")},
        borderWidth=3,
        shape="dot",
        size=d["size"] / 2.0,                 # PyVis-Groesse etwas kleiner skaliert
        x=x, y=y, physics=False,
    )

for (sk, sl), (tk, tl), strength, kind in kept_edges_all:
    net.add_edge(
        f"{sk}@{sl}", f"{tk}@{tl}",
        value=strength,                        # Kantendicke ~ Einfluss
        title=f"Anteil an der Summe: {strength:.0%}" if kind == "sum" else f"Einfluss: {strength:.0%}",
        color=inst[(sk, sl)]["color"],
        arrows="to",
    )

# kleine Legende als eigenstaendige Knoten (rechts oben, ohne Kanten)
if inst:
    lx = max(x for x, _ in pos.values()) + 260
    ly = min(y for _, y in pos.values())
    for i, (dim, col) in enumerate(DIMENSIONS.items()):
        net.add_node(f"_legend_dim_{i}", label=dim, shape="dot", size=12,
                     color={"background": col, "border": col},
                     x=lx, y=ly + i * 55, physics=False, font={"size": 14})
    for j, (stat, col) in enumerate(STATUS_BORDER.items()):
        net.add_node(f"_legend_stat_{j}", label=f"Ziel: {stat}", shape="dot", size=12,
                     color={"background": "#ffffff", "border": col},
                     borderWidth=3, x=lx, y=ly + (len(DIMENSIONS) + j) * 55 + 30,
                     physics=False, font={"size": 14})

out_html = OUT / "kpi_model.html"
net.write_html(str(out_html), open_browser=False, notebook=False)
html = out_html.read_text(encoding="utf-8")
html = html.replace("</head>", "<style>.vis-tooltip { white-space: pre-line; }</style></head>", 1)
out_html.write_text(html, encoding="utf-8")

if OPEN_IN_BROWSER:
    import webbrowser
    webbrowser.open(out_html.as_uri())

# --- Log: je Strukturknoten alle dort vorgesehenen KPIs ---------------------
from datetime import datetime
log = [f"Lauf: {datetime.now():%Y-%m-%d %H:%M:%S}",
       f"Relevanz-Faktor {RELEVANCE_FACTOR} (Einfluss-Schwelle {MIN_IMPACT:.0%})",
       f"Angezeigt ab Ebene: Messgroessen {MEASURE_MIN_LEVEL}, KPIs {KPI_MIN_LEVEL}",
       f"{len(inst)} Knoten, {len(kept_edges_all)} Kanten  ->  {out_html}",
       f"eingereichte Messwerte: {sum(len(v) for v in values.values())}",
       ""]
for loc, s in structure.items():
    kpis_here = [kid for kid, c in catalogue.items() if c["formula"] and level_of[loc] in c["levels"]]
    if not kpis_here:
        continue
    log.append(f"{loc}  {s['label']} ({level_of[loc]})")
    for kid in kpis_here:
        c = catalogue[kid]
        if (kid, loc) in inst:
            d = inst[(kid, loc)]
            extra = f"  (ausgeblendet: {d['pruned_share']:.0%})" if d["pruned_share"] else ""
            log.append(f"  {c['label']:34} = {d['value']:>14,.2f} {c['unit']:<8} "
                       f"[{d['status']}]{extra}")
        elif computable(kid, loc):
            log.append(f"  {c['label']:34} = {value(kid, loc):>14,.2f} {c['unit']:<8} "
                       f"[im Graph ausgeblendet]")
        else:
            log.append(f"  {c['label']:34}   nicht berechenbar (Eingaenge fehlen)")
    hidden = [(r, p, e) for r, p, e in pruned if p[1] == loc]
    if hidden:
        log.append("  ausgeblendete Einfluesse (< Schwelle):")
        for (rk, rl), (pk, pl), e in hidden:
            log.append(f"    {catalogue[rk]['label']} ({rl}) -> {catalogue[pk]['label']}: {e:.1%}")
    log.append("")
(OUT / "log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
print(f"Fertig. Graph: {out_html}  -  Details siehe {OUT / 'log.txt'}")