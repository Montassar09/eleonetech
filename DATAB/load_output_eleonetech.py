"""
load_output_eleonetech.py  —  version corrigée
===============================================
Fix 1 : colonne 'id' déjà dans les CSV → pas de doublon SERIAL
Fix 2 : encodage latin-1/cp1252 pour pieces_rechange_mouvements.csv
Fix 3 : nettoyage noms de colonnes (point-virgule, accents cassés)
"""

import re
import sys
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime
from sqlalchemy import create_engine, text

DB_HOST     = "localhost"
DB_PORT     = 5432
DB_NAME     = "eleonetech_db"
DB_USER     = "postgres"
DB_PASSWORD = ""    # ← ton mot de passe ici

OUTPUT_DIR  = Path(r"C:\Users\Nasrou\Desktop\data pfe\web\eleonetech_final-main\DATA\output")

TABLES = [
    {"csv": "charges_employes.csv",           "table": "charges_employes"},
    {"csv": "ratio_intervention.csv",         "table": "ratio_intervention"},
    {"csv": "situation_mensuelle.csv",         "table": "situation_mensuelle"},
    {"csv": "cout_materiel.csv",               "table": "cout_materiel"},
    {"csv": "taux_disponibilite.csv",          "table": "taux_disponibilite"},
    {"csv": "heures_travaillees.csv",          "table": "heures_travaillees"},
    {"csv": "energie_photovoltaique.csv",      "table": "energie_photovoltaique"},
    {"csv": "energie_production_pv.csv",       "table": "energie_production_pv"},
    {"csv": "energie_eau.csv",                 "table": "energie_eau"},
    {"csv": "pieces_rechange_catalogue.csv",   "table": "pieces_rechange_catalogue"},
    {"csv": "pieces_rechange_mouvements.csv",  "table": "pieces_rechange_mouvements"},
]

def get_engine():
    url = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    return create_engine(url, pool_pre_ping=True)

def sanitize(v):
    if v is None:
        return None
    if isinstance(v, float) and (np.isnan(v) or np.isinf(v)):
        return None
    if isinstance(v, str) and v.strip().lower() in ("nan","nat","none",""):
        return None
    try:
        if pd.isnull(v):
            return None
    except Exception:
        pass
    return v

def clean_col(name: str) -> str:
    """Nettoie un nom de colonne : retire ;, accents cassés, espaces."""
    name = str(name).strip().rstrip(";").strip()
    name = name.lower()
    name = re.sub(r"[^a-z0-9_]", "_", name)
    name = re.sub(r"_+", "_", name)
    return name.strip("_") or "col"

def read_csv(path: Path) -> pd.DataFrame:
    for enc in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        try:
            df = pd.read_csv(path, encoding=enc, low_memory=False, dtype=str)
            # Nettoyer noms de colonnes
            cols = [clean_col(c) for c in df.columns]
            # Dédoublonner
            seen = {}
            final = []
            for c in cols:
                if c in seen:
                    seen[c] += 1
                    final.append(f"{c}_{seen[c]}")
                else:
                    seen[c] = 0
                    final.append(c)
            df.columns = final
            return df
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Impossible de lire {path.name}")

def create_table(engine, table: str, df: pd.DataFrame):
    """
    Crée la table depuis les colonnes du CSV.
    FIX : si 'id' existe dans le CSV → pas de SERIAL supplémentaire.
    """
    col_defs = []
    has_id = "id" in df.columns
    for col in df.columns:
        if col == "id":
            col_defs.append(f'"{col}" INTEGER PRIMARY KEY')
        else:
            col_defs.append(f'"{col}" TEXT')
    if not has_id:
        col_defs.insert(0, "id SERIAL PRIMARY KEY")
    ddl = f'CREATE TABLE IF NOT EXISTS "{table}" ({", ".join(col_defs)});'
    with engine.begin() as conn:
        conn.execute(text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))
        conn.execute(text(ddl))

def insert_df(engine, table: str, df: pd.DataFrame):
    if df.empty:
        return 0, 0
    inserted = errors = 0
    cols = list(df.columns)
    with engine.begin() as conn:
        for _, row in df.iterrows():
            rc = {c: sanitize(row[c]) for c in cols if sanitize(row[c]) is not None}
            if not rc:
                continue
            cl = ", ".join(f'"{c}"' for c in rc)
            pl = ", ".join(f":{c}" for c in rc)
            try:
                conn.execute(text(f'INSERT INTO "{table}" ({cl}) VALUES ({pl})'), rc)
                inserted += 1
            except Exception as e:
                errors += 1
                if errors <= 3:
                    print(f"      ↳ {str(e)[:120]}")
    return inserted, errors

def main():
    print("=" * 65)
    print("  ETL LOAD v2 — output/ → PostgreSQL")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Base : {DB_NAME} | {DB_HOST}:{DB_PORT}")
    print(f"  Dir  : {OUTPUT_DIR}")
    print("=" * 65)

    if not OUTPUT_DIR.exists():
        print(f"\n  ERREUR : dossier introuvable → {OUTPUT_DIR}")
        sys.exit(1)

    print("\n  Fichiers CSV :")
    for cfg in TABLES:
        p = OUTPUT_DIR / cfg["csv"]
        st = "✓" if p.exists() else "✗ ABSENT"
        sz = f"({p.stat().st_size // 1024} Ko)" if p.exists() else ""
        print(f"    {st}  {cfg['csv']:<45} {sz}")

    print("\n  Connexion à PostgreSQL...")
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("  ✓  Connexion réussie")
    except Exception as e:
        print(f"  ✗  {e}")
        sys.exit(1)

    print(f"\n  {'Fichier CSV':<45} {'Lignes':>8} {'Insérées':>10} {'Erreurs':>8}")
    print("  " + "-" * 75)

    total_ins = total_err = 0

    for cfg in TABLES:
        path  = OUTPUT_DIR / cfg["csv"]
        table = cfg["table"]
        if not path.exists():
            print(f"  ⊘  {cfg['csv']:<43} {'—':>8} {'—':>10} {'ABSENT':>8}")
            continue
        try:
            df    = read_csv(path)
            n_csv = len(df)
            create_table(engine, table, df)
            ins, err = insert_df(engine, table, df)
            total_ins += ins
            total_err += err
            st = "OK" if err == 0 else f"{err} err"
            print(f"  ✓  {cfg['csv']:<43} {n_csv:>8} {ins:>10} {st:>8}")
        except Exception as e:
            print(f"  ✗  {cfg['csv']:<43} {'—':>8} {'—':>10} {'ERREUR':>8}")
            print(f"       ↳ {str(e)[:150]}")

    print("\n" + "=" * 65)
    print(f"  Insérées : {total_ins}  |  Erreurs : {total_err}")
    print("\n  Vérification finale :")
    print(f"  {'Table':<45} {'Lignes':>8}")
    print("  " + "-" * 55)
    with engine.connect() as conn:
        for cfg in TABLES:
            try:
                n = conn.execute(text(f'SELECT COUNT(*) FROM "{cfg["table"]}"')).scalar()
                icon = "✓" if n > 0 else "⚠"
                print(f"  {icon}  {cfg['table']:<43} {n:>8}")
            except Exception:
                print(f"  ✗  {cfg['table']:<43} {'N/A':>8}")
    print("=" * 65)
    print(f"  Terminé : {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 65)

if __name__ == "__main__":
    main()