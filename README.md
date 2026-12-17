# Dynamic Volume Subphenotypes & Active Decongestion HTE (5-Database Transatlantic Study)

> **Official Reproducible Code & Aggregate Results Repository** for the *Intensive Care Medicine* Original Article:
> **"Dynamic volume subphenotypes and heterogeneity of response to active decongestion in critically ill patients: a multicenter validation study"**
> *(Target Journal: Intensive Care Medicine | Analytic N = 194,044 across 5 Databases & 3 Countries | TRIPOD+AI & STROBE Compliant | MIT License)*
> *(中文文档请参见 [README_zh.md](README_zh.md))*

## Overview

Non-stratified randomized trials of intravenous fluid restriction in critical illness (e.g., CLASSIC, CLOVERS) have yielded neutral mortality results, while selective, non-random monitoring of central venous pressure (CVP) and natriuretic peptides prevents conventional complete-case clustering from operating at bedside scale.

Using an **exact marginalized expectation-maximization Gaussian mixture model (EM-GMM)** across 10 routine electronic health record (EHR) indicators spanning five physiological domains, we derived four reproducible dynamic volume subphenotypes in **MIMIC-IV v3.1** and projected fixed parameters **zero-refit** across four independent North American and European databases (**eICU-CRD v2.0**, **NWICU v0.1.0**, **SICdb v1.0.8**, and **HiRID v1.1.1**; total **N = 194,044**, Landmark-24 h **N = 111,512**).

### Key Findings

1. **Transatlantic Zero-Refit Reproducibility**: Four subphenotypes (**S0 Normovolemic**, **S1 High-Output/Decongesting**, **S2 Vasodilated/Hemodiluted**, **S3 Congested-Cardiorenal/Hypoperfused**) replicated zero-refit across North America and Europe (centroid cosine similarity `0.934–0.988` in complete 10-indicator cohorts; `0.945–0.993` for S0/S2/S3 in NWICU despite structural absence of CVP, urine output, and net fluid balance).
2. **Consistent Mortality & Organ Congestion Stratification**: Across all five databases, **S3** carried the highest adjusted mortality (**DerSimonian-Laird pooled adjusted OR 2.20 [95% CI 1.54–3.15], P < 0.0001**), converging with radiographic pulmonary edema (`41.2%` vs `23.5%` in MIMIC-IV), 7-day KDIGO AKI (`59.1%` vs `21.1%`), `17.7`-fold higher CRRT requirement (`16.9%` vs `1.0%` in SICdb), and elevated invasive PAPD (`20.9` vs `17.6 mmHg`).
3. **Universal Day-2 Prognostic Checkpoint (N = 111,512)**: Persistent versus Early-Resolved S3 at 48 h doubled adjusted mortality in every cohort (**5-DB pooled OR 2.07 [95% CI 1.70–2.50], P < 0.0001**; Day-2 category-free NRI `+0.244` to `+0.431`).
4. **Transatlantic Causal Overlap-Weighted Active Decongestion HTE**: Under exact covariate balance (all post-weighting SMD = 0.000) across four fluid-balance databases, active decongestion (`< −0.5 L/day`) conferred a **2.91-fold greater pooled causal absolute survival benefit in S3** (**−8.51% [95% CI −13.31% to −3.71%], P = 0.0005, NNT 12**) than in **S0** (**−2.92% [−5.77% to −0.08%], P = 0.044, NNT 34**), whereas clean crystalloid bolus responsiveness (N = 11,570) was blunted in S2 (`OR 0.63`) and S3 (`OR 0.72`).

## Transatlantic Cohort Summary

| Database (Country) | Role | Analytic N | Landmark-24 h N | Indicators (CVP %) | S3 vs S0 Adj. OR (95% CI) | Persistent vs Resolved S3 OR (95% CI) | OW Decongestion ARD: S3 vs S0 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **MIMIC-IV v3.1** (USA) | Derivation | 50,255 | 29,956 | 10/10 (25.6%) | 2.24 (2.05–2.44) | 2.21 (1.97–2.49) | −13.22% (NNT 8) vs −5.53% (NNT 18) |
| **eICU-CRD v2.0** (USA, 206 Hosp.) | External | 95,412 | 53,874 | 10/10 (16.9%) | 1.83 (1.63–2.04) | 1.57 (1.43–1.73) | −3.83% (NNT 26) vs −1.81% (NNT 55) |
| **NWICU v0.1.0** (USA) | External (7/10 stress test) | 17,190 | 9,916 | 7/10 (0.0%) | 4.48 (3.89–5.16) | 2.03 (1.63–2.54) | N/A (no fluid balance) |
| **SICdb v1.0.8** (Austria) | External | 14,725 | 9,044 | 10/10 (47.0%) | 2.24 (1.85–2.70) | 2.35 (1.88–2.94) | −6.74% (NNT 15) vs +2.67% |
| **HiRID v1.1.1** (Switzerland) | External | 16,462 | 8,722 | 10/10 (62.6%) | 1.26 (1.07–1.47) | 2.39 (1.89–3.04) | −9.89% (NNT 10) vs −5.55% (NNT 18) |
| **Pooled Random-Effects** | **5 DBs, 3 Countries** | **194,044** | **111,512** | **Zero-Refit** | **2.20 (1.54–3.15)** | **2.07 (1.70–2.50)** | **−8.51% (NNT 12) vs −2.92% (NNT 34)** |

## Repository Structure

```text
github_repo_icm_5db_dynamic_volume_subphenotypes/
├── README.md                                  # Primary English documentation
├── README_zh.md                               # Formal academic Chinese documentation
├── LICENSE                                    # MIT License
├── CITATION.cff                               # Machine-readable citation file
├── .gitignore                                 # Excludes raw PhysioNet files & binary caches
├── requirements.txt                           # Python package requirements
├── environment.yml                            # Conda reproducible environment
├── run_pipeline.sh                            # End-to-end pipeline launcher (--stage extract|analysis|figures|manuscript|all)
├── config/
│   └── paths.example.env                      # Environment-variable template for local data paths
├── docs/
│   └── DATA_DICTIONARY.md                     # 10-indicator harmonization & EU/US unit conversions
├── models/
│   └── mimic_derivation_centroids_z.json      # Fixed MIMIC-IV K=4 derivation centroids & external cosine alignment
├── scripts/                                   # Complete 01-16 reproducible pipeline
│   ├── _paths.py                              # Single source of truth for every input/output directory (env-var driven)
│   ├── 01_extract_mimic_full.py               # MIMIC-IV v3.1 cohort & Day-1/Day-2/bolus/outcome extraction
│   ├── 02_extract_eicu_full.py                # eICU-CRD v2.0 cohort & Day-1/Day-2/APACHE/outcome extraction
│   ├── 03_run_full_dualdb_analysis.py         # Exact marginalized EM-GMM derivation, eICU zero-refit, trajectories, HTE, boluses
│   ├── 04_generate_figures_and_tables.py      # Initial dual-database figures & audit tables
│   ├── 05_build_critical_care_manuscript.py   # Early Critical Care draft generator
│   ├── 06_generate_cc_figures_and_ga.py       # Critical Care figures & graphical abstract
│   ├── 07_build_full_cc_submission_package.py # Critical Care complete submission package
│   ├── 08_run_comprehensive_sensitivity_analyses.py # 10-battery sensitivity suite (LOFO, OW, E-values, cross-ICU, Landmark-72h)
│   ├── 09_generate_top_journal_figures.py     # Top-journal dual-DB multi-panel 300 DPI figures (incl. Fig. 4 & Figs. E1-E4)
│   ├── 10_sync_full_submission_v2.py          # Synchronized dual-DB submission v2
│   ├── 11_build_chinese_manuscript.py         # Dual-DB formal Chinese manuscript
│   ├── 12_build_icm_submission_package.py     # Dual-DB Intensive Care Medicine submission package
│   ├── 13_audit_three_new_icu_dbs.py          # NWICU v0.1.0, SICdb v1.0.8 & HiRID v1.1.1 extraction & zero-refit audit
│   ├── 14_run_5db_master_analysis.py          # Confounder-enriched 5-DB master analysis & DerSimonian-Laird meta-analyses
│   ├── 15_generate_5db_icm_figures.py         # Publication-grade 300 DPI 5-DB ICM main figures (Figs. 1-3)
│   └── 16_build_icm_5db_submission_package.py # Final 5-DB ICM English/Chinese manuscripts, Cover Letter, ESM & compliance audit
├── results/                                   # Aggregate deidentified JSON & CSV outputs (zero patient-level data)
│   ├── master_5db_results.json
│   ├── master_results.json
│   ├── sensitivity_results.json
│   └── tables/
└── figures/                                   # High-resolution 300 DPI main (Fig1-4) and ESM (FigS1-4) figures
```

`manuscript/` (generated Cover Letters, ESM and .xlsx audit tables) and `work/` (intermediate pickles) are created at run time and are git-ignored.

## Quick Start & Reproducibility

### 1. Environment Setup

```bash
conda env create -f environment.yml
conda activate icm-volume-subphenotypes
# Or via pip:
pip install -r requirements.txt
```

### 2. PhysioNet Credentialed Data Access

No patient-level records are included in this repository. Researchers must obtain credentialed access via PhysioNet for:
- **MIMIC-IV v3.1** (`doi:10.1038/s41597-022-01899-x`)
- **eICU-CRD v2.0** (`doi:10.1038/sdata.2018.178`)
- **NWICU v0.1.0** (`doi:10.13026/a43x-6g36`)
- **SICdb v1.0.8** (`doi:10.1007/s00134-023-07046-3`)
- **HiRID v1.1.1** (`doi:10.1038/s41591-020-0789-4`)

Every file location is resolved by `scripts/_paths.py` from environment variables, with repository-relative defaults, so **no source file has to be edited** before running. Copy the template, point it at your datasets, and export it:

```bash
cp config/paths.example.env config/paths.env
# edit the five PhysioNet paths (and the two pre-extracted input directories)
set -a; source config/paths.env; set +a
```

| Variable | Default | Used by | Contents |
| :--- | :--- | :--- | :--- |
| `MIMIC_IV_DIR` | `data/mimiciv-3.1` | 01 | MIMIC-IV v3.1 `hosp/` and `icu/` tables |
| `EICU_CRD_DIR` | `data/eicu-crd-2.0` | 02 | eICU-CRD v2.0 `.csv.gz` tables |
| `NWICU_DIR` | `data/nwicu-0.1.0` | 13 | NWICU v0.1.0 tables |
| `SICDB_DIR` | `data/sicdb-1.0.8` | 13, 14 | SICdb v1.0.8 tables |
| `HIRID_DIR` | `data/hirid-1.1.1` | 13, 14 | HiRID v1.1.1 parquet tables |
| `MIMIC_NOTE_DIR` | `data/mimic-iv-note-2.2/note` | 01 | MIMIC-IV-Note radiology reports |
| `HIDDEN_FLUID_DIR` | `data/precomputed/hidden_fluid` | 01 | Pre-extracted hidden-fluid dataset (`analysis_dataset.csv`) |
| `CVP_BOLUS_DIR` | `data/precomputed/cvp_bolus` | 01 | Pre-extracted CVP / bolus / vasopressor / MAP-height tables |
| `WORK_DIR` | `work` | 01–15 | Intermediate pickles and caches |
| `RESULTS_DIR` | `results` | 03–16 | Aggregate JSON results (`results/tables` for CSVs) |
| `FIGURE_DIR` | `figures` | 04, 06, 09, 15, 16 | 300 DPI PNG/PDF/TIFF figures |
| `MANUSCRIPT_DIR` | `manuscript` | 05, 07, 10, 11, 12, 16 | Generated .docx submission documents and .xlsx audit tables |

Two of the inputs are **pre-extracted intermediates** rather than raw PhysioNet tables: script 01 reads `HIDDEN_FLUID_DIR/analysis_dataset.csv` and the four CVP/bolus workbooks in `CVP_BOLUS_DIR` (produced by the companion hidden-fluid extraction pipeline), then pulls the raw MIMIC-IV and MIMIC-IV-Note tables itself. See [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) for cross-database unit harmonization rules.

### 3. Running the Five-Database ICM Pipeline

```bash
# Run the complete 5-database ICM workflow
bash run_pipeline.sh --stage all

# Or run individual stages:
bash run_pipeline.sh --stage extract     # Scripts 01, 02, 13
bash run_pipeline.sh --stage analysis    # Scripts 03, 08, 14
bash run_pipeline.sh --stage figures     # Scripts 09, 15
bash run_pipeline.sh --stage manuscript  # Script 16 (includes automated ICM word-count & tone checks)
```

## Reproducibility and Reporting Standards

- Reported in strict accordance with **TRIPOD+AI** (Collins et al., *BMJ* 2024), **STROBE**, and the **PATH Statement** (Kent et al., *Ann Intern Med* 2020).
- All random seeds are fixed for deterministic EM-GMM initialization, bootstrap ARI resampling, and overlap-weighting variance estimation.
- Zero patient-level data, protected health information (PHI), or raw PhysioNet tables are committed to version control.
- The statistics are self-contained: the marginalized EM-GMM, overlap weighting, E-values and DerSimonian–Laird meta-analysis are implemented directly on `numpy`/`pandas`, so no `scipy`, `scikit-learn` or `statsmodels` is required.
- Verified end-to-end on the committed `results/` tree: script `15` regenerates Figs. 1–3 from `results/*.json` and `results/tables/`, and script `16` rebuilds all four ICM documents with identical compliance counts (abstract 240 words, main text 2,786 words, 33 references, 5 display items).

## License

This codebase is released under the [MIT License](LICENSE).
