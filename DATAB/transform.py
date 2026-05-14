"""
transform.py  —  Nettoyage et transformation des données ETL Eleonetech
========================================================================
Lit les CSVs bruts produits par extract.py (dans output/)
Produit des CSVs propres dans output/clean/

Dépendances :
    pip install pandas pdfplumber openpyxl

Usage :
    python transform.py
"""

import re
import csv
import warnings
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

warnings.filterwarnings("ignore")

# ── Configuration ──────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent
INPUT_DIR   = BASE_DIR / "output"          # CSVs bruts de extract.py
OUTPUT_DIR  = BASE_DIR / "output" / "clean"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CREATED_AT = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ── Helpers ────────────────────────────────────────────────────────────────────

def fr_float(s):
    """Convertit un nombre français (virgule, espaces) en float."""
    if pd.isna(s) or s is None:
        return None
    try:
        return float(str(s).replace(" ", "").replace(",", ".").strip("%"))
    except (ValueError, AttributeError):
        return None


def save(df, filename):
    path = OUTPUT_DIR / filename
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"  ✓  {filename:<55} {len(df):>5} lignes")
    return df


def load_raw(filename):
    path = INPUT_DIR / filename
    if not path.exists():
        print(f"  !  {filename} introuvable dans {INPUT_DIR} — ignoré")
        return None
    return pd.read_csv(path, encoding="utf-8-sig", low_memory=False)


ZONE_MAP = {
    "BAT": "BAT", "BÂTIMENT": "BAT", "BATIMENT": "BAT",
    "CMS": "CMS", "MAG": "MAG", "MEZ": "MEZ",
    "SEP": "SEP", "THT": "THT",
    "UAP4": "UAP4", "UAP 4": "UAP4",
    "SG": "SG", "EOT": "EOT",
}

FONCTION_MAP = {
    "1511": "Infrastructure équipe 1",
    "2207": "Infrastructure équipe 2",
    "2301": "CMS - Convoyeurs machines",
    "2303": "Vernissage",
    "2504": "Logistique",
    "":     "Direction / Supervision",
}

MOIS_NUM = {
    "JANVIER": 1, "FÉVRIER": 2, "FEVRIER": 2, "MARS": 3,
    "AVRIL": 4, "MAI": 5, "JUIN": 6, "JUILLET": 7,
    "AOÛT": 8, "AOUT": 8, "SEPTEMBRE": 9, "OCTOBRE": 10,
    "NOVEMBRE": 11, "DÉCEMBRE": 12, "DECEMBRE": 12,
}


# ═══════════════════════════════════════════════════════════════════════════════
# 1. CHARGES EMPLOYÉS
# ═══════════════════════════════════════════════════════════════════════════════

def transform_charges_employes():
    print("\n[1/8] Charges employés")
    df = load_raw("charges_employes.csv")
    if df is None:
        return

    nb_avant = len(df)

    # 1. Supprimer les doublons exacts
    df = df.drop_duplicates(subset=["numero_ot", "matricule", "date_debut"])

    # 2. Convertir date_debut en datetime
    df["date_debut"] = pd.to_datetime(
        df["date_debut"], format="%d/%m/%Y %H:%M", errors="coerce"
    )

    # 3. Nettoyer hrs_travaux (virgule → float)
    df["hrs_travaux"] = df["hrs_travaux"].apply(fr_float)
    df["total_hrs_employe"] = df["total_hrs_employe"].apply(fr_float)

    # 4. Supprimer lignes sans OT valide
    df = df[df["numero_ot"].notna() & df["matricule"].notna()]

    # 5. Nettoyer type_intervention (strip + capitalise)
    df["type_intervention"] = (
        df["type_intervention"].astype(str).str.strip().str.capitalize()
    )

    # 6. Normaliser code_equipement (majuscules, strip)
    df["code_equipement"] = df["code_equipement"].astype(str).str.strip().str.upper()

    # 7. Nettoyer description_equipement
    df["description_equipement"] = (
        df["description_equipement"].astype(str).str.strip()
    )

    # 8. Ajouter colonne annee_mois pour analyses
    df["annee_mois"] = df["date_debut"].dt.to_period("M").astype(str)

    # 9. Renuméroter
    df = df.reset_index(drop=True)
    df["id"] = df.index + 1

    print(f"     Avant: {nb_avant} | Après: {len(df)} | Supprimés: {nb_avant - len(df)}")

    cols = ["id", "matricule", "nom_prenom", "numero_ot", "type_intervention",
            "code_equipement", "description_equipement", "date_debut",
            "hrs_travaux", "annee_mois", "periode_debut", "periode_fin",
            "annee", "total_hrs_employe"]
    save(df[cols], "charges_employes_clean.csv")


# ═══════════════════════════════════════════════════════════════════════════════
# 2. RATIO PRÉVENTIF / CURATIF
# ═══════════════════════════════════════════════════════════════════════════════

def transform_ratio():
    print("\n[2/8] Ratio préventif/curatif")
    df = load_raw("ratio_intervention.csv")
    if df is None:
        return

    # 1. Convertir virgules → float sur toutes les colonnes numériques
    num_cols = ["nb_ot_total", "temp_intervention_total",
                "nb_curatif", "temp_curatif", "ratio_curatif_pct",
                "nb_preventif", "temp_preventif", "ratio_preventif_pct"]
    for col in num_cols:
        df[col] = df[col].apply(fr_float)

    # 2. Normaliser mois → numéro
    df["mois_num"] = df["mois"].str.upper().map(MOIS_NUM)

    # 3. Normaliser zones (si présente)
    if "zone" in df.columns:
        df["zone"] = df["zone"].str.upper().str.strip().map(
            lambda z: ZONE_MAP.get(z, z)
        )

    # 4. Supprimer doublons
    df = df.drop_duplicates(subset=["annee", "mois"])

    # 5. Trier
    df = df.sort_values(["annee", "mois_num"]).reset_index(drop=True)
    df["id"] = df.index + 1

    # 6. Vérification cohérence ratios
    mask_bad = (df["ratio_curatif_pct"] + df["ratio_preventif_pct"]).round(0) != 100
    if mask_bad.any():
        print(f"     ⚠  {mask_bad.sum()} lignes avec ratio total ≠ 100%")

    save(df, "ratio_intervention_clean.csv")


# ═══════════════════════════════════════════════════════════════════════════════
# 3. SITUATION MENSUELLE
# ═══════════════════════════════════════════════════════════════════════════════

def transform_situation_mensuelle():
    print("\n[3/8] Situation mensuelle")
    df = load_raw("situation_mensuelle.csv")
    if df is None:
        return

    # 1. Convertir colonnes numériques
    num_cols = ["ot_lance_prev", "ot_lance_cura", "ot_lance_autre",
                "ot_honore_prev", "ot_honore_cura", "ot_honore_autre"]
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    # 2. Convertir pourcentages (supprimer %)
    for col in ["pct_real_prev", "pct_real_cura", "pct_real_autre"]:
        df[col] = df[col].astype(str).str.replace("%", "", regex=False)
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 3. Ajouter mois_num
    df["mois_num"] = df["mois"].str.upper().map(MOIS_NUM)

    # 4. Calculer taux de réalisation global
    df["ot_lance_total"]  = df["ot_lance_prev"]  + df["ot_lance_cura"]
    df["ot_honore_total"] = df["ot_honore_prev"] + df["ot_honore_cura"]
    df["pct_real_global"] = (
        (df["ot_honore_total"] / df["ot_lance_total"].replace(0, np.nan)) * 100
    ).round(2)

    # 5. Normaliser entite
    df["entite"] = df["entite"].astype(str).str.upper().str.strip()

    # 6. Supprimer doublons
    df = df.drop_duplicates(subset=["annee", "mois", "entite"])

    # 7. Trier
    df = df.sort_values(["annee", "mois_num", "entite"]).reset_index(drop=True)
    df["id"] = df.index + 1

    save(df, "situation_mensuelle_clean.csv")


# ═══════════════════════════════════════════════════════════════════════════════
# 4. COÛT MATÉRIEL
# ═══════════════════════════════════════════════════════════════════════════════

def transform_cout_materiel():
    print("\n[4/8] Coût matériel")
    df = load_raw("cout_materiel.csv")
    if df is None:
        return

    # 1. Convertir cout_tnd (virgules → float)
    df["cout_tnd"] = df["cout_tnd"].apply(fr_float).fillna(0.0)

    # 2. Normaliser zone via ZONE_MAP
    df["zone"] = (
        df["zone"].astype(str).str.upper().str.strip()
        .map(lambda z: ZONE_MAP.get(z, z))
    )

    # 3. Normaliser type_intervention
    df["type_intervention"] = (
        df["type_intervention"].astype(str).str.strip()
        .map({"Curative": "CURA", "Préventive": "PREV", "Total": "TOTAL"})
        .fillna(df["type_intervention"])
    )

    # 4. Normaliser entite
    df["entite"] = df["entite"].astype(str).str.upper().str.strip()

    # 5. Convertir dates
    df["date_debut"] = pd.to_datetime(df["date_debut"], format="%d/%m/%Y", errors="coerce")
    df["date_fin"]   = pd.to_datetime(df["date_fin"],   format="%d/%m/%Y", errors="coerce")

    # 6. Supprimer lignes avec cout = 0 et type != TOTAL (pas informatif)
    df = df[~((df["cout_tnd"] == 0) & (df["type_intervention"] != "TOTAL"))]

    # 7. Supprimer doublons
    df = df.drop_duplicates(subset=["annee", "mois", "entite", "zone", "type_intervention"])

    # 8. Trier
    df = df.sort_values(["annee", "mois", "entite", "zone"]).reset_index(drop=True)
    df["id"] = df.index + 1

    save(df, "cout_materiel_clean.csv")


# ═══════════════════════════════════════════════════════════════════════════════
# 5. TAUX DE DISPONIBILITÉ
# ═══════════════════════════════════════════════════════════════════════════════

def transform_taux_disponibilite():
    print("\n[5/8] Taux de disponibilité")
    df = load_raw("taux_disponibilite.csv")
    if df is None:
        return

    nb_avant = len(df)

    # 1. Convertir colonnes numériques (virgules → float)
    num_cols = ["t_ouverture", "t_arret", "nb_arret",
                "tbf", "mtbf", "mttr", "disponibilite_pct"]
    for col in num_cols:
        df[col] = df[col].apply(fr_float)

    # 2. Supprimer lignes parasites du graphique TOP 5
    #    (lignes sans code_ligne valide ou avec disponibilite_pct absurde)
    df = df[df["code_ligne"].astype(str).str.len() >= 3]
    df = df[df["disponibilite_pct"].between(0, 100, inclusive="both")]

    # 3. Supprimer doublons
    df = df.drop_duplicates(
        subset=["annee", "mois", "entite", "code_ligne"]
    )

    # 4. Normaliser entite
    df["entite"] = df["entite"].astype(str).str.upper().str.strip()

    # 5. Classer la disponibilité
    df["classe_dispo"] = pd.cut(
        df["disponibilite_pct"],
        bins=[0, 70, 85, 95, 100],
        labels=["Critique (<70%)", "Faible (70-85%)",
                "Acceptable (85-95%)", "Bonne (>95%)"],
        include_lowest=True,
    )

    # 6. Convertir dates
    df["date_debut"] = pd.to_datetime(df["date_debut"], format="%d/%m/%Y", errors="coerce")
    df["date_fin"]   = pd.to_datetime(df["date_fin"],   format="%d/%m/%Y", errors="coerce")

    # 7. Trier
    df = df.sort_values(["annee", "mois", "entite", "num_ligne"]).reset_index(drop=True)
    df["id"] = df.index + 1

    print(f"     Avant: {nb_avant} | Après: {len(df)} | Supprimés: {nb_avant - len(df)}")
    save(df, "taux_disponibilite_clean.csv")


# ═══════════════════════════════════════════════════════════════════════════════
# 6. HEURES TRAVAILLÉES
# ═══════════════════════════════════════════════════════════════════════════════

def transform_heures_travaillees():
    print("\n[6/8] Heures travaillées")
    df = load_raw("heures_travaillees.csv")
    if df is None:
        return

    # 1. Convertir heures (virgules → float)
    df["heures"] = df["heures"].apply(fr_float)

    # 2. Supprimer lignes sans heures valides
    df = df[df["heures"].notna() & (df["heures"] >= 0)]

    # 3. Standardiser noms de fonctions via FONCTION_MAP
    df["matricule_str"] = df["matricule_fonction"].astype(str).str.strip()
    df["libelle_standardise"] = df["matricule_str"].map(FONCTION_MAP).fillna(
        df["libelle_fonction"].astype(str).str.strip()
    )

    # 4. Ajouter mois_num si absent
    if "mois_num" not in df.columns or df["mois_num"].isna().all():
        df["mois_num"] = df["mois"].str.upper().map(MOIS_NUM)

    # 5. Normaliser entite
    df["entite"] = df["entite"].astype(str).str.upper().str.strip()

    # 6. Supprimer doublons
    df = df.drop_duplicates(
        subset=["annee", "mois", "entite", "matricule_fonction"]
    )

    # 7. Trier
    df = df.sort_values(["annee", "mois_num", "entite", "matricule_fonction"]).reset_index(drop=True)
    df["id"] = df.index + 1

    cols = ["id", "annee", "mois", "mois_num", "entite",
            "matricule_fonction", "libelle_standardise", "heures"]
    save(df[cols], "heures_travaillees_clean.csv")


# ═══════════════════════════════════════════════════════════════════════════════
# 7. ÉNERGIE — PHOTOVOLTAÏQUE
# ═══════════════════════════════════════════════════════════════════════════════

def transform_energie_pv():
    print("\n[7a/8] Énergie — Photovoltaïque")
    df = load_raw("energie_photovoltaique.csv")
    if df is None:
        return

    nb_avant = len(df)

    # 1. Supprimer colonnes inutiles
    cols_drop = [c for c in ["id", "mois", "created_at"] if c in df.columns]
    df = df.drop(columns=cols_drop)

    # 2. Supprimer ligne corrompue (puissance = 100 au lieu de 322)
    if "puissance_installee_kwp" in df.columns:
        df = df[df["puissance_installee_kwp"].apply(fr_float) == 322.0].reset_index(drop=True)

    # 3. Convertir date STRING → datetime
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # 4. Avant mise en service (24/09/2025) → 0.0
    MISE_EN_SERVICE = pd.Timestamp("2025-09-24")
    if "production_journaliere_kwh" in df.columns:
        mask_avant = df["date"] < MISE_EN_SERVICE
        df.loc[mask_avant, "production_journaliere_kwh"] = 0.0
        df["production_journaliere_kwh"] = df["production_journaliere_kwh"].apply(fr_float)

    # 5. Trier par date
    df = df.sort_values("date").reset_index(drop=True)

    # 6. Calculer production cumulée et heures équivalentes
    if "production_journaliere_kwh" in df.columns and "puissance_installee_kwp" in df.columns:
        df["production_cumulee_kwh"] = df["production_journaliere_kwh"].cumsum().round(2)
        df["heures_equivalentes_h"]  = (
            df["production_journaliere_kwh"] / df["puissance_installee_kwp"].apply(fr_float)
        ).round(3)

    # 7. Ajouter colonne annee_mois
    df["annee_mois"] = df["date"].dt.to_period("M").astype(str)

    # 8. Renuméroter
    df.insert(0, "id", range(1, len(df) + 1))

    print(f"     Avant: {nb_avant} | Après: {len(df)} | Ligne corrompue supprimée: {nb_avant - len(df)}")
    save(df, "energie_photovoltaique_clean.csv")


# ═══════════════════════════════════════════════════════════════════════════════
# 7b. ÉNERGIE — EAU
# ═══════════════════════════════════════════════════════════════════════════════

def transform_energie_eau():
    print("\n[7b/8] Énergie — Eau")
    df = load_raw("energie_eau.csv")
    if df is None:
        return

    # 1. Convertir date
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # 2. Convertir colonnes numériques
    df["compteur_m3"]       = df["compteur_m3"].apply(fr_float)
    df["consommation_jour_m3"] = df["consommation_jour_m3"].apply(fr_float)

    # 3. Conserver NULL jours sans relevé (week-ends) — comportement normal
    # Ne pas remplacer par 0 car ce sont des jours non travaillés

    # 4. Supprimer lignes sans date valide
    df = df[df["date"].notna()]

    # 5. Ajouter annee_mois
    df["annee_mois"] = df["date"].dt.to_period("M").astype(str)
    df["annee"]      = df["date"].dt.year
    df["mois_num"]   = df["date"].dt.month

    # 6. Trier
    df = df.sort_values(["feuille", "date"]).reset_index(drop=True)
    df["id"] = df.index + 1

    save(df, "energie_eau_clean.csv")


# ═══════════════════════════════════════════════════════════════════════════════
# 8. PIÈCES DE RECHANGE — CATALOGUE
# ═══════════════════════════════════════════════════════════════════════════════

def transform_prc_catalogue():
    print("\n[8a/8] Pièces de rechange — Catalogue")
    df = load_raw("pieces_rechange_catalogue.csv")
    if df is None:
        return

    # 1. Strip sur noms de colonnes (espace invisible 'Désignation ')
    df.columns = df.columns.str.strip()

    # 2. Propager famille équipement (ffill sur NaN)
    if "equipement" in df.columns:
        df["equipement"] = df["equipement"].ffill()

    # 3. Chercher colonne désignation (avec ou sans espace)
    desig_col = next((c for c in df.columns if "sign" in c.lower()), None)
    if desig_col:
        # Normaliser casse (capitalize)
        df[desig_col] = df[desig_col].astype(str).str.strip().str.capitalize()
        # Renommer
        df = df.rename(columns={desig_col: "designation"})

    # 4. Renommer colonnes → noms DW
    rename_map = {}
    for col in df.columns:
        if "equipement" in col.lower():
            rename_map[col] = "famille_equipement"
        elif "code" in col.lower() and "prc" in col.lower():
            rename_map[col] = "code_prc"
        elif "cout" in col.lower() or "co" in col.lower() and "tnd" in col.lower():
            rename_map[col] = "cout_unitaire_tnd"
    df = df.rename(columns=rename_map)

    # 5. Formater code PRC : 8 chiffres avec zéros → PRC00001220
    if "code_prc" in df.columns:
        df["code_prc"] = df["code_prc"].astype(str).str.strip()
        df["code_prc_format"] = "PRC" + df["code_prc"].str.zfill(8)

    # 6. Convertir cout en float
    if "cout_unitaire_tnd" in df.columns:
        df["cout_unitaire_tnd"] = df["cout_unitaire_tnd"].apply(fr_float)

    # 7. Supprimer lignes sans code valide
    if "code_prc" in df.columns:
        df = df[df["code_prc"].notna() & (df["code_prc"] != "nan")]

    # 8. Renuméroter
    df = df.reset_index(drop=True)
    df["id"] = df.index + 1

    save(df, "pieces_rechange_catalogue_clean.csv")


# ═══════════════════════════════════════════════════════════════════════════════
# 8b. PIÈCES DE RECHANGE — MOUVEMENTS
# ═══════════════════════════════════════════════════════════════════════════════

def transform_prc_mouvements():
    print("\n[8b/8] Pièces de rechange — Mouvements")
    df = load_raw("pieces_rechange_mouvements.csv")
    if df is None:
        return

    nb_avant = len(df)

    # 1. Chercher colonne date (IPTDAT ou Imputation)
    date_col = next((c for c in df.columns if "IPTAT" in c or "Imputation" in c or "IPTDAT" in c), None)
    if date_col:
        # Convertir format DD/MM/YYYY
        df["date_mouvement"] = pd.to_datetime(
            df[date_col], format="%d/%m/%Y", errors="coerce", dayfirst=True
        )

    # 2. Chercher colonne quantité (QTYPCU ou Quantité)
    qty_col = next((c for c in df.columns if "QTYPCU" in c or "Quantit" in c), None)
    if qty_col:
        df["quantite"] = pd.to_numeric(df[qty_col], errors="coerce")
        df["direction"] = df["quantite"].apply(
            lambda q: "sortie" if (pd.notna(q) and q < 0) else "entree"
        )

    # 3. Chercher colonne description mouvement (MVTDES)
    mvt_col = next((c for c in df.columns if "MVTDES" in c or "D\u00e9signation mvt" in c), None)
    if mvt_col:
        # Remplacer chaînes vides par NA (sortie sans OT lié = normal)
        df[mvt_col] = df[mvt_col].replace("", pd.NA)
        df["has_ot_lie"] = df[mvt_col].notna()
        df = df.rename(columns={mvt_col: "description_mouvement"})

    # 4. Chercher stock avant/après
    bef_col = next((c for c in df.columns if "BEFSTO" in c or "Stock avant" in c), None)
    aft_col = next((c for c in df.columns if "AFTSTO" in c or "Stock apr" in c), None)
    if bef_col:
        df["stock_avant"] = pd.to_numeric(df[bef_col], errors="coerce")
    if aft_col:
        df["stock_apres"] = pd.to_numeric(df[aft_col], errors="coerce")

    # 5. Supprimer lignes sans date valide
    if "date_mouvement" in df.columns:
        df = df[df["date_mouvement"].notna()]

    # 6. Ajouter annee_mois
    if "date_mouvement" in df.columns:
        df["annee_mois"] = df["date_mouvement"].dt.to_period("M").astype(str)

    # 7. Garder colonnes propres
    cols_keep = ["code_prc", "date_mouvement", "quantite", "direction",
                 "description_mouvement", "has_ot_lie",
                 "stock_avant", "stock_apres", "annee_mois"]
    cols_keep = [c for c in cols_keep if c in df.columns]
    df = df[cols_keep]

    # 8. Trier et renuméroter
    if "date_mouvement" in df.columns:
        df = df.sort_values(["code_prc", "date_mouvement"]).reset_index(drop=True)
    df.insert(0, "id", range(1, len(df) + 1))

    print(f"     Avant: {nb_avant} | Après: {len(df)} | Supprimés: {nb_avant - len(df)}")
    save(df, "pieces_rechange_mouvements_clean.csv")


# ═══════════════════════════════════════════════════════════════════════════════
# RAPPORT DE QUALITÉ
# ═══════════════════════════════════════════════════════════════════════════════

def rapport_qualite():
    print("\n" + "=" * 60)
    print("  RAPPORT QUALITÉ — Données propres")
    print("=" * 60)

    total_lignes = 0
    total_nulls  = 0

    for csv_file in sorted(OUTPUT_DIR.glob("*.csv")):
        try:
            df = pd.read_csv(csv_file, encoding="utf-8-sig", low_memory=False)
            nulls = df.isnull().sum().sum()
            pct_null = (nulls / (len(df) * len(df.columns)) * 100) if len(df) > 0 else 0
            total_lignes += len(df)
            total_nulls  += nulls
            print(f"  {csv_file.name:<50} {len(df):>5} lignes  |  NULLs: {nulls:>4} ({pct_null:.1f}%)")
        except Exception as e:
            print(f"  {csv_file.name}: ERREUR — {e}")

    print("=" * 60)
    print(f"  Total : {total_lignes} lignes | {total_nulls} valeurs nulles")
    print(f"  Output: {OUTPUT_DIR.resolve()}")
    print("=" * 60)


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    print("=" * 60)
    print("  ETL TRANSFORM  —  Eleonetech")
    print(f"  {CREATED_AT}")
    print(f"  Input  : {INPUT_DIR.resolve()}")
    print(f"  Output : {OUTPUT_DIR.resolve()}")
    print("=" * 60)

    transform_charges_employes()
    transform_ratio()
    transform_situation_mensuelle()
    transform_cout_materiel()
    transform_taux_disponibilite()
    transform_heures_travaillees()
    transform_energie_pv()
    transform_energie_eau()
    transform_prc_catalogue()
    transform_prc_mouvements()

    rapport_qualite()


if __name__ == "__main__":
    main()
