#!/usr/bin/env python3
"""
_paths.py — Single source of truth for every directory used by the 5-database
Intensive Care Medicine pipeline (scripts 01-16).

No absolute path from the original analysis workstation is required. Each
directory is resolved in the following order:

  1. the environment variable named in the second column of the table below;
  2. otherwise a default path relative to the repository root.

Environment variable      Default (relative to repo root)   Contents
------------------------  --------------------------------  -------------------------------
MIMIC_IV_DIR              data/mimiciv-3.1                  MIMIC-IV v3.1 hosp/icu CSVs
EICU_CRD_DIR              data/eicu-crd-2.0                 eICU-CRD v2.0 *.csv.gz tables
NWICU_DIR                 data/nwicu-0.1.0                  NWICU v0.1.0 tables
SICDB_DIR                 data/sicdb-1.0.8                  SICdb v1.0.8 parquet/csv tables
HIRID_DIR                 data/hirid-1.1.1                  HiRID v1.1.1 parquet tables
MIMIC_NOTE_DIR            data/mimic-iv-note-2.2/note       MIMIC-IV-Note radiology reports
HIDDEN_FLUID_DIR          data/precomputed/hidden_fluid     Pre-extracted hidden-fluid dataset
CVP_BOLUS_DIR             data/precomputed/cvp_bolus        Pre-extracted CVP / bolus dataset
WORK_DIR                  work                              Intermediate pickles & caches
RESULTS_DIR               results                           Aggregate tables (committed)
TABLE_DIR                 $RESULTS_DIR/tables               CSV display items & ESM tables
FIGURE_DIR                figures                           Publication-grade figures
MANUSCRIPT_DIR            manuscript                        Generated .docx / .xlsx packages

`config/paths.example.env` documents the same variables for copy-paste use:

    cp config/paths.example.env config/paths.env
    # edit, then:
    set -a; source config/paths.env; set +a
"""
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _dir(env_var, default):
    """Resolve a directory from an environment variable or a repo-relative default."""
    raw = os.environ.get(env_var)
    path = Path(raw).expanduser() if raw else REPO_ROOT / default
    if not path.is_absolute():
        path = REPO_ROOT / path
    return path.resolve()


# ---------------------------------------------------------------------------
# Raw credentialed PhysioNet databases (never committed to version control)
# ---------------------------------------------------------------------------
MIMIC_IV_DIR = _dir("MIMIC_IV_DIR", "data/mimiciv-3.1")
EICU_CRD_DIR = _dir("EICU_CRD_DIR", "data/eicu-crd-2.0")
NWICU_DIR = _dir("NWICU_DIR", "data/nwicu-0.1.0")
SICDB_DIR = _dir("SICDB_DIR", "data/sicdb-1.0.8")
HIRID_DIR = _dir("HIRID_DIR", "data/hirid-1.1.1")
MIMIC_NOTE_DIR = _dir("MIMIC_NOTE_DIR", "data/mimic-iv-note-2.2/note")

# ---------------------------------------------------------------------------
# Pre-extracted intermediate inputs required by script 01
# ---------------------------------------------------------------------------
HIDDEN_FLUID_DIR = _dir("HIDDEN_FLUID_DIR", "data/precomputed/hidden_fluid")
CVP_BOLUS_DIR = _dir("CVP_BOLUS_DIR", "data/precomputed/cvp_bolus")

# ---------------------------------------------------------------------------
# Workspace and outputs
# ---------------------------------------------------------------------------
WORK_DIR = _dir("WORK_DIR", "work")
RESULTS_DIR = _dir("RESULTS_DIR", "results")
TABLE_DIR = RESULTS_DIR / "tables"
FIGURE_DIR = _dir("FIGURE_DIR", "figures")
MANUSCRIPT_DIR = _dir("MANUSCRIPT_DIR", "manuscript")

# Output directories are always required; raw input directories are not created.
for _out in (WORK_DIR, RESULTS_DIR, TABLE_DIR, FIGURE_DIR, MANUSCRIPT_DIR):
    _out.mkdir(parents=True, exist_ok=True)
