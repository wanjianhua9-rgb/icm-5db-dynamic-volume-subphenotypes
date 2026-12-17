#!/usr/bin/env bash
set -euo pipefail

STAGE="all"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --stage)
      STAGE="$2"
      shift 2
      ;;
    *)
      echo "Usage: bash run_pipeline.sh [--stage extract|analysis|figures|manuscript|all]"
      exit 1
      ;;
  esac
done

run_extract() {
  echo "[Stage 1/4] Extracting cohorts across 5 North American & European databases..."
  python3 scripts/01_extract_mimic_full.py
  python3 scripts/02_extract_eicu_full.py
  python3 scripts/13_audit_three_new_icu_dbs.py
}

run_analysis() {
  echo "[Stage 2/4] Running EM-GMM derivation, 10-battery sensitivity suite, and 5-DB meta-analysis..."
  python3 scripts/03_run_full_dualdb_analysis.py
  python3 scripts/08_run_comprehensive_sensitivity_analyses.py
  python3 scripts/14_run_5db_master_analysis.py
}

run_figures() {
  echo "[Stage 3/4] Generating publication-grade 300 DPI ICM figures (Figs. 1-4 & ESM Figs. E1-E4)..."
  python3 scripts/09_generate_top_journal_figures.py
  python3 scripts/15_generate_5db_icm_figures.py
}

run_manuscript() {
  echo "[Stage 4/4] Building 5-DB ICM English/Chinese manuscripts, Cover Letter, and ESM with compliance checks..."
  python3 scripts/16_build_icm_5db_submission_package.py
}

case "$STAGE" in
  extract)    run_extract ;;
  analysis)   run_analysis ;;
  figures)    run_figures ;;
  manuscript) run_manuscript ;;
  all)
    run_extract
    run_analysis
    run_figures
    run_manuscript
    ;;
  *)
    echo "Unknown stage: $STAGE. Valid options: extract, analysis, figures, manuscript, all."
    exit 1
    ;;
esac

echo "Pipeline stage '$STAGE' completed successfully."
