"""
transform_staging.py  —  version finale corrigée
==================================================
Tables sources réelles dans eleonetech_db :
  stg_ratio_intervention         → stg_clean_ratio
  stg_taux_disponibilite         → stg_clean_taux_dispo
  stg_cout_materiel              → stg_clean_cout_materiel
  stg_pieces_rechange_catalogue  → stg_clean_prc_catalogue
  stg_pieces_rechange_mouvements → stg_clean_prc_mouvements
  stg_energie_eau                → stg_clean_eau
  stg_energie_photovoltaique     → stg_clean_production_pv
  stg_situation_mensuelle        → stg_clean_situation
  consommation_electricite       → stg_clean_electricite  (table app web RT)

USAGE :
  python transform_staging.py --pwd mon_mdp
"""

import argparse, sys
import numpy as np
import pandas as pd
from datetime import datetime
from sqlalchemy import create_engine, text

# ═══════════════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════════════

DEFAULTS = dict(host="localhost", port=5432,
                db="eleonetech_db", user="postgres", pwd="")

MOIS_NOM = {
    1:'Janvier', 2:'Février',  3:'Mars',     4:'Avril',
    5:'Mai',     6:'Juin',     7:'Juillet',  8:'Août',
    9:'Septembre',10:'Octobre',11:'Novembre',12:'Décembre'
}
ZONE_MAP = {
    'BAT':'BAT','CMS':'CMS','MAG':'MAG','MEZ':'MEZ',
    'SEP':'SEP','THT':'THT','UAP4':'UAP4','SG':'SG','EOT':'EOT'
}
TYPE_MAP = {
    'CURATIVE':'CURA','CURATIF':'CURA','CURA':'CURA',
    'PRÉVENTIVE':'PREV','PREVENTIVE':'PREV','PRÉVENTIF':'PREV','PREV':'PREV',
    'ACTION AMÉLIORATIVE':'AUTRE','AUTRE':'AUTRE'
}

# ═══════════════════════════════════════════════════════════════
#  DDL — TABLES CLEAN
# ═══════════════════════════════════════════════════════════════

DDL_CLEAN = """
DROP TABLE IF EXISTS stg_clean_ratio CASCADE;
CREATE TABLE stg_clean_ratio (
    annee               SMALLINT    NOT NULL,
    mois_num            SMALLINT    NOT NULL,
    mois_nom            VARCHAR(20) NOT NULL,
    annee_mois          VARCHAR(7)  NOT NULL,
    nb_ot_total         INTEGER,
    temps_total_h       NUMERIC(10,2),
    nb_curatif          INTEGER,
    temps_curatif_h     NUMERIC(10,2),
    ratio_curatif_pct   NUMERIC(5,2),
    nb_preventif        INTEGER,
    temps_preventif_h   NUMERIC(10,2),
    ratio_preventif_pct NUMERIC(5,2),
    UNIQUE (annee, mois_num)
);

DROP TABLE IF EXISTS stg_clean_taux_dispo CASCADE;
CREATE TABLE stg_clean_taux_dispo (
    annee             SMALLINT    NOT NULL,
    mois_num          SMALLINT    NOT NULL,
    mois_nom          VARCHAR(20),
    annee_mois        VARCHAR(7)  NOT NULL,
    date_debut        DATE,
    date_fin          DATE,
    code_ligne        VARCHAR(20) NOT NULL,
    description       TEXT,
    t_ouverture_h     NUMERIC(10,2),
    t_arret_h         NUMERIC(10,2),
    nb_arrets         NUMERIC(10,2),
    tbf_h             NUMERIC(10,2),
    mtbf_h            NUMERIC(10,2),
    mttr_h            NUMERIC(10,2),
    disponibilite_pct NUMERIC(5,2),
    UNIQUE (annee, mois_num, code_ligne)
);

DROP TABLE IF EXISTS stg_clean_cout_materiel CASCADE;
CREATE TABLE stg_clean_cout_materiel (
    annee             SMALLINT    NOT NULL,
    mois_num          SMALLINT    NOT NULL,
    annee_mois        VARCHAR(7)  NOT NULL,
    zone              VARCHAR(10) NOT NULL,
    type_intervention VARCHAR(10) NOT NULL,
    cout_tnd          NUMERIC(12,3) NOT NULL,
    UNIQUE (annee, mois_num, zone, type_intervention)
);

DROP TABLE IF EXISTS stg_clean_prc_catalogue CASCADE;
CREATE TABLE stg_clean_prc_catalogue (
    code_prc           VARCHAR(15)   NOT NULL UNIQUE,
    designation        TEXT          NOT NULL,
    famille_equipement TEXT,
    cout_unitaire_tnd  NUMERIC(12,3)
);

DROP TABLE IF EXISTS stg_clean_prc_mouvements CASCADE;
CREATE TABLE stg_clean_prc_mouvements (
    code_prc    VARCHAR(15) NOT NULL,
    date_mvt    DATE,
    annee_mois  VARCHAR(7),
    quantite    NUMERIC(10,3),
    direction   VARCHAR(10),
    stock_avant NUMERIC(10,3),
    stock_apres NUMERIC(10,3)
);

DROP TABLE IF EXISTS stg_clean_eau CASCADE;
CREATE TABLE stg_clean_eau (
    date_releve   DATE        NOT NULL UNIQUE,
    annee_mois    VARCHAR(7)  NOT NULL,
    annee         SMALLINT    NOT NULL,
    mois_num      SMALLINT    NOT NULL,
    compteur_m3   NUMERIC(12,3),
    conso_jour_m3 NUMERIC(10,3)
);

DROP TABLE IF EXISTS stg_clean_production_pv CASCADE;
CREATE TABLE stg_clean_production_pv (
    date_releve                DATE        NOT NULL UNIQUE,
    annee_mois                 VARCHAR(7)  NOT NULL,
    annee                      SMALLINT    NOT NULL,
    mois_num                   SMALLINT    NOT NULL,
    puissance_installee_kwp    NUMERIC(8,2),
    production_journaliere_kwh NUMERIC(10,3),
    production_cumulee_kwh     NUMERIC(12,3),
    heures_equivalentes_h      NUMERIC(8,3)
);

DROP TABLE IF EXISTS stg_clean_situation CASCADE;
CREATE TABLE stg_clean_situation (
    annee          SMALLINT    NOT NULL,
    mois_num       SMALLINT    NOT NULL,
    annee_mois     VARCHAR(7)  NOT NULL,
    ot_lance_prev  INTEGER,
    ot_lance_cura  INTEGER,
    ot_honore_prev INTEGER,
    ot_honore_cura INTEGER,
    pct_prev       NUMERIC(5,2),
    pct_cura       NUMERIC(5,2),
    UNIQUE (annee, mois_num)
);

DROP TABLE IF EXISTS stg_clean_electricite CASCADE;
CREATE TABLE stg_clean_electricite (
    date_releve   DATE          NOT NULL UNIQUE,
    annee_mois    VARCHAR(7)    NOT NULL,
    annee         SMALLINT      NOT NULL,
    mois_num      SMALLINT      NOT NULL,
    phase1_kwh    NUMERIC(12,3),
    phase2_kwh    NUMERIC(12,3),
    phase3_kwh    NUMERIC(12,3),
    conso_jour_kwh NUMERIC(12,3),
    cout_total_tnd NUMERIC(12,3)
);
"""

# ═══════════════════════════════════════════════════════════════
#  UTILITAIRES
# ═══════════════════════════════════════════════════════════════

def get_engine(args):
    url = (f"postgresql+psycopg2://{args.user}:{args.pwd}"
           f"@{args.host}:{args.port}/{args.db}")
    return create_engine(url, pool_pre_ping=True)

def read_stg(engine, table):
    with engine.connect() as conn:
        return pd.read_sql(text(f"SELECT * FROM {table}"), conn)

def load_clean(engine, table, df, cols):
    df = df[[c for c in cols if c in df.columns]].copy()
    if df.empty:
        return 0
    # Replace NaN with None for PostgreSQL
    df = df.where(pd.notna(df), other=None)
    df.to_sql(table, engine, if_exists='append', index=False, method='multi')
    return len(df)

def to_float(v):
    """'1 234,56' / '46,00%' / '46.00' → float ou None"""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return None if np.isnan(float(v)) else float(v)
    s = str(v).strip().replace('\xa0','').replace(' ','').replace(',','.').replace('%','')
    try:
        return float(s)
    except (ValueError, TypeError):
        return None

def to_int(v):
    f = to_float(v)
    return None if f is None else int(round(f))

def to_date(v):
    if v is None:
        return None
    try:
        return pd.to_datetime(str(v).strip(), dayfirst=True, errors='coerce').date()
    except Exception:
        return None

def make_annee_mois(annee, mois_num):
    try:
        return f"{int(annee):04d}-{int(mois_num):02d}"
    except Exception:
        return None

def log(source, dest, n_in, n_out):
    icon = "✓" if n_out > 0 else "⚠"
    dropped = n_in - n_out
    print(f"  {icon}  {source:<35} {n_in:>6} → {n_out:>6}  (−{dropped} supprimées)")

# ═══════════════════════════════════════════════════════════════
#  TRANSFORM 1 — stg_ratio_intervention
# ═══════════════════════════════════════════════════════════════

def transform_ratio(engine):
    """
    Colonnes source : id, annee, mois, mois_num, nb_ot_total,
                      temp_intervention_total, nb_curatif, temp_curatif,
                      ratio_curatif_pct, nb_preventif, temp_preventif,
                      ratio_preventif_pct, created_at
    Supprimées      : id, mois (texte FR remplacé par mois_nom standard),
                      created_at
    Normalisations  : décimaux FR → float, mois_num → int,
                      mois_nom calculé, annee_mois calculé
    """
    df = read_stg(engine, 'stg_ratio_intervention')
    n_in = len(df)

    # Convertir numériques
    df['annee']    = df['annee'].apply(to_int)
    df['mois_num'] = df['mois_num'].apply(to_int)
    df['nb_ot_total']            = df['nb_ot_total'].apply(to_int)
    df['temps_total_h']          = df['temp_intervention_total'].apply(to_float)
    df['nb_curatif']             = df['nb_curatif'].apply(to_int)
    df['temps_curatif_h']        = df['temp_curatif'].apply(to_float)
    df['ratio_curatif_pct']      = df['ratio_curatif_pct'].apply(to_float)
    df['nb_preventif']           = df['nb_preventif'].apply(to_int)
    df['temps_preventif_h']      = df['temp_preventif'].apply(to_float)
    df['ratio_preventif_pct']    = df['ratio_preventif_pct'].apply(to_float)

    # Calculer mois_nom standardisé et annee_mois
    df['mois_nom']   = df['mois_num'].apply(lambda x: MOIS_NOM.get(x, '') if x else None)
    df['annee_mois'] = df.apply(lambda r: make_annee_mois(r['annee'], r['mois_num']), axis=1)

    # Filtre qualité
    df = df.dropna(subset=['annee','mois_num','nb_ot_total'])
    df = df.drop_duplicates(subset=['annee','mois_num'])

    n_out = len(df)
    cols = ['annee','mois_num','mois_nom','annee_mois','nb_ot_total',
            'temps_total_h','nb_curatif','temps_curatif_h','ratio_curatif_pct',
            'nb_preventif','temps_preventif_h','ratio_preventif_pct']
    load_clean(engine, 'stg_clean_ratio', df, cols)
    log('stg_ratio_intervention', 'stg_clean_ratio', n_in, n_out)

# ═══════════════════════════════════════════════════════════════
#  TRANSFORM 2 — stg_taux_disponibilite
# ═══════════════════════════════════════════════════════════════

def transform_taux_dispo(engine):
    """
    Colonnes source : id, date_debut, date_fin, annee, mois, mois_libelle,
                      entite, num_ligne, code_ligne, description,
                      t_ouverture, t_arret, nb_arret, tbf, mtbf, mttr,
                      disponibilite_pct, created_at
    Supprimées      : id, mois (redondant), num_ligne, entite, created_at
    Filtre SG       : entite = 'SG'
    Normalisations  : décimaux FR → float, dates → DATE,
                      code_ligne UPPER, description capitalize,
                      mois_nom depuis mois_libelle, annee_mois calculé
    """
    df = read_stg(engine, 'stg_taux_disponibilite')
    n_in = len(df)

    # FILTRE SG uniquement
    df = df[df['entite'].str.strip().str.upper() == 'SG'].copy()

    # Convertir numériques
    df['annee']    = df['annee'].apply(to_int)
    df['mois_num'] = df['mois'].apply(to_int)
    df['t_ouverture_h']     = df['t_ouverture'].apply(to_float)
    df['t_arret_h']         = df['t_arret'].apply(to_float)
    df['nb_arrets']         = df['nb_arret'].apply(to_float)
    df['tbf_h']             = df['tbf'].apply(to_float)
    df['mtbf_h']            = df['mtbf'].apply(to_float)
    df['mttr_h']            = df['mttr'].apply(to_float)
    df['disponibilite_pct'] = df['disponibilite_pct'].apply(to_float)

    # Normaliser dates
    df['date_debut'] = df['date_debut'].apply(to_date)
    df['date_fin']   = df['date_fin'].apply(to_date)

    # Standardiser code_ligne et description
    df['code_ligne']  = df['code_ligne'].str.strip().str.upper()
    df['description'] = df['description'].str.strip().str.capitalize()

    # mois_nom depuis mois_libelle
    df['mois_nom'] = df['mois_libelle'].str.strip().str.capitalize()

    # annee_mois calculé
    df['annee_mois'] = df.apply(
        lambda r: make_annee_mois(r['annee'], r['mois_num']), axis=1)

    # Filtre qualité
    df = df.dropna(subset=['annee','mois_num','code_ligne','mtbf_h'])
    df = df[df['code_ligne'] != '']
    df = df.drop_duplicates(subset=['annee','mois_num','code_ligne'])

    n_out = len(df)
    cols = ['annee','mois_num','mois_nom','annee_mois','date_debut','date_fin',
            'code_ligne','description','t_ouverture_h','t_arret_h','nb_arrets',
            'tbf_h','mtbf_h','mttr_h','disponibilite_pct']
    load_clean(engine, 'stg_clean_taux_dispo', df, cols)
    log('stg_taux_disponibilite', 'stg_clean_taux_dispo', n_in, n_out)

# ═══════════════════════════════════════════════════════════════
#  TRANSFORM 3 — stg_cout_materiel
# ═══════════════════════════════════════════════════════════════

def transform_cout_materiel(engine):
    """
    Colonnes source : id, date_debut, date_fin, annee, mois, entite,
                      zone, type_intervention, cout_tnd, created_at
    Supprimées      : id, date_debut, date_fin, created_at
    Filtre SG       : entite = 'SG'
    Filtre qualité  : cout_tnd = 0 supprimé
    Normalisations  : mois → mois_num int, zone → ZONE_MAP,
                      type → TYPE_MAP (CURA/PREV/AUTRE),
                      cout_tnd → float, annee_mois calculé
    """
    df = read_stg(engine, 'stg_cout_materiel')
    n_in = len(df)

    # FILTRE SG uniquement
    df = df[df['entite'].str.strip().str.upper() == 'SG'].copy()

    # Convertir numériques
    df['annee']    = df['annee'].apply(to_int)
    df['mois_num'] = df['mois'].apply(to_int)
    df['cout_tnd'] = df['cout_tnd'].apply(to_float)

    # Normaliser zone
    df['zone'] = df['zone'].apply(
        lambda x: ZONE_MAP.get(str(x).strip().upper(), str(x).strip().upper())
        if x else None)

    # Normaliser type_intervention → code court
    df['type_intervention'] = df['type_intervention'].apply(
        lambda x: TYPE_MAP.get(str(x).strip().upper(), 'AUTRE') if x else 'AUTRE')

    # annee_mois calculé
    df['annee_mois'] = df.apply(
        lambda r: make_annee_mois(r['annee'], r['mois_num']), axis=1)

    # Filtre qualité : supprimer 0 TND et NULL
    df = df.dropna(subset=['annee','mois_num','zone','cout_tnd'])
    df = df[df['cout_tnd'] > 0]
    df = df[df['zone'].notna() & (df['zone'] != '')]
    df = df.drop_duplicates(subset=['annee','mois_num','zone','type_intervention'])

    n_out = len(df)
    cols = ['annee','mois_num','annee_mois','zone','type_intervention','cout_tnd']
    load_clean(engine, 'stg_clean_cout_materiel', df, cols)
    log('stg_cout_materiel', 'stg_clean_cout_materiel', n_in, n_out)

# ═══════════════════════════════════════════════════════════════
#  TRANSFORM 4 — stg_pieces_rechange_catalogue
# ═══════════════════════════════════════════════════════════════

def transform_prc_catalogue(engine):
    """
    Colonnes source : id, equipement, code_prc, code_prc_format,
                      designation, cout_tnd, created_at
    Supprimées      : id, code_prc (remplacé par code_prc_format), created_at
    Normalisations  : code_prc_format → code_prc standard PRC00000000
                      equipement → famille_equipement avec ffill()
                      designation → strip capitalize
                      cout_tnd → float
    """
    df = read_stg(engine, 'stg_pieces_rechange_catalogue')
    n_in = len(df)

    # Utiliser code_prc_format comme code canonique
    df['code_prc'] = df['code_prc_format'].fillna(df['code_prc'])
    df['code_prc'] = df['code_prc'].apply(
        lambda x: str(x).strip() if x and str(x).strip() not in ('','nan','None') else None)

    # ffill famille_equipement (cellules fusionnées Excel)
    df['famille_equipement'] = (df['equipement']
                                .replace('', None)
                                .replace('nan', None)
                                .ffill()
                                .str.strip()
                                .str.capitalize())

    # Normaliser designation
    df['designation'] = df['designation'].str.strip().str.capitalize()

    # Normaliser cout
    df['cout_unitaire_tnd'] = df['cout_tnd'].apply(to_float)

    # Filtre qualité
    df = df.dropna(subset=['code_prc'])
    df = df[df['code_prc'] != '']
    df = df.drop_duplicates(subset=['code_prc'])

    n_out = len(df)
    cols = ['code_prc','designation','famille_equipement','cout_unitaire_tnd']
    load_clean(engine, 'stg_clean_prc_catalogue', df, cols)
    log('stg_pieces_rechange_catalogue', 'stg_clean_prc_catalogue', n_in, n_out)

# ═══════════════════════════════════════════════════════════════
#  TRANSFORM 5 — stg_pieces_rechange_mouvements
# ═══════════════════════════════════════════════════════════════

def transform_prc_mouvements(engine):
    """
    Colonnes source : id, code_prc, created_at
    Note : cette table a très peu de colonnes dans ta base —
           on garde code_prc et created_at comme date_mvt
    Normalisations  : code_prc → strip, date depuis created_at
    """
    df = read_stg(engine, 'stg_pieces_rechange_mouvements')
    n_in = len(df)

    if df.empty:
        log('stg_pieces_rechange_mouvements', 'stg_clean_prc_mouvements', 0, 0)
        return

    # Normaliser code_prc
    df['code_prc'] = df['code_prc'].apply(
        lambda x: str(x).strip() if x and str(x).strip() not in ('','nan','None') else None)

    # Date depuis created_at
    df['date_mvt'] = df['created_at'].apply(to_date)
    df['annee_mois'] = df['date_mvt'].apply(
        lambda d: f"{d.year:04d}-{d.month:02d}" if d else None)

    # Filtre qualité
    df = df.dropna(subset=['code_prc'])
    df = df[df['code_prc'] != '']

    n_out = len(df)
    cols = ['code_prc','date_mvt','annee_mois']
    load_clean(engine, 'stg_clean_prc_mouvements', df, cols)
    log('stg_pieces_rechange_mouvements', 'stg_clean_prc_mouvements', n_in, n_out)

# ═══════════════════════════════════════════════════════════════
#  TRANSFORM 6 — stg_energie_eau
# ═══════════════════════════════════════════════════════════════

def transform_eau(engine):
    """
    Colonnes source : id, feuille, date, compteur_m3,
                      consommation_jour_m3, created_at
    Supprimées      : id, feuille, created_at
    Normalisations  : date → DATE ISO, float, annee/mois_num/annee_mois calculés
    Filtre qualité  : date NULL supprimé, doublons sur date supprimés
    """
    df = read_stg(engine, 'stg_energie_eau')
    n_in = len(df)

    # Normaliser date
    df['date_releve'] = df['date'].apply(to_date)

    # Normaliser numériques
    df['compteur_m3']   = df['compteur_m3'].apply(to_float)
    df['conso_jour_m3'] = df['consommation_jour_m3'].apply(to_float)

    # Calculer annee, mois_num, annee_mois
    df['annee']      = df['date_releve'].apply(lambda d: d.year  if d else None)
    df['mois_num']   = df['date_releve'].apply(lambda d: d.month if d else None)
    df['annee_mois'] = df['date_releve'].apply(
        lambda d: f"{d.year:04d}-{d.month:02d}" if d else None)

    # Filtre qualité
    df = df.dropna(subset=['date_releve','annee','mois_num'])
    df = df.drop_duplicates(subset=['date_releve'], keep='first')
    df = df.sort_values('date_releve')

    n_out = len(df)
    cols = ['date_releve','annee_mois','annee','mois_num',
            'compteur_m3','conso_jour_m3']
    load_clean(engine, 'stg_clean_eau', df, cols)
    log('stg_energie_eau', 'stg_clean_eau', n_in, n_out)

# ═══════════════════════════════════════════════════════════════
#  TRANSFORM 7 — stg_energie_photovoltaique
# ═══════════════════════════════════════════════════════════════

def transform_production_pv(engine):
    """
    Colonnes source : id, date, mois, puissance_installee_kwp,
                      production_journaliere_kwh, production_cumulee_kwh,
                      heures_equivalentes_h, created_at
    Supprimées      : id, mois (redondant), created_at
    Normalisations  : date → DATE ISO, float, annee/mois_num/annee_mois calculés
                      ligne corrompue kwp=100 supprimée (doit être 322)
                      production NULL avant 24/09/2025 → 0.0
    """
    df = read_stg(engine, 'stg_energie_photovoltaique')
    n_in = len(df)

    # Normaliser date
    df['date_releve'] = df['date'].apply(to_date)

    # Normaliser numériques
    df['puissance_installee_kwp']    = df['puissance_installee_kwp'].apply(to_float)
    df['production_journaliere_kwh'] = df['production_journaliere_kwh'].apply(to_float)
    df['production_cumulee_kwh']     = df['production_cumulee_kwh'].apply(to_float)
    df['heures_equivalentes_h']      = df['heures_equivalentes_h'].apply(to_float)

    # Supprimer ligne corrompue kwp=100 (valeur correcte = 322)
    df = df[df['puissance_installee_kwp'].isna() |
            (df['puissance_installee_kwp'] == 322.0)].copy()

    # production NULL avant mise en service → 0.0
    MISE_EN_SERVICE = pd.Timestamp('2025-09-24').date()
    df['production_journaliere_kwh'] = df.apply(
        lambda r: 0.0
        if r['date_releve'] and r['date_releve'] < MISE_EN_SERVICE
        else r['production_journaliere_kwh'],
        axis=1
    )

    # Calculer annee, mois_num, annee_mois
    df['annee']      = df['date_releve'].apply(lambda d: d.year  if d else None)
    df['mois_num']   = df['date_releve'].apply(lambda d: d.month if d else None)
    df['annee_mois'] = df['date_releve'].apply(
        lambda d: f"{d.year:04d}-{d.month:02d}" if d else None)

    # Filtre qualité
    df = df.dropna(subset=['date_releve','annee','mois_num'])
    df = df.drop_duplicates(subset=['date_releve'], keep='first')
    df = df.sort_values('date_releve')

    n_out = len(df)
    cols = ['date_releve','annee_mois','annee','mois_num',
            'puissance_installee_kwp','production_journaliere_kwh',
            'production_cumulee_kwh','heures_equivalentes_h']
    load_clean(engine, 'stg_clean_production_pv', df, cols)
    log('stg_energie_photovoltaique', 'stg_clean_production_pv', n_in, n_out)

# ═══════════════════════════════════════════════════════════════
#  TRANSFORM 8 — stg_situation_mensuelle
# ═══════════════════════════════════════════════════════════════

def transform_situation(engine):
    """
    Colonnes source : id, annee, mois, mois_num, entite,
                      ot_lance_prev, ot_lance_cura, ot_lance_autre,
                      ot_honore_prev, ot_honore_cura, ot_honore_autre,
                      pct_real_prev, pct_real_cura, pct_real_autre, created_at
    Supprimées      : id, mois, ot_lance_autre, ot_honore_autre,
                      pct_real_autre (toujours 0), created_at, entite
    Filtre SG       : entite = 'SG'
    Normalisations  : int pour OT, float pour pct, annee_mois calculé
    Agrégation      : SUM par mois (toutes lignes type_travaux → 1 ligne/mois)
    """
    df = read_stg(engine, 'stg_situation_mensuelle')
    n_in = len(df)

    # FILTRE SG uniquement
    df = df[df['entite'].str.strip().str.upper() == 'SG'].copy()

    # Convertir numériques
    df['annee']    = df['annee'].apply(to_int)
    df['mois_num'] = df['mois_num'].apply(to_int)
    for col in ['ot_lance_prev','ot_lance_cura',
                'ot_honore_prev','ot_honore_cura']:
        df[col] = df[col].apply(to_int)
    for col in ['pct_real_prev','pct_real_cura']:
        df[col] = df[col].apply(to_float)

    # Agréger par mois (somme de toutes les lignes type_travaux)
    df_agg = df.groupby(['annee','mois_num'], as_index=False).agg(
        ot_lance_prev  = ('ot_lance_prev',  'sum'),
        ot_lance_cura  = ('ot_lance_cura',  'sum'),
        ot_honore_prev = ('ot_honore_prev', 'sum'),
        ot_honore_cura = ('ot_honore_cura', 'sum'),
    )

    # Recalculer pct réalisation
    df_agg['pct_prev'] = (
        df_agg['ot_honore_prev'] /
        df_agg['ot_lance_prev'].replace(0, np.nan) * 100
    ).round(2)
    df_agg['pct_cura'] = (
        df_agg['ot_honore_cura'] /
        df_agg['ot_lance_cura'].replace(0, np.nan) * 100
    ).round(2)

    # annee_mois calculé
    df_agg['annee_mois'] = df_agg.apply(
        lambda r: make_annee_mois(r['annee'], r['mois_num']), axis=1)

    df_agg = df_agg.dropna(subset=['annee','mois_num'])
    df_agg = df_agg.drop_duplicates(subset=['annee','mois_num'])

    n_out = len(df_agg)
    cols = ['annee','mois_num','annee_mois',
            'ot_lance_prev','ot_lance_cura',
            'ot_honore_prev','ot_honore_cura',
            'pct_prev','pct_cura']
    load_clean(engine, 'stg_clean_situation', df_agg, cols)
    log('stg_situation_mensuelle', 'stg_clean_situation', n_in, n_out)

# ═══════════════════════════════════════════════════════════════
#  TRANSFORM 9 — consommation_electricite (temps réel app web)
# ═══════════════════════════════════════════════════════════════

def transform_electricite(engine):
    """
    Colonnes source : id, date_releve, phase1, phase2, phase3,
                      consommation_jour, cout_total,
                      photo_phase1, photo_phase2, photo_phase3
    Supprimées      : id, photo_phase1/2/3 (photos binaires inutiles)
    Normalisations  : date_releve déjà DATE, annee/mois_num/annee_mois calculés
                      renommage des colonnes pour cohérence
    """
    df = read_stg(engine, 'consommation_electricite')
    n_in = len(df)

    if df.empty:
        log('consommation_electricite', 'stg_clean_electricite', 0, 0)
        return

    # Supprimer colonnes photos inutiles
    drop_cols = [c for c in ['id','photo_phase1','photo_phase2','photo_phase3']
                 if c in df.columns]
    df = df.drop(columns=drop_cols)

    # Normaliser date
    df['date_releve'] = pd.to_datetime(df['date_releve'], errors='coerce').dt.date

    # Renommer pour cohérence
    df = df.rename(columns={
        'phase1':            'phase1_kwh',
        'phase2':            'phase2_kwh',
        'phase3':            'phase3_kwh',
        'consommation_jour': 'conso_jour_kwh',
        'cout_total':        'cout_total_tnd',
    })

    # Calculer annee, mois_num, annee_mois
    df['annee']      = df['date_releve'].apply(lambda d: d.year  if d else None)
    df['mois_num']   = df['date_releve'].apply(lambda d: d.month if d else None)
    df['annee_mois'] = df['date_releve'].apply(
        lambda d: f"{d.year:04d}-{d.month:02d}" if d else None)

    # Filtre qualité
    df = df.dropna(subset=['date_releve','annee','mois_num'])
    df = df.drop_duplicates(subset=['date_releve'], keep='first')
    df = df.sort_values('date_releve')

    n_out = len(df)
    cols = ['date_releve','annee_mois','annee','mois_num',
            'phase1_kwh','phase2_kwh','phase3_kwh',
            'conso_jour_kwh','cout_total_tnd']
    load_clean(engine, 'stg_clean_electricite', df, cols)
    log('consommation_electricite', 'stg_clean_electricite', n_in, n_out)

# ═══════════════════════════════════════════════════════════════
#  RAPPORT QUALITÉ
# ═══════════════════════════════════════════════════════════════

def quality_report(engine):
    checks = {
        'stg_clean_ratio':         ('annee','mois_num'),
        'stg_clean_taux_dispo':    ('annee','mois_num','code_ligne'),
        'stg_clean_cout_materiel': ('annee','mois_num','zone'),
        'stg_clean_prc_catalogue': ('code_prc',),
        'stg_clean_prc_mouvements':('code_prc',),
        'stg_clean_eau':           ('date_releve',),
        'stg_clean_production_pv': ('date_releve',),
        'stg_clean_situation':     ('annee','mois_num'),
        'stg_clean_electricite':   ('date_releve',),
    }
    print(f"\n  {'Table':<35} {'Lignes':>8}  Qualité")
    print("  " + "-" * 60)
    with engine.connect() as conn:
        for tbl, key_cols in checks.items():
            try:
                n = conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar()
                nulls = []
                for col in key_cols:
                    nc = conn.execute(text(
                        f"SELECT COUNT(*) FROM {tbl} WHERE {col} IS NULL"
                    )).scalar()
                    if nc > 0:
                        nulls.append(f"{col}={nc} NULL")
                info = ', '.join(nulls) if nulls else 'OK'
                icon = "✓" if not nulls and n > 0 else ("⚠" if n > 0 else "✗")
                print(f"  {icon}  {tbl:<33} {n:>8}  {info}")
            except Exception as e:
                print(f"  ✗  {tbl:<33} {'N/A':>8}  {str(e)[:30]}")

# ═══════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default=DEFAULTS['host'])
    parser.add_argument('--port', default=DEFAULTS['port'], type=int)
    parser.add_argument('--db',   default=DEFAULTS['db'])
    parser.add_argument('--user', default=DEFAULTS['user'])
    parser.add_argument('--pwd',  default=DEFAULTS['pwd'])
    args = parser.parse_args()

    print("=" * 65)
    print("  TRANSFORM — Nettoyage + Normalisation Staging")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Base : {args.db} @ {args.host}:{args.port}")
    print("=" * 65)

    engine = get_engine(args)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("\n  ✓  Connexion réussie")
    except Exception as e:
        print(f"\n  ✗  {e}")
        sys.exit(1)

    # Créer tables clean
    print("\n  Création des tables stg_clean_* ...")
    with engine.begin() as conn:
        for stmt in DDL_CLEAN.split(';'):
            stmt = stmt.strip()
            if stmt:
                try:
                    conn.execute(text(stmt))
                except Exception as e:
                    print(f"    DDL err: {str(e)[:80]}")
    print("  ✓  9 tables stg_clean_* créées\n")

    # Lancer transformations
    print(f"  {'Source':<35} {'Avant':>6}   {'Après':>6}  Supprimées")
    print("  " + "-" * 65)

    transforms = [
        transform_ratio,
        transform_taux_dispo,
        transform_cout_materiel,
        transform_prc_catalogue,
        transform_prc_mouvements,
        transform_eau,
        transform_production_pv,
        transform_situation,
        transform_electricite,
    ]

    for fn in transforms:
        try:
            fn(engine)
        except Exception as e:
            print(f"  ✗  {fn.__name__:<33}   ERREUR : {str(e)[:55]}")

    # Rapport qualité
    print("\n" + "=" * 65)
    print("  RAPPORT QUALITÉ — tables stg_clean_*")
    print("=" * 65)
    quality_report(engine)

    print(f"""
  Transformations appliquées :
  ─────────────────────────────────────────────────────────────
  stg_clean_ratio          ← décimaux FR, mois_nom standard, annee_mois
  stg_clean_taux_dispo     ← FILTRE SG, dates ISO, UPPER code_ligne
  stg_clean_cout_materiel  ← FILTRE SG, 0 TND supprimés, CURA/PREV/AUTRE
  stg_clean_prc_catalogue  ← ffill famille, code_prc_format, capitalize
  stg_clean_prc_mouvements ← code_prc propre, date depuis created_at
  stg_clean_eau            ← drop feuille/id, date ISO, annee_mois
  stg_clean_production_pv  ← drop id/mois/created_at, kwp=100 supprimé
  stg_clean_situation      ← FILTRE SG, agrégé par mois, pct recalculé
  stg_clean_electricite    ← drop photos, date ISO, colonnes renommées
  ─────────────────────────────────────────────────────────────
  Prochaine étape :
    python transform_load_dw.py --pwd ton_mdp
    """)
    print("=" * 65)
    print(f"  Terminé : {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 65)

if __name__ == "__main__":
    main()
