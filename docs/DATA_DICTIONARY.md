# Transatlantic 10-Indicator Harmonization & Unit Conversion Dictionary

All 10 physiological indicators were extracted separately for **Day 1 (0–24 h)** and **Day 2 (24–48 h)**, winsorized at the 1st/99th percentiles, log1p-transformed where right-skewed (`Natriuretic_Peptide`, `Lactate`, `Creatinine`, `BUN_Cr_Ratio`), and z-standardized within each cohort for assay alignment. Day-2 features were standardized strictly using Day-1 cohort location and scale parameters.

| # | Domain | Harmonized Indicator | Canonical Unit | MIMIC-IV v3.1 (USA) | eICU-CRD v2.0 (USA) | NWICU v0.1.0 (USA) | SICdb v1.0.8 (Austria) | HiRID v1.1.1 (Switzerland) |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Central Filling Pressure | `CVP` (median) | mmHg | `chartevents` (25.6%) | `vitalPeriodic` (16.9%) | **Structurally absent (0.0%)** | Signal CVP (47.0%) | `vm5` (62.6%) |
| 2 | Atrial Stretch | `Natriuretic_Peptide` (max) | pg/mL | NT-proBNP | BNP | NT-proBNP | NT-proBNP | NT-proBNP |
| 3 | Systemic Perfusion | `MAP` (median) | mmHg | Arterial/NIBP MAP | Invasive/NIBP MAP | Charted MAP | Signal MAP | Arterial MAP |
| 4 | Tissue Hypoperfusion | `Lactate` (max) | mmol/L | Arterial/venous lactate | Lab lactate | Lab lactate | Lab lactate | `vm136` lactate |
| 5 | Renal Filtration | `Creatinine` (max) | mg/dL | Serum creatinine | Serum creatinine | Serum creatinine | `umol/L / 88.4` | `umol/L / 88.4` |
| 6 | Cardiorenal Congestion | `BUN_Cr_Ratio` | ratio | `BUN / Creatinine` | `BUN / Creatinine` | `BUN / Creatinine` | `(Urea [mg/dL] / 2.1428) / Cr` | `(Urea [mmol/L] * 2.801) / Cr` |
| 7 | Hemodilution | `Hematocrit` (min) | % | Lab hematocrit | Lab hematocrit | Lab hematocrit | Lab hematocrit | `Hemoglobin [g/L] * 0.3` |
| 8 | Capillary Leak | `Albumin` (min) | g/dL | Serum albumin | Serum albumin | Serum albumin | `g/L / 10.0` | `g/L / 10.0` |
| 9 | Renal Output | `Urine_Output` (24-h) | mL/kg/h | `outputevents` | `intakeOutput` | **Structurally absent (0.0%)** | 24-h urine output | `30005110` reset-safe increments |
| 10 | Volume Load | `Net_Fluid_Balance` (24-h) | mL/kg | Intake − Output | Intake − Output | **Structurally absent (0.0%)** | Intake − Output | `30005010` − `30005110` |

## Harmonized Confounder Sets for Multivariable Adjustment & Overlap Weighting

- **MIMIC-IV**: Age, sex, ICU unit type, heart failure, chronic kidney disease (CKD), chronic liver disease, sepsis, shock, Day-1 vasopressors, Day-1 invasive mechanical ventilation (IMV).
- **eICU-CRD**: Age, sex, cardiac ICU, sepsis, APACHE IV, Day-1 vasopressors, Day-1 IMV (with hospital-clustered robust standard errors across 206 hospitals).
- **NWICU**: Age, sex, sepsis, heart failure, CKD.
- **SICdb**: Age, sex, sepsis, SAPS-3, Day-1 vasopressors (`62.3%`).
- **HiRID**: Age, sex, Day-1 vasopressors (`45.2%`), Day-1 IMV (`64.8%`, `vm62` from `merged_stage`).
