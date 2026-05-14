"""
load_output_eleonetech.py
=========================
Charge les 11 CSV du dossier output/ vers PostgreSQL (eleonetech_db).

USAGE :
  1. pip install sqlalchemy psycopg2-binary pandas numpy
  2. python load_output_eleonetech.py

FICHIERS ATTENDUS dans output/ :
  charges_employes.csv
  cout_materiel.csv
  energie_eau.csv
  energie_photovoltaique.csv
  energie_production_pv.csv
  heures_travaillees.csv
  pieces_rechange_catalogue.csv
  pieces_rechange_mouvements.csv
  ratio_intervention.csv
  situation_mensuelle.csv
  taux_disponibilite.csv
"""

import sys
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime
from sqlalchemy import create_engine, text

# ═══════════════════════════════════════════════════════════════════
#  CONFIGURATION
# ═══════════════════════════════════════════════════════════════════

DB_HOST     = "localhost"
DB_PORT     = 5432
DB_NAME     = "eleonetech_db"
DB_USER     = "postgres"
DB_PASSWORD = ""          # ← ton mot de passe PostgreSQL ici

# Chemin vers le dossier output/
OUTPUT_DIR = Path(r"C:\Users\Nasrou\Desktop\data pfe\web\eleonetech_final-main\DATA\output")

# ═══════════════════════════════════════════════════════════════════
#  MAPPING  fichier CSV → table PostgreSQL + colonnes de conflit
# ═══════════════════════════════════════════════════════════════════

TABLES = [
    {
        "csv":   "charges_employes.csv",
        "table": "charges_employes",
        "conflict": [],           # pas de UNIQUE → INSERT simple
    },
    {
        "csv":   "ratio_intervention.csv",
        "table": "ratio_intervention",
        "conflict": [],
    },
    {
        "csv":   "situation_mensuelle.csv",
        "table": "situation_mensuelle",
        "conflict": [],
    },
    {
        "csv":   "cout_materiel.csv",
        "table": "cout_materiel",
        "conflict": [],
    },
    {
        "csv":   "taux_disponibilite.csv",
        "table": "taux_disponibilite",
        "conflict": [],
    },
    {
        "csv":   "heures_travaillees.csv",
        "table": "heures_travaillees",
        "conflict": [],
    },
    {
        "csv":   "energie_photovoltaique.csv",
        "table": "energie_photovoltaique",
        "conflict": [],
    },
    {
        "csv":   "energie_production_pv.csv",
        "table": "energie_production_pv",
        "conflict": [],
    },
    {
        "csv":   "energie_eau.csv",
        "table": "energie_eau",
        "conflict": [],
    },
    {
        "csv":   "pieces_rechange_catalogue.csv",
        "table": "pieces_rechange_catalogue",
        "conflict": [],
    },
    {
        "csv":   "pieces_rechange_mouvements.csv",
        "table": "pieces_rechange_mouvements",
        "conflict": [],
    },
]

# ═══════════════════════════════════════════════════════════════════
#  UTILITAIRES
# ═══════════════════════════════════════════════════════════════════

def get_engine():
    url = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    return create_engine(url, pool_pre_ping=True)


def sanitize(v):
    """Convertit NaN / inf / 'nan' en None pour PostgreSQL."""
    if v is None:
        return None
    if isinstance(v, float) and (np.isnan(v) or np.isinf(v)):
        return None
    if isinstance(v, str) and v.strip().lower() in ("nan", "nat", "none", ""):
        return None
    try:
        if pd.isnull(v):
            return None
    except Exception:
        pass
    return v


def read_csv(path: Path) -> pd.DataFrame:
    """Lit un CSV avec détection automatique de l'encodage."""
    for enc in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        try:
            df = pd.read_csv(path, encoding=enc, low_memory=False, dtype=str)
            df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
            return df
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Impossible de lire {path.name}")


def get_pg_columns(engine, table: str) -> list:
    """Récupère les colonnes de la table PostgreSQL (hors id)."""
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name   = :tbl
              AND column_name != 'id'
            ORDER BY ordinal_position
        """), {"tbl": table})
        return [r[0] for r in rows]


def create_table_from_df(engine, table: str, df: pd.DataFrame):
    """Crée la table PostgreSQL dynamiquement depuis les colonnes du CSV."""
    col_defs = ["id SERIAL PRIMARY KEY"]
    for col in df.columns:
        col_defs.append(f'"{col}" TEXT')
    ddl = f'CREATE TABLE IF NOT EXISTS "{table}" ({", ".join(col_defs)});'
    with engine.begin() as conn:
        conn.execute(text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))
        conn.execute(text(ddl))


def insert_df(engine, table: str, df: pd.DataFrame) -> tuple:
    """Insère toutes les lignes du DataFrame dans la table."""
    if df.empty:
        return 0, 0

    cols = list(df.columns)
    col_list     = ", ".join(f'"{c}"' for c in cols)
    placeholders = ", ".join(f":{c}" for c in cols)
    sql = text(f'INSERT INTO "{table}" ({col_list}) VALUES ({placeholders})')

    inserted = 0
    errors   = 0

    with engine.begin() as conn:
        for _, row in df.iterrows():
            row_dict = {c: sanitize(row[c]) for c in cols}
            # Retirer les None pour éviter les erreurs NOT NULL sur colonnes inconnues
            row_clean = {k: v for k, v in row_dict.items() if v is not None}
            if not row_clean:
                continue
            # Rebuild SQL avec seulement les colonnes non-None
            c_list = ", ".join(f'"{c}"' for c in row_clean)
            p_list = ", ".join(f":{c}" for c in row_clean)
            try:
                conn.execute(
                    text(f'INSERT INTO "{table}" ({c_list}) VALUES ({p_list})'),
                    row_clean
                )
                inserted += 1
            except Exception as e:
                errors += 1
                if errors <= 3:   # afficher max 3 erreurs par table
                    print(f"      ↳ Erreur ligne {_}: {e}")

    return inserted, errors


# ═══════════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════════

def main():
    print("=" * 65)
    print("  ETL LOAD — output/ → PostgreSQL (eleonetech_db)")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Base      : {DB_NAME}  |  {DB_HOST}:{DB_PORT}")
    print(f"  Dossier   : {OUTPUT_DIR}")
    print("=" * 65)

    # ── Vérification du dossier ──────────────────────────────────
    if not OUTPUT_DIR.exists():
        print(f"\n  ERREUR : dossier introuvable → {OUTPUT_DIR}")
        print("  Vérifiez le chemin OUTPUT_DIR dans le script.")
        sys.exit(1)

    # ── Vérification des fichiers ────────────────────────────────
    print("\n  Fichiers CSV détectés :")
    for cfg in TABLES:
        path = OUTPUT_DIR / cfg["csv"]
        status = "✓" if path.exists() else "✗ ABSENT"
        size   = f"({path.stat().st_size // 1024} Ko)" if path.exists() else ""
        print(f"    {status}  {cfg['csv']:<45} {size}")

    # ── Connexion PostgreSQL ─────────────────────────────────────
    print("\n  Connexion à PostgreSQL...")
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("  ✓  Connexion réussie")
    except Exception as e:
        print(f"  ✗  Connexion échouée : {e}")
        print("\n  Vérifiez DB_PASSWORD, DB_HOST, DB_NAME.")
        sys.exit(1)

    # ── Chargement ───────────────────────────────────────────────
    print(f"\n  {'Fichier CSV':<45} {'Lignes CSV':>10} {'Insérées':>10} {'Erreurs':>8}")
    print("  " + "-" * 75)

    total_inserted = 0
    total_errors   = 0

    for cfg in TABLES:
        path  = OUTPUT_DIR / cfg["csv"]
        table = cfg["table"]

        if not path.exists():
            print(f"  {'⊘ ' + cfg['csv']:<45} {'—':>10} {'—':>10} {'ABSENT':>8}")
            continue

        try:
            # Lire le CSV
            df = read_csv(path)
            n_csv = len(df)

            # Créer la table dynamiquement depuis les colonnes du CSV
            create_table_from_df(engine, table, df)

            # Insérer
            inserted, errors = insert_df(engine, table, df)
            total_inserted += inserted
            total_errors   += errors

            status = "OK" if errors == 0 else f"{errors} err"
            print(f"  {cfg['csv']:<45} {n_csv:>10} {inserted:>10} {status:>8}")

        except Exception as e:
            print(f"  {'✗ ' + cfg['csv']:<45} {'—':>10} {'—':>10} {'ERREUR':>8}")
            print(f"       ↳ {e}")

    # ── Rapport final ────────────────────────────────────────────
    print("\n" + "=" * 65)
    print("  RÉSUMÉ")
    print("=" * 65)
    print(f"  Total lignes insérées : {total_inserted}")
    print(f"  Total erreurs         : {total_errors}")

    print("\n  Vérification finale — lignes par table :")
    print(f"  {'Table':<45} {'Lignes':>8}")
    print("  " + "-" * 55)
    with engine.connect() as conn:
        for cfg in TABLES:
            try:
                n = conn.execute(
                    text(f'SELECT COUNT(*) FROM "{cfg["table"]}"')
                ).scalar()
                print(f"  {cfg['table']:<45} {n:>8}")
            except Exception:
                print(f"  {cfg['table']:<45} {'N/A':>8}")

    print("=" * 65)
    print(f"  Terminé : {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 65)


if __name__ == "__main__":
    main()