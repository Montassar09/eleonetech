"""
extract.py  —  Extraction de toutes les sources de données Eleonetech
======================================================================
Structure attendue :
    DATA/
    ├── RATIO_PREV_CURA 2025.pdf
    ├── RATIO_PREV_CURA 2026.pdf
    ├── Cout_materiel/
    │   ├── Cout_materiel 012025.pdf ...
    ├── Divers/
    │   ├── Charges_employes2025.pdf
    │   ├── Charges_employes2026.pdf ...
    ├── energy/
    │   ├── production_photovoltaique.csv
    │   ├── Suivi_Journalier_Consomation_Eau_Electricité_2026.xlsx
    │   └── Suivi_Production Photovoltaique_2025_2026_EOT.xlsx
    ├── Heures_Travaillees/
    │   ├── Heures_Travaillees_Fonction  2025.pdf
    │   └── Heures_Travaillees_Fonction 2026.pdf
    ├── masters/
    │   ├── prc.xlsx
    │   └── Mouvements par article PRC*.csv
    ├── Situation_mensuelle/
    │   └── Situation_mensuelle_012025.pdf ...
    └── Taux disponbilite/
        └── TauxDisponibilit Janvier 2025.pdf ...

Mets extract.py dans le dossier DATA/ puis lance :
    python extract.py

Dépendances :
    pip install pdfplumber pandas openpyxl
"""

import re
import csv
from pathlib import Path
from datetime import datetime

import pdfplumber
import pandas as pd

# ── Configuration ──────────────────────────────────────────────────────────────
# BASE_DIR = dossier DATA où se trouve ce script
BASE_DIR   = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)
CREATED_AT = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# Sous-dossiers exacts
DIR_COUT       = BASE_DIR / "Cout_materiel"
DIR_DIVERS     = BASE_DIR / "Divers"
DIR_ENERGY     = BASE_DIR / "energy"
DIR_HEURES     = BASE_DIR / "Heures_Travaillees"
DIR_MASTERS    = BASE_DIR / "masters"
DIR_SITUATION  = BASE_DIR / "Situation_mensuelle"
DIR_TAUX       = BASE_DIR / "Taux disponbilite"

MOIS_MAP = {
    "janvier":1,"février":2,"fevrier":2,"mars":3,"avril":4,"mai":5,"juin":6,
    "juillet":7,"août":8,"aout":8,"septembre":9,"octobre":10,
    "novembre":11,"décembre":12,"decembre":12,
}
ZONES = {"BAT","CMS","MAG","MEZ","SEP","THT","UAP4","UAP1","UAP2","UAP3"}

# ── Helpers ────────────────────────────────────────────────────────────────────

def fr_float(s):
    if s is None:
        return None
    try:
        return float(str(s).replace(" ","").replace(",",".").strip("%"))
    except (ValueError, AttributeError):
        return None


def write_csv(path, rows, headers):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(f"  ✓  {path.name:<50} {len(rows):>5} lignes")


def pdf_lines(path):
    lines = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            lines.extend(l.strip() for l in text.split("\n") if l.strip())
    return lines


# ── Diagnostic ────────────────────────────────────────────────────────────────

def print_diagnostic():
    print("\n  Fichiers détectés :")
    checks = [
        (BASE_DIR,    "RATIO_PREV_CURA*.pdf",              "Ratio Prév/Cura"),
        (DIR_DIVERS,  "Charges_employes*.pdf",             "Charges employés"),
        (DIR_COUT,    "Cout_materiel*.pdf",                "Coût matériel"),
        (DIR_SITUATION,"Situation_mensuelle_*.pdf",        "Situation mensuelle"),
        (DIR_TAUX,    "TauxDisponibilit*.pdf",             "Taux disponibilité"),
        (DIR_HEURES,  "Heures_Travaillees_Fonction*.pdf",  "Heures travaillées"),
        (DIR_ENERGY,  "production_photovoltaique.csv",     "PV CSV"),
        (DIR_ENERGY,  "Suivi_Journalier*.xlsx",            "Eau / Électricité"),
        (DIR_ENERGY,  "Suivi_Production*.xlsx",            "Production PV XLSX"),
        (DIR_MASTERS, "prc.xlsx",                          "Catalogue PRC"),
        (DIR_MASTERS, "Mouvements par article*.csv",       "Mouvements stock"),
    ]
    all_ok = True
    for folder, pattern, label in checks:
        if not folder.exists():
            print(f"    [!!] {label:<35} DOSSIER INTROUVABLE : {folder.name}")
            all_ok = False
            continue
        files = sorted(folder.glob(pattern))
        if files:
            print(f"    [OK] {label:<35} {len(files)} fichier(s)")
        else:
            print(f"    [!!] {label:<35} AUCUN FICHIER  (dossier: {folder.name}, pattern: {pattern})")
            all_ok = False
    if not all_ok:
        print(f"\n  ⚠  Vérifiez les chemins. BASE_DIR = {BASE_DIR.resolve()}")
    print()


# ═══════════════════════════════════════════════════════════════════════════════
# 1. CHARGES EMPLOYÉS   →  DATA/Divers/Charges_employes2025.pdf  ...
# ═══════════════════════════════════════════════════════════════════════════════

def extract_charges_employes():
    print("[1/8] Charges employés")

    RE_EMPLOYEE = re.compile(r"^([A-Z0-9]{2,4})\s+(.+?)\s+(\d+[,]\d+)$")
    RE_OT_START = re.compile(r"^(20\d{8})\s")
    RE_DATE_HRS = re.compile(r"(\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2})\s+([\d,]+)$")
    RE_EQUIP    = re.compile(r"\b([A-Z]{2,}[-_]?[A-Z0-9]+[-_]?[A-Z0-9]*)\b")
    RE_FOOTER   = re.compile(r"^\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}")
    SKIP        = ["Charges des Employés","Du ","Au ","Matricule Nom",
                   "OT Interventio","Page ","Total Hrs","Nbr OT"]

    def parse_pdf(path):
        lines = pdf_lines(path)
        periode_debut = periode_fin = ""
        for line in lines[:10]:
            m = re.search(r"Du\s+(\d{2}/\d{2}/\d{4})", line)
            if m: periode_debut = m.group(1)
            m = re.search(r"Au\s+(\d{2}/\d{2}/\d{4})", line)
            if m: periode_fin = m.group(1)
        annee_m = re.search(r"(202\d)", path.name)
        annee = int(annee_m.group(1)) if annee_m else None

        records = []
        matricule = nom = total_hrs = None
        for line in lines:
            if RE_FOOTER.match(line) or any(line.startswith(p) for p in SKIP):
                continue
            m = RE_EMPLOYEE.match(line)
            if m and not re.match(r"^20[2-9]\d{7}$", m.group(1)):
                matricule = m.group(1)
                nom       = m.group(2).strip()
                total_hrs = fr_float(m.group(3))
                continue
            if RE_OT_START.match(line) and matricule:
                m_date = RE_DATE_HRS.search(line)
                if not m_date: continue
                tokens = line[:m_date.start()].split()
                numero = tokens[0]
                rest   = " ".join(tokens[1:])
                m_eq   = RE_EQUIP.search(rest)
                if m_eq:
                    equip  = m_eq.group(1)
                    interv = rest[:m_eq.start()].strip() or "Intervention"
                    desc   = rest[m_eq.end():].strip() or equip
                else:
                    equip = ""; interv = "Intervention"; desc = rest
                records.append({
                    "matricule": matricule, "nom_prenom": nom,
                    "numero_ot": numero, "type_intervention": interv,
                    "code_equipement": equip, "description_equipement": desc,
                    "date_debut": m_date.group(1),
                    "hrs_travaux": fr_float(m_date.group(2)),
                    "periode_debut": periode_debut, "periode_fin": periode_fin,
                    "annee": annee, "created_at": CREATED_AT,
                    "total_hrs_employe": total_hrs,
                })
        return records

    all_rows = []
    for pdf in sorted(DIR_DIVERS.glob("Charges_employes*.pdf")):
        rows = parse_pdf(pdf)
        all_rows.extend(rows)
        print(f"     {pdf.name}: {len(rows)} OTs")

    for i, r in enumerate(all_rows, 1):
        r["id"] = i

    headers = ["id","matricule","nom_prenom","numero_ot","type_intervention",
               "code_equipement","description_equipement","date_debut",
               "hrs_travaux","periode_debut","periode_fin","annee",
               "created_at","total_hrs_employe"]
    write_csv(OUTPUT_DIR / "charges_employes.csv", all_rows, headers)


# ═══════════════════════════════════════════════════════════════════════════════
# 2. RATIO PRÉVENTIF / CURATIF   →  DATA/RATIO_PREV_CURA 2025.pdf  ...
# ═══════════════════════════════════════════════════════════════════════════════

def extract_ratio():
    print("[2/8] Ratio préventif/curatif")
    rows = []

    for path in sorted(BASE_DIR.glob("RATIO_PREV_CURA*.pdf")):
        annee_m = re.search(r"(202\d)", path.name)
        annee   = int(annee_m.group(1)) if annee_m else None
        lines   = pdf_lines(path)
        mois = num_ot = temp_total = None
        nb_cur = temp_cur = ratio_cur = None
        nb_prev = temp_prev = ratio_prev = None

        for line in lines:
            for m_str in MOIS_MAP:
                if line.upper().startswith(m_str.upper()):
                    p = line.split()
                    if len(p) >= 3:
                        mois = m_str.upper(); num_ot = fr_float(p[1]); temp_total = fr_float(p[2])
            if mois and line.startswith("Curative"):
                p = line.split()
                if len(p) >= 4:
                    nb_cur = fr_float(p[1]); temp_cur = fr_float(p[2]); ratio_cur = fr_float(p[3])
            if mois and line.startswith("Préventive"):
                p = line.split()
                if len(p) >= 4:
                    nb_prev = fr_float(p[1]); temp_prev = fr_float(p[2]); ratio_prev = fr_float(p[3])
                if nb_cur is not None and nb_prev is not None:
                    rows.append({"id": len(rows)+1, "annee": annee, "mois": mois,
                        "nb_ot_total": num_ot, "temp_intervention_total": temp_total,
                        "nb_curatif": nb_cur, "temp_curatif": temp_cur,
                        "ratio_curatif_pct": ratio_cur,
                        "nb_preventif": nb_prev, "temp_preventif": temp_prev,
                        "ratio_preventif_pct": ratio_prev, "created_at": CREATED_AT})
                    nb_cur = nb_prev = None

    headers = ["id","annee","mois","nb_ot_total","temp_intervention_total",
               "nb_curatif","temp_curatif","ratio_curatif_pct",
               "nb_preventif","temp_preventif","ratio_preventif_pct","created_at"]
    write_csv(OUTPUT_DIR / "ratio_intervention.csv", rows, headers)


# ═══════════════════════════════════════════════════════════════════════════════
# 3. SITUATION MENSUELLE   →  DATA/Situation_mensuelle/Situation_mensuelle_012025.pdf ...
# ═══════════════════════════════════════════════════════════════════════════════

def extract_situation_mensuelle():
    print("[3/8] Situation mensuelle")
    RE_DATE   = re.compile(r"Du\s+(\w+)\s+Au\s+\w+\s+(\d{4})", re.IGNORECASE)
    RE_ENTITE = re.compile(r"Entité\s*:\s*(\w+)")
    rows = []

    for path in sorted(DIR_SITUATION.glob("Situation_mensuelle_*.pdf")):
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                lines = [l.strip() for l in (page.extract_text() or "").split("\n") if l.strip()]
                mois = annee = entite = None
                for line in lines:
                    m = RE_DATE.search(line)
                    if m: mois = m.group(1).upper(); annee = int(m.group(2))
                    m = RE_ENTITE.search(line)
                    if m: entite = m.group(1)
                    if line.startswith("TOTAL") and mois:
                        p = line.split()
                        if len(p) >= 10:
                            rows.append({"id": len(rows)+1,
                                "annee": annee, "mois": mois, "entite": entite,
                                "ot_lance_prev":   fr_float(p[1]),
                                "ot_lance_cura":   fr_float(p[2]),
                                "ot_lance_autre":  fr_float(p[3]),
                                "ot_honore_prev":  fr_float(p[4]),
                                "ot_honore_cura":  fr_float(p[5]),
                                "ot_honore_autre": fr_float(p[6]),
                                "pct_real_prev":  p[7],
                                "pct_real_cura":  p[8],
                                "pct_real_autre": p[9],
                                "created_at": CREATED_AT})

    headers = ["id","annee","mois","entite",
               "ot_lance_prev","ot_lance_cura","ot_lance_autre",
               "ot_honore_prev","ot_honore_cura","ot_honore_autre",
               "pct_real_prev","pct_real_cura","pct_real_autre","created_at"]
    write_csv(OUTPUT_DIR / "situation_mensuelle.csv", rows, headers)


# ═══════════════════════════════════════════════════════════════════════════════
# 4. COÛT MATÉRIEL   →  DATA/Cout_materiel/Cout_materiel 012025.pdf ...
# ═══════════════════════════════════════════════════════════════════════════════

def extract_cout_materiel():
    print("[4/8] Coût matériel")
    RE_DU = re.compile(r"Du\s+(\d{2}/\d{2}/\d{4})\s+Au\s+(\d{2}/\d{2}/\d{4})")
    TYPES = {"Curative", "Préventive"}
    rows  = []

    for path in sorted(DIR_COUT.glob("Cout_materiel*.pdf")):
        with pdfplumber.open(path) as pdf:
            lines = [l.strip() for l in (pdf.pages[0].extract_text() or "").split("\n") if l.strip()]
        date_debut = date_fin = entite = zone = annee = mois = None

        for line in lines:
            m = RE_DU.search(line)
            if m:
                date_debut, date_fin = m.group(1), m.group(2)
                annee = int(date_debut[-4:]); mois = int(date_debut[3:5])
            if " : " in line and date_debut:
                entite = line.split(":")[0].strip().split()[-1]
            for z in ZONES:
                if line == z or line.startswith(z + " "):
                    zone = z
                    p = line.split()
                    if len(p) == 2:
                        rows.append({"id": len(rows)+1,
                            "date_debut": date_debut, "date_fin": date_fin,
                            "annee": annee, "mois": mois, "entite": entite,
                            "zone": zone, "type_intervention": "Total",
                            "cout_tnd": fr_float(p[1]), "created_at": CREATED_AT})
            for t in TYPES:
                if line.startswith(t) and zone and date_debut:
                    rows.append({"id": len(rows)+1,
                        "date_debut": date_debut, "date_fin": date_fin,
                        "annee": annee, "mois": mois, "entite": entite,
                        "zone": zone, "type_intervention": t,
                        "cout_tnd": fr_float(line[len(t):].strip()),
                        "created_at": CREATED_AT})

    headers = ["id","date_debut","date_fin","annee","mois","entite",
               "zone","type_intervention","cout_tnd","created_at"]
    write_csv(OUTPUT_DIR / "cout_materiel.csv", rows, headers)


# ═══════════════════════════════════════════════════════════════════════════════
# 5. TAUX DE DISPONIBILITÉ   →  DATA/Taux disponbilite/TauxDisponibilit Janvier 2025.pdf ...
# ═══════════════════════════════════════════════════════════════════════════════

def extract_taux_disponibilite():
    print("[5/8] Taux de disponibilité")
    RE_DU     = re.compile(r"DU\s*:\s*(\d{2}/\d{2}/\d{4})\s+AU\s*:\s*(\d{2}/\d{2}/\d{4})")
    RE_ENTITE = re.compile(r"Entité\s*:\s*(.+)")
    rows = []

    for path in sorted(DIR_TAUX.glob("TauxDisponibilit*.pdf")):
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                lines = [l.strip() for l in (page.extract_text() or "").split("\n") if l.strip()]
                date_debut = date_fin = entite = annee = mois = None
                for line in lines:
                    m = RE_DU.search(line)
                    if m:
                        date_debut, date_fin = m.group(1), m.group(2)
                        annee = int(date_debut[-4:]); mois = int(date_debut[3:5])
                    m = RE_ENTITE.search(line)
                    if m: entite = m.group(1).strip()
                    parts = line.split()
                    if (parts and parts[0].isdigit() and len(parts) >= 9
                            and date_debut and "%" in parts[-1]):
                        try:
                            rows.append({"id": len(rows)+1,
                                "date_debut": date_debut, "date_fin": date_fin,
                                "annee": annee, "mois": mois, "entite": entite,
                                "num_ligne": int(parts[0]), "code_ligne": parts[1],
                                "description": " ".join(parts[2:-7]),
                                "t_ouverture": fr_float(parts[-7]),
                                "t_arret":     fr_float(parts[-6]),
                                "nb_arret":    fr_float(parts[-5]),
                                "tbf":         fr_float(parts[-4]),
                                "mtbf":        fr_float(parts[-3]),
                                "mttr":        fr_float(parts[-2]),
                                "disponibilite_pct": fr_float(parts[-1]),
                                "created_at": CREATED_AT})
                        except Exception:
                            pass

    headers = ["id","date_debut","date_fin","annee","mois","entite",
               "num_ligne","code_ligne","description",
               "t_ouverture","t_arret","nb_arret","tbf","mtbf","mttr",
               "disponibilite_pct","created_at"]
    write_csv(OUTPUT_DIR / "taux_disponibilite.csv", rows, headers)


# ═══════════════════════════════════════════════════════════════════════════════
# 6. HEURES TRAVAILLÉES   →  DATA/Heures_Travaillees/Heures_Travaillees_Fonction  2025.pdf ...
# ═══════════════════════════════════════════════════════════════════════════════

def extract_heures_travaillees():
    print("[6/8] Heures travaillées")
    MOIS_LIST = ["janvier","février","mars","avril","mai","juin",
                 "juillet","août","septembre","octobre","novembre","décembre"]
    rows = []

    for path in sorted(DIR_HEURES.glob("Heures_Travaillees_Fonction*.pdf")):
        annee_m = re.search(r"(202\d)", path.name)
        annee   = int(annee_m.group(1)) if annee_m else None
        lines   = pdf_lines(path)
        entite  = None
        header_mois = []

        for line in lines:
            m = re.search(r"Entité\s*:\s*(\w+)", line)
            if m: entite = m.group(1)
            tokens_lower = [t.lower() for t in line.split()]
            mois_in_line = [t for t in tokens_lower if t in MOIS_LIST]
            if mois_in_line:
                header_mois.extend(mois_in_line); continue
            if header_mois and (":" in line or line.lower().startswith("total")):
                if ":" in line:
                    left, right = line.split(":", 1)
                    mat = left.strip(); parts = right.strip().split()
                    libelle = parts[0] if parts else ""; valeurs = parts[1:]
                else:
                    mat = ""; libelle = "total"; valeurs = line.split()[1:]
                for i, mois in enumerate(header_mois):
                    if i < len(valeurs):
                        rows.append({"id": len(rows)+1,
                            "annee": annee, "mois": mois.upper(),
                            "mois_num": MOIS_MAP.get(mois),
                            "entite": entite,
                            "matricule_fonction": mat,
                            "libelle_fonction": libelle,
                            "heures": fr_float(valeurs[i]),
                            "created_at": CREATED_AT})

    headers = ["id","annee","mois","mois_num","entite",
               "matricule_fonction","libelle_fonction","heures","created_at"]
    write_csv(OUTPUT_DIR / "heures_travaillees.csv", rows, headers)


# ═══════════════════════════════════════════════════════════════════════════════
# 7. ÉNERGIE   →  DATA/energy/
# ═══════════════════════════════════════════════════════════════════════════════

def extract_energie():
    print("[7/8] Énergie")

    # PV CSV
    pv_csv = DIR_ENERGY / "production_photovoltaique.csv"
    if pv_csv.exists():
        df = pd.read_csv(pv_csv)
        df["created_at"] = CREATED_AT
        df.to_csv(OUTPUT_DIR / "energie_photovoltaique.csv", index=False, encoding="utf-8-sig")
        print(f"  ✓  energie_photovoltaique.csv{'':<22} {len(df):>5} lignes")
    else:
        print(f"  ! production_photovoltaique.csv introuvable dans {DIR_ENERGY}")

    # Eau & Électricité XLSX
    suivi_files = sorted(DIR_ENERGY.glob("Suivi_Journalier*.xlsx"))
    if suivi_files:
        xf = pd.ExcelFile(suivi_files[0])
        eau_rows = []
        for sheet in [s for s in xf.sheet_names if s.startswith("EAU")]:
            df = xf.parse(sheet, header=None)
            header_row = None
            for i, row in df.iterrows():
                if any(str(v).strip() == "Heure" for v in row.values):
                    header_row = i; break
            if header_row is None: continue
            for _, row in df.iloc[header_row + 1:].iterrows():
                date_val = row.iloc[0]; compteur = row.iloc[2]; c_jours = row.iloc[3]
                if pd.isna(date_val) or pd.isna(compteur): continue
                eau_rows.append({"id": len(eau_rows)+1, "feuille": sheet,
                    "date": str(date_val)[:10],
                    "compteur_m3": fr_float(str(compteur)),
                    "consommation_jour_m3": fr_float(str(c_jours)),
                    "created_at": CREATED_AT})
        write_csv(OUTPUT_DIR / "energie_eau.csv", eau_rows,
                  ["id","feuille","date","compteur_m3","consommation_jour_m3","created_at"])

    # Production PV XLSX
    pv_xlsx = sorted(DIR_ENERGY.glob("Suivi_Production*.xlsx"))
    if pv_xlsx:
        df = pd.read_excel(pv_xlsx[0], header=None)
        header_row = None
        for i, row in df.iterrows():
            if str(row.iloc[0]).strip() == "Type":
                header_row = i; break
        if header_row is not None:
            dates = [str(v)[:10] for v in df.iloc[header_row].iloc[1:]
                     if pd.notna(v) and str(v) != "nan"]
            pv_rows = []
            for _, row in df.iloc[header_row + 1:].iterrows():
                label = str(row.iloc[0]).strip()
                if not label or label == "nan": continue
                for j, date in enumerate(dates):
                    val = row.iloc[j+1] if j+1 < len(row) else None
                    if pd.notna(val):
                        pv_rows.append({"id": len(pv_rows)+1, "type": label,
                            "date": date, "valeur": fr_float(str(val)),
                            "created_at": CREATED_AT})
            write_csv(OUTPUT_DIR / "energie_production_pv.csv", pv_rows,
                      ["id","type","date","valeur","created_at"])


# ═══════════════════════════════════════════════════════════════════════════════
# 8. PIÈCES DE RECHANGE   →  DATA/masters/
# ═══════════════════════════════════════════════════════════════════════════════

def extract_pieces_rechange():
    print("[8/8] Pièces de rechange")

    # Catalogue
    prc_path = DIR_MASTERS / "prc.xlsx"
    if prc_path.exists():
        df = pd.read_excel(prc_path)
        df.columns = ["equipement","code_prc","designation","cout_tnd"]
        df["equipement"] = df["equipement"].ffill()
        df = df.dropna(subset=["code_prc"])
        df["code_prc"] = df["code_prc"].astype(str).str.zfill(8)
        df.insert(0, "id", range(1, len(df)+1))
        df["created_at"] = CREATED_AT
        df.to_csv(OUTPUT_DIR / "pieces_rechange_catalogue.csv", index=False, encoding="utf-8-sig")
        print(f"  ✓  pieces_rechange_catalogue.csv{'':<19} {len(df):>5} lignes")

    # Mouvements
    mouv_rows = []
    for path in sorted(DIR_MASTERS.glob("Mouvements par article*.csv")):
        prc_m    = re.search(r"PRC(\d+)", path.name)
        code_prc = prc_m.group(1).zfill(8) if prc_m else "00000000"
        content  = path.read_text(encoding="latin-1")
        lines    = content.split("\n")
        header_idx = None
        for i, line in enumerate(lines):
            if "STOFCY" in line or "IPTDAT" in line:
                header_idx = i; break
        if header_idx is None: continue
        header_raw = lines[header_idx].strip().strip('"').split('";"')
        label_line = lines[header_idx+1] if header_idx+1 < len(lines) else ""
        labels_raw = label_line.strip().strip('"').split('";"')
        col_names  = [labels_raw[j].strip('"').strip() or header_raw[j].strip('"').strip()
                      for j in range(len(labels_raw))]
        for line in lines[header_idx+2:]:
            line = line.strip()
            if not line or line.startswith('"---"'): continue
            parts = line.strip('"').split('";"')
            if len(parts) < 5: continue
            row = {"id": len(mouv_rows)+1, "code_prc": code_prc}
            for j, col in enumerate(col_names[:len(parts)]):
                row[col] = parts[j].strip('"').strip()
            row["created_at"] = CREATED_AT
            mouv_rows.append(row)

    if mouv_rows:
        all_keys = (["id","code_prc"] +
                    [k for k in mouv_rows[0] if k not in ("id","code_prc","created_at")] +
                    ["created_at"])
        write_csv(OUTPUT_DIR / "pieces_rechange_mouvements.csv", mouv_rows, all_keys)
    else:
        print("  ! Aucun mouvement extrait")


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    print("=" * 60)
    print("  ETL EXTRACT  —  Eleonetech")
    print(f"  {CREATED_AT}")
    print(f"  BASE_DIR : {BASE_DIR.resolve()}")
    print("=" * 60)
    print_diagnostic()

    extract_charges_employes()
    extract_ratio()
    extract_situation_mensuelle()
    extract_cout_materiel()
    extract_taux_disponibilite()
    extract_heures_travaillees()
    extract_energie()
    extract_pieces_rechange()

    print("\n" + "=" * 60)
    print(f"  CSVs générés dans : {OUTPUT_DIR.resolve()}")
    print("=" * 60)
    for c in sorted(OUTPUT_DIR.glob("*.csv")):
        with open(c, encoding="utf-8-sig") as f:
            n = sum(1 for _ in f) - 1
        print(f"  {c.name:<50} {n:>5} lignes")
    print("=" * 60)


if __name__ == "__main__":
    main()