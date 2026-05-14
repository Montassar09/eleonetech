"""
load.py  —  Chargement ETL vers PostgreSQL
==========================================
Charge les données brutes  → eleonetech_staging
Charge les données propres → eleonetech_dw

Prérequis :
    1. python extract.py    → output/*.csv
    2. python transform.py  → output/clean/*.csv
    3. Dans pgAdmin :
       CREATE DATABASE eleonetech_staging;
       CREATE DATABASE eleonetech_dw;

Dépendances :
    pip install pandas psycopg2-binary sqlalchemy

Usage :
    python load.py
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from sqlalchemy import create_engine, text

# ── Configuration ──────────────────────────────────────────────
DB_HOST     = "localhost"
DB_PORT     = 5432
DB_USER     = "postgres"
DB_PASSWORD = ""            # laisser vide si pas de mot de passe
DB_STAGING  = "eleonetech_staging"
DB_DW       = "eleonetech_dw"

BASE_DIR   = Path(__file__).parent
RAW_DIR    = BASE_DIR / "output"
CLEAN_DIR  = BASE_DIR / "output" / "clean"

def get_engine(db):
    if DB_PASSWORD:
        url = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{db}"
    else:
        url = f"postgresql+psycopg2://{DB_USER}@{DB_HOST}:{DB_PORT}/{db}"
    return create_engine(url)

# ── STAGING SQL ────────────────────────────────────────────────
STAGING_SQL = """
CREATE TABLE IF NOT EXISTS stg_charges_employes (id TEXT,matricule TEXT,nom_prenom TEXT,numero_ot TEXT,type_intervention TEXT,code_equipement TEXT,description_equipement TEXT,date_debut TEXT,hrs_travaux TEXT,periode_debut TEXT,periode_fin TEXT,annee TEXT,total_hrs_employe TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS stg_ratio_intervention (id TEXT,annee TEXT,mois TEXT,mois_num TEXT,nb_ot_total TEXT,temp_intervention_total TEXT,nb_curatif TEXT,temp_curatif TEXT,ratio_curatif_pct TEXT,nb_preventif TEXT,temp_preventif TEXT,ratio_preventif_pct TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS stg_situation_mensuelle (id TEXT,annee TEXT,mois TEXT,mois_num TEXT,entite TEXT,ot_lance_prev TEXT,ot_lance_cura TEXT,ot_lance_autre TEXT,ot_honore_prev TEXT,ot_honore_cura TEXT,ot_honore_autre TEXT,pct_real_prev TEXT,pct_real_cura TEXT,pct_real_autre TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS stg_cout_materiel (id TEXT,date_debut TEXT,date_fin TEXT,annee TEXT,mois TEXT,entite TEXT,zone TEXT,type_intervention TEXT,cout_tnd TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS stg_taux_disponibilite (id TEXT,date_debut TEXT,date_fin TEXT,annee TEXT,mois TEXT,mois_libelle TEXT,entite TEXT,num_ligne TEXT,code_ligne TEXT,description TEXT,t_ouverture TEXT,t_arret TEXT,nb_arret TEXT,tbf TEXT,mtbf TEXT,mttr TEXT,disponibilite_pct TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS stg_energie_photovoltaique (id TEXT,date TEXT,mois TEXT,puissance_installee_kwp TEXT,production_journaliere_kwh TEXT,production_cumulee_kwh TEXT,heures_equivalentes_h TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS stg_energie_eau (id TEXT,feuille TEXT,date TEXT,compteur_m3 TEXT,consommation_jour_m3 TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS stg_energie_electricite (id TEXT,feuille TEXT,date TEXT,kwh_jour TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS stg_pieces_rechange_catalogue (id TEXT,equipement TEXT,code_prc TEXT,code_prc_format TEXT,designation TEXT,cout_tnd TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS stg_pieces_rechange_mouvements (id TEXT,code_prc TEXT,created_at TEXT);
"""

# ── DW SQL ─────────────────────────────────────────────────────
DW_SQL = """
CREATE TABLE IF NOT EXISTS charges_employes (id SERIAL PRIMARY KEY,matricule VARCHAR(20),nom_prenom VARCHAR(100),numero_ot TEXT UNIQUE,type_intervention TEXT,code_equipement VARCHAR(50),description_equipement TEXT,date_debut TIMESTAMP,hrs_travaux NUMERIC(10,3),annee_mois VARCHAR(7),periode_debut VARCHAR(20),periode_fin VARCHAR(20),annee SMALLINT,total_hrs_employe NUMERIC(10,3));
CREATE TABLE IF NOT EXISTS ratio_intervention (id SERIAL PRIMARY KEY,annee SMALLINT,mois VARCHAR(20),mois_num SMALLINT,nb_ot_total INTEGER,temp_intervention_total NUMERIC(10,2),nb_curatif INTEGER,temp_curatif NUMERIC(10,2),ratio_curatif_pct NUMERIC(5,2),nb_preventif INTEGER,temp_preventif NUMERIC(10,2),ratio_preventif_pct NUMERIC(5,2),UNIQUE(annee,mois));
CREATE TABLE IF NOT EXISTS situation_mensuelle (id SERIAL PRIMARY KEY,annee SMALLINT,mois VARCHAR(20),mois_num SMALLINT,entite VARCHAR(10),ot_lance_prev INTEGER,ot_lance_cura INTEGER,ot_lance_autre INTEGER,ot_honore_prev INTEGER,ot_honore_cura INTEGER,ot_honore_autre INTEGER,pct_real_prev NUMERIC(5,2),pct_real_cura NUMERIC(5,2),pct_real_autre NUMERIC(5,2),ot_lance_total INTEGER,ot_honore_total INTEGER,pct_real_global NUMERIC(5,2),UNIQUE(annee,mois,entite));
CREATE TABLE IF NOT EXISTS cout_materiel (id SERIAL PRIMARY KEY,date_debut DATE,date_fin DATE,annee SMALLINT,mois SMALLINT,entite VARCHAR(10),zone VARCHAR(10),type_intervention TEXT,cout_tnd NUMERIC(12,3),UNIQUE(annee,mois,entite,zone,type_intervention));
CREATE TABLE IF NOT EXISTS taux_disponibilite (id SERIAL PRIMARY KEY,date_debut DATE,date_fin DATE,annee SMALLINT,mois SMALLINT,mois_libelle VARCHAR(20),entite VARCHAR(20),num_ligne SMALLINT,code_ligne VARCHAR(20),description VARCHAR(200),t_ouverture NUMERIC(10,2),t_arret NUMERIC(10,2),nb_arret NUMERIC(10,2),tbf NUMERIC(10,2),mtbf NUMERIC(10,2),mttr NUMERIC(10,2),disponibilite_pct NUMERIC(5,2),classe_dispo VARCHAR(30),UNIQUE(annee,mois,entite,code_ligne));
CREATE TABLE IF NOT EXISTS energie_photovoltaique (id SERIAL PRIMARY KEY,date DATE UNIQUE,mois VARCHAR(7),puissance_installee_kwp NUMERIC(8,2),production_journaliere_kwh NUMERIC(10,3),production_cumulee_kwh NUMERIC(12,3),heures_equivalentes_h NUMERIC(8,3),gain_pv_tnd NUMERIC(12,3));
CREATE TABLE IF NOT EXISTS energie_eau (id SERIAL PRIMARY KEY,feuille VARCHAR(20),date DATE,compteur_m3 NUMERIC(12,3),consommation_jour_m3 NUMERIC(10,3),annee_mois VARCHAR(7),annee SMALLINT,mois_num SMALLINT,UNIQUE(feuille,date));
CREATE TABLE IF NOT EXISTS energie_electricite (id SERIAL PRIMARY KEY,feuille VARCHAR(20),date DATE,kwh_jour NUMERIC(12,3),UNIQUE(feuille,date));
CREATE TABLE IF NOT EXISTS pieces_rechange_catalogue (id SERIAL PRIMARY KEY,equipement VARCHAR(100),code_prc VARCHAR(20) UNIQUE,code_prc_format VARCHAR(15),designation VARCHAR(200),cout_tnd NUMERIC(12,3));
CREATE TABLE IF NOT EXISTS pieces_rechange_mouvements (id SERIAL PRIMARY KEY,code_prc VARCHAR(20),date_mouvement DATE,quantite NUMERIC(10,3),direction VARCHAR(10),description_mouvement TEXT,has_ot_lie BOOLEAN,stock_avant NUMERIC(10,3),stock_apres NUMERIC(10,3),annee_mois VARCHAR(7));
"""

STAGING_TABLES = [
    {"csv":"charges_employes.csv",          "table":"stg_charges_employes"},
    {"csv":"ratio_intervention.csv",        "table":"stg_ratio_intervention"},
    {"csv":"situation_mensuelle.csv",       "table":"stg_situation_mensuelle"},
    {"csv":"cout_materiel.csv",             "table":"stg_cout_materiel"},
    {"csv":"taux_disponibilite.csv",        "table":"stg_taux_disponibilite"},
    {"csv":"energie_photovoltaique.csv",    "table":"stg_energie_photovoltaique"},
    {"csv":"energie_eau.csv",               "table":"stg_energie_eau"},
    {"csv":"energie_electricite.csv",       "table":"stg_energie_electricite"},
    {"csv":"pieces_rechange_catalogue.csv", "table":"stg_pieces_rechange_catalogue"},
    {"csv":"pieces_rechange_mouvements.csv","table":"stg_pieces_rechange_mouvements"},
]

DW_TABLES = [
    {"csv":"charges_employes_clean.csv",           "table":"charges_employes",          "keys":["numero_ot"]},
    {"csv":"ratio_intervention_clean.csv",         "table":"ratio_intervention",        "keys":["annee","mois"]},
    {"csv":"situation_mensuelle_clean.csv",        "table":"situation_mensuelle",       "keys":["annee","mois","entite"]},
    {"csv":"cout_materiel_clean.csv",              "table":"cout_materiel",             "keys":["annee","mois","entite","zone","type_intervention"]},
    {"csv":"taux_disponibilite_clean.csv",         "table":"taux_disponibilite",        "keys":["annee","mois","entite","code_ligne"]},
    {"csv":"energie_photovoltaique_clean.csv",     "table":"energie_photovoltaique",    "keys":["date"]},
    {"csv":"energie_eau_clean.csv",                "table":"energie_eau",               "keys":["feuille","date"]},
    {"csv":"energie_electricite_clean.csv",        "table":"energie_electricite",       "keys":["feuille","date"]},
    {"csv":"pieces_rechange_catalogue_clean.csv",  "table":"pieces_rechange_catalogue", "keys":["code_prc"]},
    {"csv":"pieces_rechange_mouvements_clean.csv", "table":"pieces_rechange_mouvements","keys":[]},
]

def clean_value(v):
    if v is None: return None
    if isinstance(v, float) and (np.isnan(v) or np.isinf(v)): return None
    if isinstance(v, str) and v.lower() in ("nan","nat","none",""): return None
    return v

def load_staging_table(engine, cfg):
    csv_path = RAW_DIR / cfg["csv"]
    if not csv_path.exists(): return 0
    df = pd.read_csv(csv_path, encoding="utf-8-sig", low_memory=False, dtype=str)
    df = df.where(pd.notna(df), None)
    with engine.connect() as conn:
        r = conn.execute(text(f"SELECT column_name FROM information_schema.columns WHERE table_name='{cfg['table']}' ORDER BY ordinal_position"))
        stg_cols = [x[0] for x in r]
    cols = [c for c in df.columns if c in stg_cols]
    df[cols].to_sql(cfg["table"], engine, if_exists="append", index=False, method="multi", chunksize=500)
    return len(df)

def load_dw_table(engine, cfg):
    csv_path = CLEAN_DIR / cfg["csv"]
    if not csv_path.exists(): return 0, 0
    df = pd.read_csv(csv_path, encoding="utf-8-sig", low_memory=False)
    df = df.where(pd.notna(df), None)
    if "id" in df.columns: df = df.drop(columns=["id"])
    with engine.connect() as conn:
        r = conn.execute(text(f"SELECT column_name FROM information_schema.columns WHERE table_name='{cfg['table']}' AND column_name!='id' ORDER BY ordinal_position"))
        dw_cols = [x[0] for x in r]
    cols = [c for c in df.columns if c in dw_cols]
    df = df[cols]
    inserted = skipped = 0
    with engine.begin() as conn:
        for _, row in df.iterrows():
            rd = {k: clean_value(v) for k, v in row.items()}
            rc = {k: v for k, v in rd.items() if v is not None}
            if not rc: continue
            ci = list(rc.keys())
            kp = [k for k in cfg["keys"] if k in ci]
            conflict = f"ON CONFLICT ({','.join(kp)}) DO NOTHING" if kp else ""
            r = conn.execute(text(f"INSERT INTO {cfg['table']} ({','.join(ci)}) VALUES ({','.join([':'+c for c in ci])}) {conflict}"), rc)
            if r.rowcount > 0: inserted += 1
            else: skipped += 1
    return inserted, skipped

def main():
    print("="*65)
    print("  ETL LOAD  —  Eleonetech")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*65)

    # Connexions
    stg_engine = dw_engine = None
    for db, attr in [(DB_STAGING,"stg_engine"),(DB_DW,"dw_engine")]:
        try:
            eng = get_engine(db)
            with eng.connect() as conn: conn.execute(text("SELECT 1"))
            print(f"  ✓  Connexion {db}")
            if attr == "stg_engine": stg_engine = eng
            else: dw_engine = eng
        except Exception as e:
            print(f"  ✗  {db} : {e}")
            print(f"     → CREATE DATABASE {db};")

    # Tables staging
    if stg_engine:
        with stg_engine.begin() as conn:
            for t in STAGING_TABLES:
                conn.execute(text(f"DROP TABLE IF EXISTS {t['table']} CASCADE"))
            for s in STAGING_SQL.split(";"):
                s = s.strip()
                if s: conn.execute(text(s))
        print("\n  ✓  Tables stg_* créées")

    # Tables DW
    if dw_engine:
        with dw_engine.begin() as conn:
            for t in reversed(DW_TABLES):
                conn.execute(text(f"DROP TABLE IF EXISTS {t['table']} CASCADE"))
            for s in DW_SQL.split(";"):
                s = s.strip()
                if s: conn.execute(text(s))
        print("  ✓  Tables DW créées\n")

    # Load staging
    if stg_engine:
        print(f"  ── STAGING ({DB_STAGING}) ──────────────────────────")
        for cfg in STAGING_TABLES:
            try:
                n = load_staging_table(stg_engine, cfg)
                print(f"  ✓  {cfg['table']:<45} {n:>5} lignes")
            except Exception as e:
                print(f"  ✗  {cfg['table']:<45} {e}")

    # Load DW
    if dw_engine:
        print(f"\n  ── DW ({DB_DW}) ──────────────────────────────────")
        tot_ins = tot_dup = 0
        for cfg in DW_TABLES:
            try:
                ins, dup = load_dw_table(dw_engine, cfg)
                tot_ins += ins; tot_dup += dup
                print(f"  ✓  {cfg['table']:<45} {ins:>5} insérées | {dup:>4} doublons")
            except Exception as e:
                print(f"  ✗  {cfg['table']:<45} {e}")

    # Vérification
    print("\n" + "="*65)
    print("  VÉRIFICATION FINALE")
    print("="*65)
    for label, engine, tables in [
        (DB_STAGING, stg_engine, STAGING_TABLES),
        (DB_DW,      dw_engine,  DW_TABLES),
    ]:
        if not engine: continue
        print(f"\n  {label} :")
        with engine.connect() as conn:
            for cfg in tables:
                try:
                    n = conn.execute(text(f"SELECT COUNT(*) FROM {cfg['table']}")).scalar()
                    print(f"    {cfg['table']:<45} {n:>5} lignes")
                except: pass
    print("="*65)

if __name__ == "__main__":
    main()
