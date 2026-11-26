"""
kpi_catalogue_gui.py
--------------------
GUI zum Ansehen, Hinzufuegen und Bearbeiten des KPI-Katalogs UND des
Measure-Katalogs. Beide Kataloge liegen in eigenen Tabs ("KPIs" / "Measures").

Spalte "Use": Klick auf das Kaestchen schaltet eine Zeile an/aus. Nicht benutzte
Zeilen werden in der CSV mit '#' auskommentiert (in beiden Katalogen).

Querbezuege zwischen den Katalogen:
  - KPI-Formeln duerfen IDs aus BEIDEN Katalogen referenzieren ({13-113} usw.).
  - Eine ID darf nur einmal vorkommen - ueber beide Kataloge hinweg.
  - Eine ID, die noch in einer KPI-Formel steht, kann nicht geloescht oder
    umbenannt werden (sonst waere die Formel kaputt).
  - Wird eine ID deaktiviert, die noch von aktiven KPIs benutzt wird, kommt
    eine Rueckfrage.

(Tkinter gehoert zur Standardbibliothek. Falls 'import tkinter' auf macOS mit
 Homebrew-Python fehlschlaegt:  brew install python-tk )
"""

import csv
import re
import sys
import subprocess
from datetime import datetime
from pathlib import Path

# ===========================================================================
# BENUTZER  (vorerst einfach hier als String setzen)
# ===========================================================================
AUTHOR = "Admin"        # "Admin" | "User" | irgendein Name, z.B. "Alina"

BASE = Path(__file__).resolve().parent.parent
CATALOGUE = BASE / "Resources" / "kpi_catalogue.csv"
MEASURE_CATALOGUE = BASE / "Resources" / "measure_catalogue.csv"
BUILD_SCRIPT = BASE / "build_kpi_graph.py"

# Spalten in fester Reihenfolge (author + comment werden vom Hauptprogramm ignoriert)
COLUMNS = ["kpi_id", "label", "node_type", "dimension", "subdimension",
           "unit", "formula", "target", "target_direction", "levels", "author", "comment"]
MEASURE_COLUMNS = ["measure_id", "label", "dimension", "subdimension", "unit",
                   "author", "comment"]
# In der GUI steht zusaetzlich vorne die Spalte "use" (steht NICHT als Spalte in der CSV,
# sondern als '#' am Zeilenanfang)
CHECKED, UNCHECKED = "☑", "☐"

NODE_TYPES = ["KPI", "Sub-KPI", "Measure"]
DIMENSIONS = ["Environmental", "Economic", "Social"]
DIRECTIONS = ["", "min", "max"]
LEVELS = ["Company", "Factory", "Line", "Work Cell", "Process"]   # wie in build_kpi_graph.py

DEFAULT_AUTHOR = "Standard"          # Autor fuer bereits vorhandene Eintraege

# In Formeln erlaubte Zeichen NACH Entfernen der {ID}-Tokens
ALLOWED_FORMULA_CHARS = set("+-*/() \t0123456789.")   # inkl. Zahlen/Konstanten (z.B. 2*{COST-01})
_ID_TOKEN = re.compile(r"\{([^{}]*)\}")


# ===========================================================================
# DATENSCHICHT  (ohne GUI -> unabhaengig testbar)
# ===========================================================================
def load_csv(path, columns):
    """CSV lesen -> Liste von dicts. Fehlender author -> 'Standard'.
    Zeilen mit '#' am Anfang werden ebenfalls geladen, aber mit use = False."""
    if not Path(path).exists():
        return []
    with open(path, encoding="utf-8") as f:
        lines = [line for line in f.read().splitlines() if line.strip()]
    if not lines:
        return []
    header = next(csv.reader([lines[0]], delimiter=";"))
    rows = []
    for line in lines[1:]:
        line = line.lstrip()
        used = not line.startswith("#")
        if not used:
            line = line[1:]                             # '#' entfernen
        row = dict(zip(header, next(csv.reader([line], delimiter=";"))))
        d = {c: (row.get(c) or "").strip() for c in columns}
        if "author" in d and not d["author"]:
            d["author"] = DEFAULT_AUTHOR
        d["use"] = used
        rows.append(d)
    return rows


def save_csv(rows, path, columns):
    """Liste von dicts -> CSV (Semikolon). csv quotet Felder mit ';' automatisch.
    Nicht benutzte Zeilen (use = False) bekommen ein '#' davor."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(columns)
        for r in rows:
            if not r.get("use", True):
                f.write("#")                            # Zeile auskommentieren
            w.writerow([r.get(c, "") for c in columns])


def load_catalogue(path=CATALOGUE):
    return load_csv(path, COLUMNS)


def save_catalogue(rows, path=CATALOGUE):
    save_csv(rows, path, COLUMNS)


def load_measures(path=MEASURE_CATALOGUE):
    return load_csv(path, MEASURE_COLUMNS)


def save_measures(rows, path=MEASURE_CATALOGUE):
    save_csv(rows, path, MEASURE_COLUMNS)


def ids_of(rows):
    """Alle IDs einer Zeilenliste (kpi_id bzw. measure_id)."""
    return {r.get("kpi_id") or r.get("measure_id") for r in rows} - {None, ""}


def formula_refs(formula):
    """Alle in einer Formel referenzierten IDs."""
    return set(_ID_TOKEN.findall(formula or ""))


def referencing_kpis(ref_id, kpi_rows, only_used=False):
    """kpi_ids aller KPIs, deren Formel {ref_id} enthaelt."""
    return sorted(r["kpi_id"] for r in kpi_rows
                  if ref_id in formula_refs(r.get("formula"))
                  and (r.get("use", True) or not only_used))


def validate_formula(formula, known_ids):
    """Formel pruefen. Reihenfolge: erst IDs (muessen existieren), dann Syntax.
    known_ids = Menge bereits vorhandener IDs (KPIs + Measures, ohne die Zeile selbst).
    Rueckgabe: Liste von Fehlermeldungen (leer = ok)."""
    f = (formula or "").strip()
    if not f:
        return []
    refs = _ID_TOKEN.findall(f)
    if any(r.strip() == "" for r in refs):
        return ["Leere Referenz {} in der Formel."]
    # 1) jede referenzierte ID muss bereits existieren
    unknown = sorted({r for r in refs if r not in known_ids})
    if unknown:
        return ["Unbekannte ID(s) in der Formel: " + ", ".join(unknown)
                + "  (nur bereits vorhandene KPI- oder Measure-IDs erlaubt)"]
    # 2) Syntax: nach Entfernen der {IDs} nur erlaubte Zeichen
    rest = _ID_TOKEN.sub(" ", f)
    bad = sorted({ch for ch in rest if ch not in ALLOWED_FORMULA_CHARS})
    if bad:
        return ["Nicht erlaubte Zeichen in der Formel: " + " ".join(repr(c) for c in bad)
                + "  (erlaubt: {IDs}, Zahlen, + - * / und Klammern)"]
    if "**" in rest or "//" in rest:
        return ["Nur einfache Operatoren erlaubt (kein ** oder //)."]
    # 3) Ausfuehrbarkeit: jede ID durch (1.0) ersetzen und sicher auswerten
    test = _ID_TOKEN.sub("(1.0)", f)
    try:
        eval(test, {"__builtins__": {}}, {})
    except Exception:
        return ["Formel ist nicht ausfuehrbar - bitte Klammern/Operatoren pruefen."]
    return []


def _validate_id(kid, id_col, others, foreign_ids):
    """Gemeinsame ID-Regeln fuer beide Kataloge."""
    errors = []
    if not kid:
        errors.append(f"{id_col} darf nicht leer sein.")
    if ";" in kid or " " in kid or "{" in kid or "}" in kid:
        errors.append(f"{id_col} darf kein Semikolon, Leerzeichen oder {{ }} enthalten.")
    if kid and kid in ids_of(others):
        errors.append(f"{id_col} '{kid}' existiert bereits.")
    elif kid and kid in foreign_ids:
        errors.append(f"ID '{kid}' existiert bereits im anderen Katalog.")
    return errors


def validate_common(row, others, measure_ids=()):
    """Basisregeln KPI (ohne Formel-Inhaltspruefung). 'others' = alle anderen KPI-Zeilen,
    measure_ids = IDs aus dem Measure-Katalog (fuer die Eindeutigkeit)."""
    errors = _validate_id(row["kpi_id"].strip(), "kpi_id", others, set(measure_ids))
    if not row["label"].strip():
        errors.append("label darf nicht leer sein.")
    if row["node_type"] not in NODE_TYPES:
        errors.append(f"node_type muss eines von {NODE_TYPES} sein.")

    formula = row["formula"].strip()
    if row["node_type"] == "Measure" and formula:
        errors.append("Eine Messgroesse (Measure) darf keine Formel haben.")
    if row["node_type"] in ("KPI", "Sub-KPI") and not formula:
        errors.append("Ein KPI / Sub-KPI braucht eine Formel (z.B. {A}+{B}).")

    if row["dimension"] and row["dimension"] not in DIMENSIONS:
        errors.append(f"dimension muss eines von {DIMENSIONS} sein.")

    levels = [lv.strip() for lv in row["levels"].split(",") if lv.strip()]
    if row["node_type"] in ("KPI", "Sub-KPI") and not levels:
        errors.append("Ein KPI braucht mindestens eine Ebene in 'levels' (z.B. Work Cell,Line).")
    unknown = [lv for lv in levels if lv not in LEVELS]
    if unknown:
        errors.append(f"Unbekannte Ebene(n) in 'levels': {', '.join(unknown)} "
                      f"(erlaubt: {', '.join(LEVELS)}).")

    tgt = row["target"].strip()
    if tgt:
        try:
            float(tgt)
        except ValueError:
            errors.append("target muss eine Zahl sein (oder leer).")
        if row["target_direction"] not in ("min", "max"):
            errors.append("target_direction muss 'min' oder 'max' sein, wenn ein Ziel gesetzt ist.")
    return errors


def validate_new(row, rows, measure_ids=()):
    """Beim HINZUFUEGEN eines KPI: Basisregeln + Formelpruefung (Formel wird immer geprueft)."""
    errs = validate_common(row, rows, measure_ids)
    if row["node_type"] in ("KPI", "Sub-KPI") and row["formula"].strip():
        errs += validate_formula(row["formula"], ids_of(rows) | set(measure_ids))
    return errs


def validate_edit(row, others, changed_col, measure_ids=()):
    """Beim BEARBEITEN einer KPI-Zelle: Basisregeln immer; Formelpruefung nur, wenn
    die Formel selbst (oder node_type) geaendert wurde -> so blockiert z.B. eine
    Kommentar-Aenderung keine (evtl. alte) Formel."""
    errs = validate_common(row, others, measure_ids)
    if changed_col in ("formula", "node_type") and \
            row["node_type"] in ("KPI", "Sub-KPI") and row["formula"].strip():
        errs += validate_formula(row["formula"], ids_of(others) | set(measure_ids))
    return errs


def validate_measure(row, others, kpi_ids=()):
    """Regeln fuer eine Measure-Zeile (neu oder bearbeitet).
    'others' = alle anderen Measure-Zeilen, kpi_ids = IDs aus dem KPI-Katalog."""
    errors = _validate_id(row["measure_id"].strip(), "measure_id", others, set(kpi_ids))
    if not row["label"].strip():
        errors.append("label darf nicht leer sein.")
    if row["dimension"] and row["dimension"] not in DIMENSIONS:
        errors.append(f"dimension muss eines von {DIMENSIONS} sein.")
    return errors


# ===========================================================================
# ROLLEN / BERECHTIGUNGEN  (pure Funktionen -> testbar)
# ===========================================================================
def role_of(author):
    if author == "Admin":
        return "admin"
    if author == "User":
        return "user"
    return "named"


def can_add(role):
    return role in ("admin", "named")


def can_use_undo(role):
    return role in ("admin", "named")


def can_delete_row(role, me, row_author):
    if role == "admin":
        return True
    if role == "named":
        return row_author == me
    return False                       # user: kein Loeschen


def can_edit_cell(role, me, row_author, col):
    if col == "comment":
        return True                    # Kommentare darf jeder
    if col == "author":
        return False                   # Autor wird automatisch verwaltet
    if role == "admin":
        return True
    if role == "named":
        return row_author == me
    return False                       # user: nur comment


# ===========================================================================
# GUI-SCHICHT  (Tkinter)
# ===========================================================================
def launch_gui():
    import tkinter as tk
    from tkinter import ttk, messagebox

    ROLE = role_of(AUTHOR)
    kpi_rows = load_catalogue()
    measure_rows = load_measures()
    undo_stack = []                    # Snapshots: {"kpi": [...], "measure": [...]}
    pending = {"commit": None}         # gerade offene Zellen-Bearbeitung (fuer Save)

    # Beschreibung der beiden Tabs - alles Katalog-Spezifische steht hier
    tabs = {
        "kpi": {
            "title": "KPIs",
            "path": CATALOGUE,
            "columns": COLUMNS,
            "id_col": "kpi_id",
            "rows": kpi_rows,
            "save": save_catalogue,
            "combos": {"node_type": NODE_TYPES, "dimension": DIMENSIONS,
                       "target_direction": DIRECTIONS},
            "widths": {"kpi_id": 85, "label": 190, "node_type": 75, "dimension": 105,
                       "subdimension": 100, "unit": 80, "formula": 190, "target": 60,
                       "target_direction": 105, "levels": 200, "author": 85, "comment": 220},
            "add_title": "Add KPI",
        },
        "measure": {
            "title": "Measures",
            "path": MEASURE_CATALOGUE,
            "columns": MEASURE_COLUMNS,
            "id_col": "measure_id",
            "rows": measure_rows,
            "save": save_measures,
            "combos": {"dimension": DIMENSIONS},
            "widths": {"measure_id": 85, "label": 380, "dimension": 105,
                       "subdimension": 200, "unit": 70, "author": 85, "comment": 320},
            "add_title": "Add Measure",
        },
    }

    def save_tab(key):
        tabs[key]["save"](tabs[key]["rows"])

    def validate_row(key, candidate, idx=None, changed_col=None):
        """Validierung je Katalog. idx = Index der bearbeiteten Zeile (None = neu)."""
        t = tabs[key]
        others = [r for n, r in enumerate(t["rows"]) if n != idx]
        if key == "kpi":
            mids = ids_of(measure_rows)
            if idx is None:
                return validate_new(candidate, others, mids)
            return validate_edit(candidate, others, changed_col, mids)
        return validate_measure(candidate, others, ids_of(kpi_rows))

    root = tk.Tk()
    root.title("KPI-Katalog")
    root.geometry("1450x580")

    # --- Werkzeugleiste (gilt fuer den gerade aktiven Tab) ------------------
    bar = ttk.Frame(root, padding=(8, 6))
    bar.pack(fill="x")
    ttk.Label(bar, text=f"Angemeldet als: {AUTHOR}  [{ROLE}]",
              font=("", 10, "bold")).pack(side="left", padx=(0, 12))
    path_label = ttk.Label(bar, text="", foreground="#666")
    path_label.pack(side="right")

    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True, padx=8, pady=(0, 8))
    frame_to_key = {}

    def active_key():
        return frame_to_key[str(notebook.select())]

    # --- Tabellen ----------------------------------------------------------
    def make_table(key):
        t = tabs[key]
        tree_cols = ["use"] + t["columns"]
        t["tree_cols"] = tree_cols
        wrap = ttk.Frame(notebook)
        tree = ttk.Treeview(wrap, columns=tree_cols, show="headings", height=18)
        for c in tree_cols:
            tree.heading(c, text=c.capitalize() if c == "use" else c)
            tree.column(c, width=45 if c == "use" else t["widths"].get(c, 100),
                        stretch=False, anchor="center" if c == "use" else "w")
        tree.tag_configure("unused", foreground="#999999")     # nicht benutzte Zeilen grau
        ysb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        xsb = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)
        tree.grid(row=0, column=0, sticky="nsew")
        ysb.grid(row=0, column=1, sticky="ns")
        xsb.grid(row=1, column=0, sticky="ew")
        wrap.rowconfigure(0, weight=1)
        wrap.columnconfigure(0, weight=1)
        notebook.add(wrap, text=t["title"])
        frame_to_key[str(wrap)] = key
        t["tree"] = tree
        tree.bind("<Double-1>", lambda e: on_double_click(e, key))
        tree.bind("<Button-1>", lambda e: on_click_use(e, key))

    def refresh(key=None):
        for k in ([key] if key else tabs):
            t = tabs[k]
            tree = t["tree"]
            tree.delete(*tree.get_children())
            for r in t["rows"]:
                used = r.get("use", True)
                tree.insert("", "end",
                            values=[CHECKED if used else UNCHECKED]
                                   + [r.get(c, "") for c in t["columns"]],
                            tags=() if used else ("unused",))
            n_used = sum(1 for r in t["rows"] if r.get("use", True))
            notebook.tab(notebook.tabs()[list(tabs).index(k)],
                         text=f"{t['title']} ({n_used}/{len(t['rows'])})")

    def row_index(key, rid):
        id_col = tabs[key]["id_col"]
        return next((n for n, r in enumerate(tabs[key]["rows"]) if r[id_col] == rid), None)

    def row_by_id(key, rid):
        idx = row_index(key, rid)
        return None if idx is None else tabs[key]["rows"][idx]

    # --- Undo (gemeinsam fuer beide Tabs) ----------------------------------
    undo_btn = None

    def update_undo_button():
        if undo_btn is not None:
            undo_btn.config(state="normal" if undo_stack else "disabled")

    def snapshot():
        undo_stack.append({k: [dict(r) for r in t["rows"]] for k, t in tabs.items()})
        if len(undo_stack) > 50:
            undo_stack.pop(0)
        update_undo_button()

    def do_undo():
        if not undo_stack:
            return
        snap = undo_stack.pop()
        for k, t in tabs.items():
            if t["rows"] != snap[k]:            # nur geaenderte Kataloge neu schreiben
                t["rows"][:] = snap[k]
                save_tab(k)
        refresh()
        update_undo_button()

    # --- Dialog: neuen Eintrag hinzufuegen ---------------------------------
    def _apply_field_rules(entries):
        """Nur KPI-Dialog: Measure -> formula/target/target_direction sperren;
        kein target -> target_direction sperren. Gesperrte Felder werden geleert."""
        is_measure = entries["node_type"].get() == "Measure"

        def set_state(widget, enabled):
            if isinstance(widget, ttk.Combobox):
                widget.configure(state="readonly" if enabled else "disabled")
            else:
                widget.configure(state="normal" if enabled else "disabled")

        if is_measure:
            entries["formula"].delete(0, "end")
        set_state(entries["formula"], not is_measure)

        if is_measure:
            entries["target"].delete(0, "end")
        set_state(entries["target"], not is_measure)

        has_target = bool(entries["target"].get().strip()) and not is_measure
        if not has_target:
            entries["target_direction"].set("")
        set_state(entries["target_direction"], has_target)

    def add_dialog():
        key = active_key()
        t = tabs[key]
        win = tk.Toplevel(root)
        win.title(t["add_title"])
        win.geometry("560x560" if key == "kpi" else "560x340")
        win.transient(root)
        win.grab_set()

        entries = {}
        frm = ttk.Frame(win, padding=12)
        frm.pack(fill="both", expand=True)
        defaults = {"node_type": "KPI", "dimension": "Economic", "target_direction": ""}

        for i, col in enumerate(t["columns"]):
            ttk.Label(frm, text=col).grid(row=i, column=0, sticky="w", pady=3)
            if col in t["combos"]:
                w = ttk.Combobox(frm, values=t["combos"][col], state="readonly")
                w.set(defaults.get(col, ""))
            elif col == "author":
                w = ttk.Entry(frm)
                w.insert(0, AUTHOR)
                w.configure(state="disabled")     # Autor automatisch = aktueller Benutzer
            else:
                w = ttk.Entry(frm)
            w.grid(row=i, column=1, sticky="ew", pady=3)
            entries[col] = w
        frm.columnconfigure(1, weight=1)

        if key == "kpi":
            entries["node_type"].bind("<<ComboboxSelected>>",
                                      lambda e: _apply_field_rules(entries))
            entries["target"].bind("<KeyRelease>", lambda e: _apply_field_rules(entries))
            _apply_field_rules(entries)
            hint_text = ("Formel: z.B. 2*({ECO-11}+{ECO-12})/{ECO-10}  "
                         "(KPI- und Measure-IDs erlaubt)\n"
                         "levels: z.B. Process,Work Cell,Line,Factory,Company")
        else:
            hint_text = "Measures sind Rohdaten - sie haben keine Formel.\n" \
                        "Die measure_id kann danach in KPI-Formeln als {ID} benutzt werden."
        ttk.Label(frm, text=hint_text, foreground="#666", justify="left") \
            .grid(row=len(t["columns"]), column=0, columnspan=2, sticky="w", pady=(8, 0))

        def on_save():
            new = {c: entries[c].get().strip() for c in t["columns"]}
            new["author"] = AUTHOR                 # Autor immer = aktueller Benutzer
            new["use"] = True                      # neue Zeilen sind zunaechst benutzt
            errs = validate_row(key, new)
            if errs:
                messagebox.showerror("Ungueltige Eingabe", "\n".join(errs), parent=win)
                return
            snapshot()
            t["rows"].append(new)
            save_tab(key)
            refresh(key)
            win.destroy()

        btns = ttk.Frame(win, padding=(12, 0, 12, 12))
        btns.pack(fill="x")
        ttk.Button(btns, text="Save", command=on_save).pack(side="right")
        ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right", padx=6)

    # --- Loeschen ----------------------------------------------------------
    def delete_selected():
        key = active_key()
        t = tabs[key]
        tree = t["tree"]
        sel = tree.selection()
        if not sel:
            return
        chosen = [tree.set(s, t["id_col"]) for s in sel]
        deletable, no_right, in_use = [], [], {}
        for rid in chosen:
            r = row_by_id(key, rid)
            if r is None:
                continue
            if not can_delete_row(ROLE, AUTHOR, r.get("author", DEFAULT_AUTHOR)):
                no_right.append(rid)
                continue
            # wird die ID noch in einer Formel benutzt (die nicht selbst mitgeloescht wird)?
            users = [k for k in referencing_kpis(rid, kpi_rows)
                     if not (key == "kpi" and k in chosen)]
            if users:
                in_use[rid] = users
            else:
                deletable.append(rid)
        notes = []
        if no_right:
            notes.append(f"Nicht loeschbar, da nicht von dir: {', '.join(no_right)}")
        for rid, users in in_use.items():
            notes.append(f"{rid} wird noch verwendet in: {', '.join(users)}")
        if not deletable:
            messagebox.showinfo("Nicht geloescht", "\n".join(notes) or "Nichts zu loeschen.")
            return
        msg = f"{len(deletable)} Eintrag/e loeschen?"
        if notes:
            msg += "\n\n" + "\n".join(notes)
        if not messagebox.askyesno("Loeschen", msg):
            return
        snapshot()
        gone = set(deletable)
        t["rows"][:] = [r for r in t["rows"] if r[t["id_col"]] not in gone]
        save_tab(key)
        refresh(key)

    def reload_file():
        kpi_rows[:] = load_catalogue()
        measure_rows[:] = load_measures()
        undo_stack.clear()
        update_undo_button()
        refresh()

    def build_graph():
        if pending["commit"] and pending["commit"]() is False:   # offene Bearbeitung zuerst
            return
        if not BUILD_SCRIPT.exists():
            messagebox.showinfo("Build graph", f"Nicht gefunden: {BUILD_SCRIPT}")
            return
        proc = subprocess.run([sys.executable, str(BUILD_SCRIPT)],
                              capture_output=True, text=True)
        if proc.returncode == 0:
            messagebox.showinfo("Build graph", proc.stdout.strip() or "Fertig.")
        else:
            messagebox.showerror("Build graph - Fehler", proc.stderr.strip()[-1500:])

    # --- Doppelklick: Zelle bearbeiten (mit Rechten) -----------------------
    def on_double_click(event, key):
        t = tabs[key]
        tree = t["tree"]
        if pending["commit"]:                  # noch offene Bearbeitung zuerst uebernehmen
            pending["commit"]()
        if tree.identify("region", event.x, event.y) != "cell":
            return
        row_id = tree.identify_row(event.y)
        col_id = tree.identify_column(event.x)
        if not row_id or not col_id:
            return
        col_name = t["tree_cols"][int(col_id[1:]) - 1]
        if col_name == "use":                  # Use wird per Einfachklick umgeschaltet
            return
        rid = tree.set(row_id, t["id_col"])
        r = row_by_id(key, rid)
        if r is None:
            return

        if not can_edit_cell(ROLE, AUTHOR, r.get("author", DEFAULT_AUTHOR), col_name):
            messagebox.showinfo(
                "Keine Berechtigung",
                f"Feld '{col_name}' darf von dir hier nicht geaendert werden.\n"
                "(User duerfen nur Kommentare; benannte Nutzer nur eigene Eintraege.)")
            return

        x, y, w, h = tree.bbox(row_id, col_id)
        cur = tree.set(row_id, col_name)
        if col_name in t["combos"]:
            editor = ttk.Combobox(tree, values=t["combos"][col_name], state="readonly")
            editor.set(cur)
        else:
            editor = ttk.Entry(tree)
            editor.insert(0, cur)
            editor.select_range(0, "end")
        editor.place(x=x, y=y, width=w, height=h)
        editor.focus_set()

        def commit(_=None):
            """Eingabe uebernehmen. Rueckgabe False, wenn die Aenderung ungueltig war."""
            if pending["commit"] is not commit:     # schon uebernommen oder abgebrochen
                return True
            pending["commit"] = None
            newval = editor.get().strip()
            editor.destroy()
            if newval == cur:
                return True
            idx = row_index(key, rid)
            if idx is None:
                return True
            candidate = dict(t["rows"][idx])
            candidate[col_name] = newval
            errs = validate_row(key, candidate, idx, col_name)
            if col_name == t["id_col"]:
                users = [k for k in referencing_kpis(rid, kpi_rows) if k != rid]
                if users:
                    errs.append(f"'{rid}' wird noch in Formeln verwendet "
                                f"({', '.join(users)}) und kann nicht umbenannt werden.")
            if errs:
                messagebox.showerror("Ungueltige Aenderung", "\n".join(errs))
                return False
            snapshot()
            t["rows"][idx] = candidate
            save_tab(key)
            refresh(key)
            return True

        def cancel(_=None):
            pending["commit"] = None
            editor.destroy()

        pending["commit"] = commit                  # offene Bearbeitung fuer den Save-Knopf merken
        editor.bind("<Return>", commit)
        editor.bind("<FocusOut>", commit)
        editor.bind("<Escape>", cancel)

    # --- Einfachklick auf "Use": Zeile benutzen / auskommentieren ----------
    def on_click_use(event, key):
        t = tabs[key]
        tree = t["tree"]
        if pending["commit"]:                  # noch offene Bearbeitung zuerst uebernehmen
            pending["commit"]()
        if tree.identify("region", event.x, event.y) != "cell":
            return
        row_id = tree.identify_row(event.y)
        col_id = tree.identify_column(event.x)
        if not row_id or not col_id or t["tree_cols"][int(col_id[1:]) - 1] != "use":
            return
        rid = tree.set(row_id, t["id_col"])
        r = row_by_id(key, rid)
        if r is None:
            return
        if not can_edit_cell(ROLE, AUTHOR, r.get("author", DEFAULT_AUTHOR), "use"):
            messagebox.showinfo("Keine Berechtigung",
                                "Du darfst diese Zeile nicht an-/ausschalten.\n"
                                "(User gar nicht; benannte Nutzer nur eigene Eintraege.)")
            return
        if r.get("use", True):                 # wird gerade DEAKTIVIERT
            users = [k for k in referencing_kpis(rid, kpi_rows, only_used=True) if k != rid]
            if users and not messagebox.askyesno(
                    "Wird noch verwendet",
                    f"'{rid}' wird noch von aktiven KPIs verwendet:\n{', '.join(users)}\n\n"
                    "Trotzdem deaktivieren?"):
                return
        snapshot()
        r["use"] = not r.get("use", True)
        save_tab(key)
        refresh(key)

    # --- Save: offene Bearbeitung uebernehmen + beide CSVs schreiben -------
    status = ttk.Label(bar, text="", foreground="#2E7D32")

    def save_now(_=None):
        if pending["commit"] and pending["commit"]() is False:
            status.config(text="Nicht gespeichert (ungueltige Eingabe)", foreground="#C62828")
            return
        for k in tabs:
            save_tab(k)
        status.config(text=f"Gespeichert {datetime.now():%H:%M:%S}", foreground="#2E7D32")

    # Tastenkuerzel: Cmd+S (macOS) bzw. Strg+S
    root.bind("<Command-s>" if sys.platform == "darwin" else "<Control-s>", save_now)

    # --- Knoepfe je nach Rolle --------------------------------------------
    ttk.Button(bar, text="Save", command=save_now).pack(side="left", padx=(0, 6))
    add_btn = None
    if can_add(ROLE):
        add_btn = ttk.Button(bar, text="Add KPI...", command=add_dialog)
        add_btn.pack(side="left")
    if ROLE in ("admin", "named"):
        ttk.Button(bar, text="Delete selected", command=delete_selected).pack(side="left", padx=6)
    if can_use_undo(ROLE):
        undo_btn = ttk.Button(bar, text="Undo", command=do_undo, state="disabled")
        undo_btn.pack(side="left", padx=(0, 6))
    ttk.Button(bar, text="Reload", command=reload_file).pack(side="left")
    ttk.Button(bar, text="Build graph", command=build_graph).pack(side="left", padx=6)
    status.pack(side="left", padx=8)

    if ROLE == "user":
        ttk.Label(bar, text="(nur Lesen + Kommentare)", foreground="#a00").pack(side="left", padx=8)

    # --- Tabs anlegen + Tabwechsel ----------------------------------------
    for k in tabs:
        make_table(k)

    def on_tab_changed(_=None):
        if pending["commit"]:                  # offene Bearbeitung beim Wechsel uebernehmen
            pending["commit"]()
        t = tabs[active_key()]
        path_label.config(text=str(t["path"]))
        if add_btn is not None:
            add_btn.config(text=t["add_title"] + "...")

    notebook.bind("<<NotebookTabChanged>>", on_tab_changed)

    refresh()
    on_tab_changed()
    root.mainloop()


if __name__ == "__main__":
    launch_gui()