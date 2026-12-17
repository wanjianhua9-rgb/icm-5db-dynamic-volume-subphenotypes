#!/usr/bin/env python3
"""
Rapid Zero-Refit External Audit of 3 Newly Added Critical Care Databases:
  1. NWICU v0.1.0 (Northwestern Medicine, Chicago, IL, USA)
  2. SICdb v1.0.8 (Salzburg University Hospital, Austria)
  3. HiRID v1.1.1 (Bern University Hospital, Switzerland)

Projects the EXACT fixed MIMIC-IV v3.1 derivation EM-GMM parameters (K=4, zero-refit)
and evaluates structural agreement, prognostic stratification, Day 1 -> Day 2 dynamic
trajectories, and Day-2 fluid balance HTE / active decongestion (< -0.5 L/day).
"""
import json
import math
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

TMP_DIR = Path("/Volumes/万剑华硬盘/液体管理/tmp/Dynamic_Volume_Subtypes_DualDB_20261215")
NWICU_ROOT = Path("/Volumes/万剑华硬盘/数据库/northwestern-icu-nwicu-database-0.1.0/data")
SICDB_ROOT = Path("/Volumes/万剑华硬盘/数据库/SICdb数据库/salzburg-intensive-care-database-sicdb-a-freely-accessible-intensive-care-database-1.0.8/salzburg-intensive-care-database-sicdb-a-freely-accessible-intensive-care-database-1.0.8")
HIRID_ROOT = Path("/Volumes/万剑华硬盘/数据库/HIRDI数据库/hirid-a-high-time-resolution-icu-dataset-1.1.1/hirid-a-high-time-resolution-icu-dataset-1.1.1")

FEAT_NAMES = [
    "CVP", "Natriuretic_Peptide", "MAP", "Lactate", "Creatinine",
    "BUN_Cr_Ratio", "Hematocrit", "Albumin", "Urine_Output", "Net_Fluid_Balance"
]
FEAT_TF = ["raw", "log1p", "raw", "log1p", "log1p", "log1p", "raw", "raw", "log1p", "raw"]


# ----------------------------- Core Statistical Engines (Identical to 03_run_full_dualdb_analysis.py) -----------------------------
def fit_marginalized_gmm(X, K=4, n_init=5, max_iter=60, tol=1e-4, seed=42):
    rng = np.random.default_rng(seed)
    N, D = X.shape
    obs = ~np.isnan(X)
    X0 = np.where(obs, X, 0.0)
    obs_f = obs.astype(float)
    best = None
    for _ in range(n_init):
        idx = rng.choice(N, size=K, replace=False)
        mu = np.where(np.isnan(X[idx]), rng.normal(0, 0.3, size=(K, D)), X[idx]).copy()
        var = np.ones((K, D), dtype=float)
        pi = np.full(K, 1.0 / K, dtype=float)
        prev_ll = -np.inf
        for _ in range(max_iter):
            log_prob = np.zeros((N, K), dtype=float)
            for k in range(K):
                v = np.clip(var[k], 0.05, 100.0)
                diff2 = (X0 - mu[k]) ** 2
                ll_k = -0.5 * (obs_f @ np.log(2.0 * np.pi * v) + (obs_f * diff2) @ (1.0 / v))
                log_prob[:, k] = np.log(max(pi[k], 1e-8)) + ll_k
            m = np.max(log_prob, axis=1, keepdims=True)
            lse = m + np.log(np.sum(np.exp(log_prob - m), axis=1, keepdims=True))
            ll = float(np.sum(lse))
            gamma = np.exp(log_prob - lse)
            Nk = np.sum(gamma, axis=0)
            pi = np.clip(Nk / N, 1e-4, 1.0)
            pi /= np.sum(pi)
            for k in range(K):
                gk = gamma[:, k:k + 1]
                denom = np.sum(gk * obs_f, axis=0) + 1e-6
                mu[k] = np.sum(gk * obs_f * X0, axis=0) / denom
                diff2 = (X0 - mu[k]) ** 2
                var[k] = np.clip(np.sum(gk * obs_f * diff2, axis=0) / denom, 0.05, 50.0)
            if abs(ll - prev_ll) < tol * max(1.0, abs(prev_ll)):
                break
            prev_ll = ll
        if best is None or ll > best["ll"]:
            best = {"mu": mu, "var": var, "pi": pi, "gamma": gamma, "ll": ll}
    return best


def predict_marginalized_gmm(X, model):
    mu, var, pi = model["mu"], model["var"], model["pi"]
    N, D = X.shape
    K = len(pi)
    obs = ~np.isnan(X)
    X0 = np.where(obs, X, 0.0)
    obs_f = obs.astype(float)
    log_prob = np.zeros((N, K), dtype=float)
    for k in range(K):
        v = np.clip(var[k], 0.05, 100.0)
        diff2 = (X0 - mu[k]) ** 2
        ll_k = -0.5 * (obs_f @ np.log(2.0 * np.pi * v) + (obs_f * diff2) @ (1.0 / v))
        log_prob[:, k] = np.log(max(pi[k], 1e-8)) + ll_k
    m = np.max(log_prob, axis=1, keepdims=True)
    lse = m + np.log(np.sum(np.exp(log_prob - m), axis=1, keepdims=True))
    gamma = np.exp(log_prob - lse)
    return np.argmax(gamma, axis=1), np.max(gamma, axis=1), gamma


def adjusted_rand_index(labels_a, labels_b):
    a = np.asarray(labels_a, dtype=int)
    b = np.asarray(labels_b, dtype=int)
    ua, ia = np.unique(a, return_inverse=True)
    ub, ib = np.unique(b, return_inverse=True)
    cont = np.zeros((len(ua), len(ub)), dtype=np.int64)
    np.add.at(cont, (ia, ib), 1)
    comb2 = lambda x: x * (x - 1) / 2.0
    sum_comb_c = np.sum(comb2(cont))
    sum_comb_a = np.sum(comb2(np.sum(cont, axis=1)))
    sum_comb_b = np.sum(comb2(np.sum(cont, axis=0)))
    total_comb = comb2(len(a))
    expected = (sum_comb_a * sum_comb_b) / max(total_comb, 1.0)
    max_idx = 0.5 * (sum_comb_a + sum_comb_b)
    return float((sum_comb_c - expected) / max(max_idx - expected, 1e-12))


def fit_logit_robust(X, y, weights=None, max_iter=50):
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    n, p = X.shape
    w = np.ones(n, dtype=float) if weights is None else np.asarray(weights, dtype=float)
    beta = np.zeros(p, dtype=float)
    for _ in range(max_iter):
        eta = np.clip(X @ beta, -25, 25)
        mu = 1.0 / (1.0 + np.exp(-eta))
        W = np.clip(w * mu * (1.0 - mu), 1e-12, None)
        H = (X.T * W) @ X + 1e-8 * np.eye(p)
        step = np.linalg.lstsq(H, X.T @ (w * (y - mu)), rcond=None)[0]
        beta += step
        if np.max(np.abs(step)) < 1e-8:
            break
    eta = np.clip(X @ beta, -25, 25)
    mu = 1.0 / (1.0 + np.exp(-eta))
    W = np.clip(w * mu * (1.0 - mu), 1e-12, None)
    bread = np.linalg.inv((X.T * W) @ X + 1e-8 * np.eye(p))
    U = X * (w * (y - mu))[:, None]
    meat = U.T @ U
    cov = bread @ meat @ bread
    se = np.sqrt(np.clip(np.diag(cov), 1e-18, None))
    return beta, se, cov, mu


def or_ci(b, s):
    z = b / s if s > 0 else 0.0
    p = math.erfc(abs(z) / math.sqrt(2.0))
    return {
        "or": round(float(np.exp(b)), 3),
        "ci_lo": round(float(np.exp(b - 1.96 * s)), 3),
        "ci_hi": round(float(np.exp(b + 1.96 * s)), 3),
        "p": round(float(p), 4),
    }


def lincomb_or_ci(b, cov, v):
    v = np.asarray(v, dtype=float)
    return or_ci(float(v @ b), float(np.sqrt(max(float(v @ cov @ v), 1e-18))))


def build_cov_matrix(df, cov_cols):
    cols = []
    for c in cov_cols:
        if c not in df.columns:
            continue
        v = pd.to_numeric(df[c], errors="coerce")
        if v.notna().sum() < 20 or v.nunique(dropna=True) < 2:
            continue
        v = v.fillna(v.median())
        sd = v.std()
        if sd == 0 or np.isnan(sd):
            continue
        cols.append(((v - v.mean()) / sd).to_numpy(dtype=float))
    return cols


def standardize_features(df, col_names, ref_stats=None):
    X = np.full((len(df), len(col_names)), np.nan, dtype=float)
    stats = {}
    for j, (col, tf) in enumerate(zip(col_names, FEAT_TF)):
        if col not in df.columns:
            stats[FEAT_NAMES[j]] = {"cov_pct": 0.0, "mu": np.nan, "sd": np.nan, "lo": np.nan, "hi": np.nan, "tf": tf}
            continue
        v = pd.to_numeric(df[col], errors="coerce").to_numpy(dtype=float)
        cov_pct = 100.0 * np.mean(~np.isnan(v))
        if tf == "log1p":
            v = np.where(~np.isnan(v) & (v >= 0), np.log1p(v), np.nan)
        obs_v = v[~np.isnan(v)]
        if len(obs_v) < 20:
            stats[FEAT_NAMES[j]] = {"cov_pct": round(cov_pct, 1), "mu": np.nan, "sd": np.nan, "lo": np.nan, "hi": np.nan, "tf": tf}
            continue
        if ref_stats is None or np.isnan(ref_stats[FEAT_NAMES[j]]["mu"]):
            lo, hi = np.percentile(obs_v, [1, 99])
            v = np.clip(v, lo, hi)
            mu, sd = float(np.nanmean(v)), float(np.nanstd(v))
            stats[FEAT_NAMES[j]] = {"cov_pct": round(cov_pct, 1), "mu": mu, "sd": sd, "lo": float(lo), "hi": float(hi), "tf": tf}
        else:
            st = ref_stats[FEAT_NAMES[j]]
            v = np.clip(v, st["lo"], st["hi"])
            mu, sd = st["mu"], st["sd"]
            stats[FEAT_NAMES[j]] = {"cov_pct": round(cov_pct, 1), "mu": mu, "sd": sd, "lo": st["lo"], "hi": st["hi"], "tf": tf}
        X[:, j] = (v - mu) / (sd + 1e-8)
    return X, stats


# ----------------------------- 0. Load Fixed MIMIC-IV Derivation Model -----------------------------
def get_mimic_derivation_model():
    mimic = pd.read_pickle(TMP_DIR / "mimic_full.pkl")
    mimic_cols = ["cvp_d1", "ntprobnp", "map_d1", "lactate_base", "creat_base_adj",
                  "buncr_d1", "hct_base", "albumin_base", "uo_d1", "fb_d1"]
    X_m, _ = standardize_features(mimic, mimic_cols)
    m4 = fit_marginalized_gmm(X_m, K=4, n_init=5, max_iter=60, seed=42)
    raw_m = np.argmax(m4["gamma"], axis=1)
    mimic["raw_c"] = raw_m
    order = mimic.groupby("raw_c")["death_28d"].mean().sort_values().index.tolist()
    m4_ord = {
        "mu": m4["mu"][order],
        "var": m4["var"][order],
        "pi": m4["pi"][order],
    }
    return m4_ord


# ----------------------------- 1. Extract NWICU v0.1.0 -----------------------------
def extract_nwicu():
    t0 = time.time()
    print("\n[NWICU] Extracting Northwestern ICU v0.1.0...")
    icu = pd.read_csv(NWICU_ROOT / "nw_icu/icustays.csv.gz")
    adm = pd.read_csv(NWICU_ROOT / "nw_hosp/admissions.csv.gz", usecols=["hadm_id", "hospital_expire_flag", "deathtime"])
    pts = pd.read_csv(NWICU_ROOT / "nw_hosp/patients.csv.gz", usecols=["subject_id", "gender", "anchor_age", "dod"])

    icu["intime"] = pd.to_datetime(icu["intime"])
    icu = icu.sort_values(["subject_id", "intime"]).drop_duplicates("subject_id", keep="first")
    df = icu.merge(pts, on="subject_id", how="left").merge(adm, on="hadm_id", how="left")
    df = df[(df["anchor_age"] >= 18) & (df["los"] >= 1.0)].copy().reset_index(drop=True)
    df["male"] = (df["gender"] == "M").astype(int)
    df["hosp_death"] = pd.to_numeric(df["hospital_expire_flag"], errors="coerce").fillna(0).astype(int)
    dod = pd.to_datetime(df["dod"], errors="coerce")
    df["death_28d"] = ((dod.notna()) & ((dod - df["intime"]).dt.total_seconds() <= 28 * 86400)).astype(int)
    # If hospital_expire_flag==1 and deathtime <=28d, ensure death_28d=1
    dt_h = pd.to_datetime(df["deathtime"], errors="coerce")
    df["death_28d"] = np.where((df["hosp_death"] == 1) & (dt_h.notna()) & ((dt_h - df["intime"]).dt.total_seconds() <= 28 * 86400), 1, df["death_28d"])
    df["los_ge48h"] = (df["los"] >= 2.0).astype(int)
    df["icu_los_7d"] = (df["los"] >= 7.0).astype(int)

    stay_map = df.set_index("stay_id")["intime"]
    hadm_map = df.set_index("hadm_id")["intime"]
    stay_ids = set(df["stay_id"])
    hadm_ids = set(df["hadm_id"])

    # Chartevents: MAP from ABPs/ABPd (320050/320051) & NBPs/NBPd (320179/320180)
    ce_ids = {320050, 320051, 320179, 320180}
    ce_parts = []
    for ch in pd.read_csv(NWICU_ROOT / "nw_icu/chartevents.csv.gz", usecols=["stay_id", "charttime", "itemid", "valuenum"], chunksize=500000):
        ch = ch[ch["stay_id"].isin(stay_ids) & ch["itemid"].isin(ce_ids) & ch["valuenum"].notna()]
        if len(ch) > 0:
            ce_parts.append(ch)
    if ce_parts:
        ce = pd.concat(ce_parts, ignore_index=True)
        ce["charttime"] = pd.to_datetime(ce["charttime"])
        ce["hr"] = (ce["charttime"] - ce["stay_id"].map(stay_map)).dt.total_seconds() / 3600.0
        ce = ce[(ce["hr"] >= -6) & (ce["hr"] < 48)]
        ce["day"] = np.where(ce["hr"] < 24, 1, 2)
        ce = ce[(ce["valuenum"] > 20) & (ce["valuenum"] < 260)]
        piv = ce.groupby(["stay_id", "day", "itemid"])["valuenum"].median().unstack()
        map_a = (piv.get(320050) + 2 * piv.get(320051)) / 3.0 if (320050 in piv and 320051 in piv) else pd.Series(np.nan, index=piv.index)
        map_n = (piv.get(320179) + 2 * piv.get(320180)) / 3.0 if (320179 in piv and 320180 in piv) else pd.Series(np.nan, index=piv.index)
        map_val = map_a.fillna(map_n)
        map_val = map_val[(map_val >= 30) & (map_val <= 180)]
        map_df = map_val.unstack("day")
        df["map_d1"] = df["stay_id"].map(map_df[1]) if 1 in map_df else np.nan
        df["map_d2"] = df["stay_id"].map(map_df[2]) if 2 in map_df else np.nan
    else:
        df["map_d1"] = np.nan
        df["map_d2"] = np.nan

    # Labevents: Creatinine=100002, BUN=100004, Hct=100006, Albumin=100021, Lactate=100031, NTproBNP=100071
    lab_ids = {100002, 100004, 100006, 100021, 100031, 100071}
    lab_parts = []
    for ch in pd.read_csv(NWICU_ROOT / "nw_hosp/labevents.csv.gz", usecols=["hadm_id", "charttime", "itemid", "valuenum"], chunksize=500000):
        ch = ch[ch["hadm_id"].isin(hadm_ids) & ch["itemid"].isin(lab_ids) & ch["valuenum"].notna()]
        if len(ch) > 0:
            lab_parts.append(ch)
    if lab_parts:
        lb = pd.concat(lab_parts, ignore_index=True)
        lb["charttime"] = pd.to_datetime(lb["charttime"])
        lb["hr"] = (lb["charttime"] - lb["hadm_id"].map(hadm_map)).dt.total_seconds() / 3600.0
        lb = lb[(lb["hr"] >= -24) & (lb["hr"] < 48)]
        lb["day"] = np.where(lb["hr"] < 24, 1, 2)

        def map_lab(iid, agg, lo, hi, out_base):
            s = lb[(lb["itemid"] == iid) & (lb["valuenum"] >= lo) & (lb["valuenum"] <= hi)]
            g = s.groupby(["hadm_id", "day"])["valuenum"].agg(agg).unstack("day")
            df[f"{out_base}_d1"] = df["hadm_id"].map(g[1]) if 1 in g else np.nan
            df[f"{out_base}_d2"] = df["hadm_id"].map(g[2]) if 2 in g else np.nan

        map_lab(100002, "max", 0.2, 25.0, "creat")
        map_lab(100004, "max", 2.0, 250.0, "bun")
        map_lab(100006, "min", 10.0, 70.0, "hct")
        map_lab(100021, "min", 1.0, 6.5, "albumin")
        map_lab(100031, "max", 0.2, 30.0, "lactate")
        map_lab(100071, "max", 1.0, 150000.0, "np")
        df["buncr_d1"] = np.where((df["creat_d1"] > 0.1) & df["bun_d1"].notna(), df["bun_d1"] / df["creat_d1"], np.nan)
        df["buncr_d2"] = np.where((df["creat_d2"] > 0.1) & df["bun_d2"].notna(), df["bun_d2"] / df["creat_d2"], np.nan)

    # Unavailable in NWICU
    for c in ["cvp_d1", "cvp_d2", "uo_d1", "uo_d2", "fb_d1", "fb_d2"]:
        df[c] = np.nan

    # Diagnoses (sepsis, chf, ckd)
    dx = pd.read_csv(NWICU_ROOT / "nw_hosp/diagnoses_icd.csv.gz", usecols=["hadm_id", "icd_code"])
    dx = dx[dx["hadm_id"].isin(hadm_ids)]
    code = dx["icd_code"].astype(str).str.upper()
    sep_h = set(dx.loc[code.str.startswith(("A40", "A41", "R652", "9959", "78552")), "hadm_id"])
    chf_h = set(dx.loc[code.str.startswith(("I50", "428")), "hadm_id"])
    ckd_h = set(dx.loc[code.str.startswith(("N18", "585")), "hadm_id"])
    df["sepsis"] = df["hadm_id"].isin(sep_h).astype(int)
    df["chf"] = df["hadm_id"].isin(chf_h).astype(int)
    df["ckd"] = df["hadm_id"].isin(ckd_h).astype(int)
    df["age"] = df["anchor_age"].astype(float)

    print(f"[NWICU] Done in {time.time() - t0:.1f}s | Raw adult LOS>=24h N={len(df):,} | Hosp death={100*df['hosp_death'].mean():.1f}% | 28d death={100*df['death_28d'].mean():.1f}%")
    df.to_pickle(TMP_DIR / "nwicu_audit.pkl")
    return df


# ----------------------------- 2. Extract SICdb v1.0.8 -----------------------------
def extract_sicdb():
    t0 = time.time()
    print("\n[SICdb] Extracting Salzburg Intensive Care Database v1.0.8...")
    cases = pd.read_csv(SICDB_ROOT / "cases.csv.gz")
    # Adult, first ICU stay per PatientID, LOS >= 24h (86400 s)
    cases = cases.sort_values(["PatientID", "OffsetAfterFirstAdmission", "CaseID"]).drop_duplicates("PatientID", keep="first")
    df = cases[(cases["AgeOnAdmission"] >= 18) & (cases["TimeOfStay"] >= 86400)].copy().reset_index(drop=True)
    df["age"] = df["AgeOnAdmission"].astype(float)
    df["male"] = (df["Sex"] == 735).astype(int)
    df["weight_kg"] = pd.to_numeric(df["WeightOnAdmission"], errors="coerce") / 1000.0
    df.loc[(df["weight_kg"] < 30) | (df["weight_kg"] > 220), "weight_kg"] = np.nan
    med_w = float(df["weight_kg"].median())
    df["weight_kg_imp"] = df["weight_kg"].fillna(med_w)
    df["hosp_death"] = (df["HospitalDischargeType"] == 3130).astype(int)
    df["death_28d"] = (df["OffsetOfDeath"].notna() & (df["OffsetOfDeath"] <= 28 * 86400)).astype(int)
    df["death_28d"] = np.where((df["hosp_death"] == 1) & (df["TimeOfStay"] <= 28 * 86400), 1, df["death_28d"])
    df["los_ge48h"] = (df["TimeOfStay"] >= 172800).astype(int)
    df["icu_los_7d"] = (df["TimeOfStay"] >= 7 * 86400).astype(int)
    df["crrt_any"] = (pd.to_numeric(df["HoursOfCRRT"], errors="coerce").fillna(0) > 0).astype(int)
    df["sepsis"] = pd.to_numeric(df["AdmissionFormHasSepsis"], errors="coerce").fillna(0).astype(int)
    df["saps3"] = pd.to_numeric(df["saps3"], errors="coerce")

    case_ids = set(df["CaseID"])

    # External organ validators from data_ref.csv.gz (KDIGO_AKI_168=3113, AKI_KDIGO_48H=3099)
    dref = pd.read_csv(SICDB_ROOT / "data_ref.csv.gz", usecols=["CaseID", "FieldID", "RefID"])
    dref = dref[dref["CaseID"].isin(case_ids) & dref["FieldID"].isin([3113, 3099])]
    # Map RefID text to check AKI stage > 0
    d_dict = pd.read_csv(SICDB_ROOT / "d_references.csv.gz", usecols=["ReferenceGlobalID", "ReferenceName", "ReferenceValue"])
    ref_val_map = d_dict.set_index("ReferenceGlobalID")["ReferenceValue"].to_dict()
    dref["val_str"] = dref["RefID"].map(ref_val_map).astype(str)
    aki_168 = dref[dref["FieldID"] == 3113].drop_duplicates("CaseID").set_index("CaseID")["val_str"]
    df["aki_168_any"] = df["CaseID"].map(aki_168).apply(lambda x: 1 if isinstance(x, str) and any(k in x for k in ["1", "2", "3"]) else (0 if isinstance(x, str) else np.nan))

    # Labs from laboratory.csv.gz
    # NT-proBNP=571; Lactate=454,465,657; Creat=339,367,368,369; Urea=355 (mg/dL -> /2.1428 = BUN); Hct=183,217,682; Albumin=287
    lab_map = {
        571: "np",
        454: "lactate", 465: "lactate", 657: "lactate",
        339: "creat", 367: "creat", 368: "creat", 369: "creat",
        355: "urea",
        183: "hct", 217: "hct", 682: "hct",
        287: "albumin",
    }
    lab_parts = []
    for ch in pd.read_csv(SICDB_ROOT / "laboratory.csv.gz", usecols=["CaseID", "LaboratoryID", "Offset", "LaboratoryValue"], chunksize=500000):
        ch = ch[ch["CaseID"].isin(case_ids) & ch["LaboratoryID"].isin(lab_map.keys()) & (ch["Offset"] >= -86400) & (ch["Offset"] < 172800)]
        if len(ch) > 0:
            lab_parts.append(ch)
    if lab_parts:
        lb = pd.concat(lab_parts, ignore_index=True)
        lb["feat"] = lb["LaboratoryID"].map(lab_map)
        lb["day"] = np.where(lb["Offset"] < 86400, 1, 2)
        lb["val"] = pd.to_numeric(lb["LaboratoryValue"], errors="coerce")

        def agg_sic_lab(feat_name, agg, lo, hi, out_base, scale=1.0):
            s = lb[(lb["feat"] == feat_name) & (lb["val"] >= lo) & (lb["val"] <= hi)].copy()
            s["val"] = s["val"] * scale
            g = s.groupby(["CaseID", "day"])["val"].agg(agg).unstack("day")
            df[f"{out_base}_d1"] = df["CaseID"].map(g[1]) if 1 in g else np.nan
            df[f"{out_base}_d2"] = df["CaseID"].map(g[2]) if 2 in g else np.nan

        agg_sic_lab("np", "max", 1.0, 150000.0, "np")
        agg_sic_lab("lactate", "max", 0.2, 30.0, "lactate")
        agg_sic_lab("creat", "max", 0.2, 25.0, "creat")
        agg_sic_lab("urea", "max", 4.0, 500.0, "bun", scale=1.0 / 2.1428)
        agg_sic_lab("hct", "min", 10.0, 70.0, "hct")
        agg_sic_lab("albumin", "min", 1.0, 6.5, "albumin")
        df["buncr_d1"] = np.where((df["creat_d1"] > 0.1) & df["bun_d1"].notna(), df["bun_d1"] / df["creat_d1"], np.nan)
        df["buncr_d2"] = np.where((df["creat_d2"] > 0.1) & df["bun_d2"].notna(), df["bun_d2"] / df["creat_d2"], np.nan)

    # Fluid intake from medication.csv.gz (ReferenceName == 'Fluid')
    fluid_ids = set(d_dict.loc[d_dict["ReferenceName"] == "Fluid", "ReferenceGlobalID"])
    med_parts = []
    for ch in pd.read_csv(SICDB_ROOT / "medication.csv.gz", usecols=["CaseID", "DrugID", "Offset", "Amount"], chunksize=500000):
        ch = ch[ch["CaseID"].isin(case_ids) & ch["DrugID"].isin(fluid_ids) & (ch["Offset"] >= 0) & (ch["Offset"] < 172800) & (ch["Amount"] > 0) & (ch["Amount"] < 20000)]
        if len(ch) > 0:
            med_parts.append(ch)
    if med_parts:
        mf = pd.concat(med_parts, ignore_index=True)
        mf["day"] = np.where(mf["Offset"] < 86400, 1, 2)
        fl_in = mf.groupby(["CaseID", "day"])["Amount"].sum().unstack("day")
        df["fluid_in_ml_d1"] = df["CaseID"].map(fl_in[1]) if 1 in fl_in else np.nan
        df["fluid_in_ml_d2"] = df["CaseID"].map(fl_in[2]) if 2 in fl_in else np.nan
    else:
        df["fluid_in_ml_d1"] = np.nan
        df["fluid_in_ml_d2"] = np.nan

    # Hourly signals from data_float_h.csv.gz: CVP=2018, MAP=703/706, Urine=725, Gastric=726, PAPD=2276
    need_dids = {2018, 703, 706, 725, 726, 2276}
    sig_parts = []
    for ch in pd.read_csv(SICDB_ROOT / "data_float_h.csv.gz", usecols=["CaseID", "DataID", "Offset", "Val"], chunksize=1000000):
        ch = ch[ch["CaseID"].isin(case_ids) & ch["DataID"].isin(need_dids) & (ch["Offset"] >= 0) & (ch["Offset"] < 172800) & ch["Val"].notna()]
        if len(ch) > 0:
            sig_parts.append(ch)
    if sig_parts:
        sg = pd.concat(sig_parts, ignore_index=True)
        sg["day"] = np.where(sg["Offset"] < 86400, 1, 2)

        # CVP
        cvp = sg[(sg["DataID"] == 2018) & (sg["Val"] >= -5) & (sg["Val"] <= 40)].groupby(["CaseID", "day"])["Val"].median().unstack("day")
        df["cvp_d1"] = df["CaseID"].map(cvp[1]) if 1 in cvp else np.nan
        df["cvp_d2"] = df["CaseID"].map(cvp[2]) if 2 in cvp else np.nan

        # MAP (prefer arterial 703, fallback NIBP 706)
        m_a = sg[(sg["DataID"] == 703) & (sg["Val"] >= 30) & (sg["Val"] <= 180)].groupby(["CaseID", "day"])["Val"].median().unstack("day")
        m_n = sg[(sg["DataID"] == 706) & (sg["Val"] >= 30) & (sg["Val"] <= 180)].groupby(["CaseID", "day"])["Val"].median().unstack("day")
        df["map_d1"] = df["CaseID"].map(m_a[1]).fillna(df["CaseID"].map(m_n[1])) if (1 in m_a and 1 in m_n) else np.nan
        df["map_d2"] = df["CaseID"].map(m_a[2]).fillna(df["CaseID"].map(m_n[2])) if (2 in m_a and 2 in m_n) else np.nan

        # Urine (725, ml/hr summed over 24h)
        uo = sg[(sg["DataID"] == 725) & (sg["Val"] >= 0) & (sg["Val"] <= 3000)].groupby(["CaseID", "day"])["Val"].sum().unstack("day")
        df["uo_ml_d1"] = df["CaseID"].map(uo[1]) if 1 in uo else np.nan
        df["uo_ml_d2"] = df["CaseID"].map(uo[2]) if 2 in uo else np.nan
        df["uo_d1"] = df["uo_ml_d1"] / (24.0 * df["weight_kg_imp"])
        df["uo_d2"] = df["uo_ml_d2"] / (24.0 * df["weight_kg_imp"])
        df.loc[df["uo_d1"] > 15, "uo_d1"] = np.nan
        df.loc[df["uo_d2"] > 15, "uo_d2"] = np.nan

        # Gastric output (726)
        gast = sg[(sg["DataID"] == 726) & (sg["Val"] >= 0) & (sg["Val"] <= 3000)].groupby(["CaseID", "day"])["Val"].sum().unstack("day")
        g1 = df["CaseID"].map(gast[1]).fillna(0.0) if 1 in gast else 0.0
        g2 = df["CaseID"].map(gast[2]).fillna(0.0) if 2 in gast else 0.0

        # Net Fluid Balance (mL/kg and L/day)
        net1_ml = df["fluid_in_ml_d1"] - (df["uo_ml_d1"] + g1)
        net2_ml = df["fluid_in_ml_d2"] - (df["uo_ml_d2"] + g2)
        df["fb_d1"] = net1_ml / df["weight_kg_imp"]
        df["fb_d2"] = net2_ml / df["weight_kg_imp"]
        df["fb_d2_L"] = net2_ml / 1000.0
        df.loc[~df["fb_d1"].between(-150, 300), "fb_d1"] = np.nan
        df.loc[~df["fb_d2"].between(-150, 300), "fb_d2"] = np.nan
        df.loc[~df["fb_d2_L"].between(-5.0, 10.0), "fb_d2_L"] = np.nan

        # External hemodynamic validator: PAPDiastolic (2276)
        papd = sg[(sg["DataID"] == 2276) & (sg["Val"] >= 2) & (sg["Val"] <= 60)].groupby(["CaseID", "day"])["Val"].median().unstack("day")
        df["papd_d1"] = df["CaseID"].map(papd[1]) if 1 in papd else np.nan

    print(f"[SICdb] Done in {time.time() - t0:.1f}s | Raw adult LOS>=24h N={len(df):,} | 28d death={100*df['death_28d'].mean():.1f}% | Hosp death={100*df['hosp_death'].mean():.1f}%")
    df.to_pickle(TMP_DIR / "sicdb_audit.pkl")
    return df


# ----------------------------- 3. Extract HiRID v1.1.1 (Parallelized across 250 CSVs) -----------------------------
HIRID_VIDS = {
    700, 960,             # CVP
    110, 610,             # MAP
    24000524, 24000732, 24000485,  # Lactate
    20000600,             # Creatinine (umol/L -> /88.4)
    20004100,             # Urea (mmol/L -> *2.801 = BUN mg/dL)
    24000605,             # Albumin (g/L -> /10 = g/dL)
    20000900, 24000548,   # Hemoglobin (g/L -> *0.3 = approx Hct %)
    24000569,             # NT-proBNP (pg/mL)
    10020000,             # Hourly urine volume (mL/h)
    30005010, 30005110,   # Fluid IN cumulative, Fluid OUT cumulative (mL)
    10000400,             # Body weight (kg)
}


def _process_hirid_part(args):
    fpath, adm_dict = args
    df = pd.read_csv(fpath, usecols=["datetime", "patientid", "value", "variableid"])
    df["dt"] = pd.to_datetime(df["datetime"], errors="coerce")
    df["adm"] = df["patientid"].map(adm_dict)
    df = df[df["adm"].notna() & df["dt"].notna()].copy()
    df["hr"] = (df["dt"] - df["adm"]).dt.total_seconds() / 3600.0

    # Max observed hour per patient (proxy for ICU LOS)
    max_hr = df.groupby("patientid")["hr"].max()

    # Filter to needed variables within [-6, 48) hours
    sub = df[df["variableid"].isin(HIRID_VIDS) & (df["hr"] >= -6.0) & (df["hr"] < 48.0) & df["value"].notna()].copy()
    sub["day"] = np.where(sub["hr"] < 24.0, 1, 2)

    pids = max_hr.index.to_numpy()
    out = pd.DataFrame({"patientid": pids, "max_hr": max_hr.to_numpy()})
    out = out.set_index("patientid")

    def add_stat(vids, agg, lo, hi, col_base, scale=1.0):
        s = sub[sub["variableid"].isin(vids) & (sub["value"] >= lo) & (sub["value"] <= hi)].copy()
        if len(s) == 0:
            out[f"{col_base}_d1"] = np.nan
            out[f"{col_base}_d2"] = np.nan
            return
        s["value"] = s["value"] * scale
        g = s.groupby(["patientid", "day"])["value"].agg(agg).unstack("day")
        out[f"{col_base}_d1"] = g[1] if 1 in g else np.nan
        out[f"{col_base}_d2"] = g[2] if 2 in g else np.nan

    # Body weight
    wt = sub[(sub["variableid"] == 10000400) & (sub["value"] >= 30) & (sub["value"] <= 220)].groupby("patientid")["value"].median()
    out["weight_kg"] = wt

    add_stat([700, 960], "median", -5, 40, "cvp")
    add_stat([110], "median", 30, 180, "map_a")
    add_stat([610], "median", 30, 180, "map_n")
    out["map_d1"] = out["map_a_d1"].fillna(out["map_n_d1"])
    out["map_d2"] = out["map_a_d2"].fillna(out["map_n_d2"])
    out.drop(columns=["map_a_d1", "map_a_d2", "map_n_d1", "map_n_d2"], inplace=True)

    add_stat([24000524, 24000732, 24000485], "max", 0.2, 30.0, "lactate")
    add_stat([20000600], "max", 18.0, 2200.0, "creat", scale=1.0 / 88.4)
    add_stat([20004100], "max", 0.7, 90.0, "bun", scale=2.801)
    add_stat([24000605], "min", 10.0, 65.0, "albumin", scale=0.1)
    add_stat([20000900, 24000548], "min", 35.0, 230.0, "hct", scale=0.3)
    add_stat([24000569], "max", 1.0, 150000.0, "np")
    add_stat([10020000], "mean", 0.0, 2000.0, "uo_mlh")

    # Cumulative fluid IN (30005010) and OUT (30005110) -> reset-safe daily increments!
    def calc_cum_daily(vid, col_base):
        s = sub[(sub["variableid"] == vid) & (sub["hr"] >= 0) & (sub["value"] >= 0)].sort_values(["patientid", "hr"])
        if len(s) == 0:
            out[f"{col_base}_d1"] = np.nan
            out[f"{col_base}_d2"] = np.nan
            return
        # Compute positive increments within each patient & day
        s["prev_pid"] = s["patientid"].shift(1)
        s["prev_val"] = s["value"].shift(1)
        inc = np.where(s["patientid"] == s["prev_pid"], np.where(s["value"] >= s["prev_val"], s["value"] - s["prev_val"], s["value"]), s["value"])
        s["inc"] = np.clip(inc, 0.0, 5000.0)
        g = s.groupby(["patientid", "day"])["inc"].sum().unstack("day")
        out[f"{col_base}_d1"] = g[1] if 1 in g else np.nan
        out[f"{col_base}_d2"] = g[2] if 2 in g else np.nan

    calc_cum_daily(30005010, "fin_ml")
    calc_cum_daily(30005110, "fout_ml")
    return out.reset_index()


def extract_hirid():
    t0 = time.time()
    print("\n[HiRID] Extracting Bern University Hospital HiRID v1.1.1 (250 CSVs in parallel)...")
    gen = pd.read_csv(HIRID_ROOT / "reference/general_table.csv")
    gen["admissiontime"] = pd.to_datetime(gen["admissiontime"])
    adm_dict = gen.set_index("patientid")["admissiontime"].to_dict()

    obs_dir = HIRID_ROOT / "raw_stage/observation_tables/csv"
    parts = sorted([str(obs_dir / f) for f in os.listdir(obs_dir) if not f.startswith("._") and f.endswith(".csv")])
    tasks = [(p, adm_dict) for p in parts]

    with ThreadPoolExecutor(max_workers=6) as ex:
        res_list = list(ex.map(_process_hirid_part, tasks))

    obs_df = pd.concat(res_list, ignore_index=True)
    df = gen.merge(obs_df, on="patientid", how="inner")
    df = df[(df["age"] >= 18) & (df["max_hr"] >= 24.0) & df["discharge_status"].isin(["alive", "dead"])].copy().reset_index(drop=True)
    df["male"] = (df["sex"] == "M").astype(int)
    df["hosp_death"] = (df["discharge_status"] == "dead").astype(int)
    df["los_ge48h"] = (df["max_hr"] >= 48.0).astype(int)
    df["icu_los_7d"] = (df["max_hr"] >= 168.0).astype(int)

    med_w = float(df["weight_kg"].median())
    df["weight_kg_imp"] = df["weight_kg"].fillna(med_w)
    df["uo_d1"] = df["uo_mlh_d1"] / df["weight_kg_imp"]
    df["uo_d2"] = df["uo_mlh_d2"] / df["weight_kg_imp"]
    df.loc[df["uo_d1"] > 15, "uo_d1"] = np.nan
    df.loc[df["uo_d2"] > 15, "uo_d2"] = np.nan

    df["buncr_d1"] = np.where((df["creat_d1"] > 0.1) & df["bun_d1"].notna(), df["bun_d1"] / df["creat_d1"], np.nan)
    df["buncr_d2"] = np.where((df["creat_d2"] > 0.1) & df["bun_d2"].notna(), df["bun_d2"] / df["creat_d2"], np.nan)

    net1_ml = df["fin_ml_d1"] - df["fout_ml_d1"]
    net2_ml = df["fin_ml_d2"] - df["fout_ml_d2"]
    df["fb_d1"] = net1_ml / df["weight_kg_imp"]
    df["fb_d2"] = net2_ml / df["weight_kg_imp"]
    df["fb_d2_L"] = net2_ml / 1000.0
    df.loc[~df["fb_d1"].between(-150, 300), "fb_d1"] = np.nan
    df.loc[~df["fb_d2"].between(-150, 300), "fb_d2"] = np.nan
    df.loc[~df["fb_d2_L"].between(-5.0, 10.0), "fb_d2_L"] = np.nan

    print(f"[HiRID] Done in {time.time() - t0:.1f}s | Raw adult LOS>=24h N={len(df):,} | ICU death={100*df['hosp_death'].mean():.1f}%")
    df.to_pickle(TMP_DIR / "hirid_audit.pkl")
    return df


# ----------------------------- 4. Unified Zero-Refit Audit Engine -----------------------------
def run_audit_for_db(db_name, df, m4_ord, out_col, cov_cols, has_fb=True):
    d1_cols = ["cvp_d1", "np_d1", "map_d1", "lactate_d1", "creat_d1", "buncr_d1", "hct_d1", "albumin_d1", "uo_d1", "fb_d1"]
    d2_cols = ["cvp_d2", "np_d2", "map_d2", "lactate_d2", "creat_d2", "buncr_d2", "hct_d2", "albumin_d2", "uo_d2", "fb_d2"]

    X1_all, stats1 = standardize_features(df, d1_cols)
    df = df.copy()
    df["n_obs_feats"] = np.sum(~np.isnan(X1_all), axis=1)
    keep = df["n_obs_feats"] >= 3
    df = df[keep].copy().reset_index(drop=True)
    X1 = X1_all[keep]

    # Zero-refit projection
    df["subtype_d1"], df["post_prob_d1"], _ = predict_marginalized_gmm(X1, m4_ord)

    # De-novo K=4 agreement
    denovo = fit_marginalized_gmm(X1, K=4, n_init=3, max_iter=45, seed=42)
    ari_denovo = adjusted_rand_index(df["subtype_d1"], np.argmax(denovo["gamma"], axis=1))

    # Centroid cosine similarity on available indicators
    avail_idx = [j for j, f in enumerate(FEAT_NAMES) if stats1[f]["cov_pct"] >= 1.0]
    cos_sims = []
    for k in range(4):
        c_db = np.nanmean(X1[df["subtype_d1"] == k][:, avail_idx], axis=0)
        c_mi = m4_ord["mu"][k, avail_idx]
        valid = ~np.isnan(c_db)
        a, b = c_mi[valid], c_db[valid]
        cos_sims.append(round(float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12)), 3))

    # Subtype summary & crude/adjusted S3 vs S0 OR
    sub_summary = []
    for k in range(4):
        g = df[df["subtype_d1"] == k]
        row = {
            "Subtype": f"S{k}", "N": int(len(g)), "Pct": round(100.0 * len(g) / len(df), 1),
            "Mort_pct": round(100.0 * g[out_col].mean(), 2),
        }
        if "saps3" in df.columns:
            row["SAPS3_med"] = round(float(g["saps3"].median()), 1) if g["saps3"].notna().any() else None
        if "crrt_any" in df.columns:
            row["CRRT_pct"] = round(100.0 * g["crrt_any"].mean(), 2)
        if "aki_168_any" in df.columns and g["aki_168_any"].notna().any():
            row["AKI168_pct"] = round(100.0 * g["aki_168_any"].mean(), 1)
        if "papd_d1" in df.columns and g["papd_d1"].notna().any():
            row["PAPD_med"] = round(float(g["papd_d1"].median()), 1)
        sub_summary.append(row)

    s1 = (df["subtype_d1"] == 1).astype(float).to_numpy()
    s2 = (df["subtype_d1"] == 2).astype(float).to_numpy()
    s3 = (df["subtype_d1"] == 3).astype(float).to_numpy()
    # Crude OR
    b_cr, se_cr, _, _ = fit_logit_robust(np.column_stack([np.ones(len(df)), s1, s2, s3]), df[out_col].to_numpy())
    # Adjusted OR
    X_adj = np.column_stack([np.ones(len(df)), s1, s2, s3] + build_cov_matrix(df, cov_cols))
    b_ad, se_ad, _, _ = fit_logit_robust(X_adj, df[out_col].to_numpy())

    # Dynamic Day 1 -> Day 2 trajectories (Landmark 24h: LOS >= 48h)
    sub2 = df[df["los_ge48h"] == 1].copy().reset_index(drop=True)
    X2, _ = standardize_features(sub2, d2_cols, ref_stats=stats1)
    has2 = np.sum(~np.isnan(X2), axis=1) >= 2
    sub2 = sub2[has2].copy().reset_index(drop=True)
    sub2["subtype_d2"], _, _ = predict_marginalized_gmm(X2[has2], m4_ord)
    s1_hi = (sub2["subtype_d1"] == 3)
    s2_hi = (sub2["subtype_d2"] == 3)
    sub2["traj"] = np.where(~s1_hi & ~s2_hi, 0, np.where(s1_hi & ~s2_hi, 1, np.where(~s1_hi & s2_hi, 2, 3)))
    t_names = {0: "Persistently_NonCongested", 1: "Early_Resolved_S3", 2: "New_Onset_S3", 3: "Persistent_S3"}

    t1 = (sub2["traj"] == 1).astype(float).to_numpy()
    t2 = (sub2["traj"] == 2).astype(float).to_numpy()
    t3 = (sub2["traj"] == 3).astype(float).to_numpy()
    X_tr = np.column_stack([np.ones(len(sub2)), t1, t2, t3] + build_cov_matrix(sub2, cov_cols))
    b_tr, se_tr, cov_tr, _ = fit_logit_robust(X_tr, sub2[out_col].to_numpy())
    v_pvr = np.zeros(X_tr.shape[1]); v_pvr[3] = 1.0; v_pvr[1] = -1.0
    pvr_or = lincomb_or_ci(b_tr, cov_tr, v_pvr)

    traj_rows = []
    for k in range(4):
        g = sub2[sub2["traj"] == k]
        o = {"or": 1.0, "ci_lo": 1.0, "ci_hi": 1.0, "p": None} if k == 0 else or_ci(b_tr[k], se_tr[k])
        traj_rows.append({
            "Trajectory": t_names[k], "N": int(len(g)), "Pct": round(100.0 * len(g) / len(sub2), 1),
            "Mort_pct": round(100.0 * g[out_col].mean(), 2), **o
        })

    # Fluid HTE & Active Decongestion (< -0.5 L/day on Day 2)
    hte_res = None
    if has_fb and "fb_d2_L" in df.columns:
        hdf = df[(df["los_ge48h"] == 1) & df["fb_d2_L"].notna()].copy().reset_index(drop=True)
        if len(hdf) >= 500:
            hdf["neg_bal"] = (hdf["fb_d2_L"] < -0.5).astype(float)

            def eval_hte(exp_col):
                e = hdf[exp_col].to_numpy(dtype=float)
                y = hdf[out_col].to_numpy(dtype=float)
                hs1 = (hdf["subtype_d1"] == 1).astype(float).to_numpy()
                hs2 = (hdf["subtype_d1"] == 2).astype(float).to_numpy()
                hs3 = (hdf["subtype_d1"] == 3).astype(float).to_numpy()
                Xh = np.column_stack([np.ones(len(hdf)), e, hs1, hs2, hs3, e * hs1, e * hs2, e * hs3] + build_cov_matrix(hdf, cov_cols))
                bh, seh, covh, _ = fit_logit_robust(Xh, y)
                p_d = Xh.shape[1]
                ors = {}
                ards = {}
                for k in range(4):
                    v = np.zeros(p_d); v[1] = 1.0
                    if k > 0:
                        v[4 + k] = 1.0
                    ors[f"S{k}"] = lincomb_or_ci(bh, covh, v)
                    idx_k = (hdf["subtype_d1"].to_numpy() == k)
                    Xk0 = Xh[idx_k].copy(); Xk1 = Xh[idx_k].copy()
                    Xk0[:, 1] = 0.0; Xk0[:, 5:8] = 0.0
                    Xk1[:, 1] = 1.0; Xk1[:, 5] = float(k == 1); Xk1[:, 6] = float(k == 2); Xk1[:, 7] = float(k == 3)
                    p0 = 1.0 / (1.0 + np.exp(-np.clip(Xk0 @ bh, -25, 25)))
                    p1 = 1.0 / (1.0 + np.exp(-np.clip(Xk1 @ bh, -25, 25)))
                    ard = 100.0 * float(np.mean(p1 - p0))
                    grad = np.mean((p1 * (1 - p1))[:, None] * Xk1 - (p0 * (1 - p0))[:, None] * Xk0, axis=0)
                    ard_se = 100.0 * float(np.sqrt(max(float(grad @ covh @ grad), 1e-18)))
                    ards[f"S{k}"] = {"ard_pct": round(ard, 2), "ci_lo": round(ard - 1.96 * ard_se, 2), "ci_hi": round(ard + 1.96 * ard_se, 2)}
                return {"n": int(len(hdf)), "or": ors, "ror_s3_vs_s0": or_ci(bh[7], seh[7]), "marginal_ard": ards}

            # Overlap-Weighted (OW) ARD for Active Decongestion (< -0.5 L/day) inside each subtype
            ow_ards = {}
            for k in range(4):
                gk = hdf[hdf["subtype_d1"] == k].copy()
                if len(gk) < 100 or gk["neg_bal"].sum() < 15 or (len(gk) - gk["neg_bal"].sum()) < 15:
                    ow_ards[f"S{k}"] = None
                    continue
                Xps = np.column_stack([np.ones(len(gk))] + build_cov_matrix(gk, cov_cols + ["fb_d1", "uo_d1", "map_d1", "lactate_d1", "creat_d1"]))
                _, _, _, ps = fit_logit_robust(Xps, gk["neg_bal"].to_numpy())
                ps = np.clip(ps, 0.01, 0.99)
                A = gk["neg_bal"].to_numpy()
                Y = gk[out_col].to_numpy()
                w = np.where(A == 1, 1.0 - ps, ps)
                r1 = float(np.sum(w[A == 1] * Y[A == 1]) / np.sum(w[A == 1]))
                r0 = float(np.sum(w[A == 0] * Y[A == 0]) / np.sum(w[A == 0]))
                ard = 100.0 * (r1 - r0)
                # Weighted Hajek variance
                v1 = np.sum((w[A == 1] ** 2) * ((Y[A == 1] - r1) ** 2)) / (np.sum(w[A == 1]) ** 2)
                v0 = np.sum((w[A == 0] ** 2) * ((Y[A == 0] - r0) ** 2)) / (np.sum(w[A == 0]) ** 2)
                se_ow = 100.0 * math.sqrt(max(v1 + v0, 1e-12))
                ow_ards[f"S{k}"] = {
                    "n": int(len(gk)), "n_neg": int(A.sum()),
                    "ow_ard_pct": round(ard, 2), "ci_lo": round(ard - 1.96 * se_ow, 2), "ci_hi": round(ard + 1.96 * se_ow, 2)
                }

            hte_res = {
                "cont_plus1L": eval_hte("fb_d2_L"),
                "active_decongestion_lt_neg0.5L": eval_hte("neg_bal"),
                "ow_active_decongestion": ow_ards,
            }

    res = {
        "database": db_name,
        "analytic_n": int(len(df)),
        "landmark_24h_n": int(len(sub2)),
        "outcome": out_col,
        "overall_mort_pct": round(100.0 * df[out_col].mean(), 2),
        "n_available_indicators": int(len(avail_idx)),
        "coverage_pct": {f: stats1[f]["cov_pct"] for f in FEAT_NAMES},
        "avg_max_post_prob": round(float(df["post_prob_d1"].mean()), 3),
        "ari_proj_vs_denovo": round(ari_denovo, 3),
        "centroid_cosine_sim": cos_sims,
        "subtypes": sub_summary,
        "s3_vs_s0_crude_or": or_ci(b_cr[3], se_cr[3]),
        "s3_vs_s0_adj_or": or_ci(b_ad[3], se_ad[3]),
        "dynamic_trajectories": traj_rows,
        "persistent_vs_early_resolved_s3_or": pvr_or,
        "fluid_hte": hte_res,
    }
    return res


def main():
    t_start = time.time()
    print("=== Fitting Fixed MIMIC-IV Derivation EM-GMM (K=4, Zero-Refit Anchor) ===")
    m4_ord = get_mimic_derivation_model()

    df_nwicu = pd.read_pickle(TMP_DIR / "nwicu_audit.pkl") if (TMP_DIR / "nwicu_audit.pkl").exists() else extract_nwicu()
    df_sicdb = pd.read_pickle(TMP_DIR / "sicdb_audit.pkl") if (TMP_DIR / "sicdb_audit.pkl").exists() else extract_sicdb()
    df_hirid = pd.read_pickle(TMP_DIR / "hirid_audit.pkl") if (TMP_DIR / "hirid_audit.pkl").exists() else extract_hirid()

    results = {}
    print("\n=== Running Zero-Refit External Validation Audits ===")
    results["NWICU"] = run_audit_for_db(
        "NWICU v0.1.0 (USA)", df_nwicu, m4_ord,
        out_col="death_28d", cov_cols=["age", "male", "sepsis", "chf", "ckd"], has_fb=False
    )
    results["SICdb"] = run_audit_for_db(
        "SICdb v1.0.8 (Austria)", df_sicdb, m4_ord,
        out_col="death_28d", cov_cols=["age", "male", "sepsis", "saps3"], has_fb=True
    )
    results["HiRID"] = run_audit_for_db(
        "HiRID v1.1.1 (Switzerland)", df_hirid, m4_ord,
        out_col="hosp_death", cov_cols=["age", "male"], has_fb=True
    )

    out_path = TMP_DIR / "audit_3new_dbs_results.json"
    out_path.write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\n=== ALL 3 NEW DATABASES AUDITED IN {time.time() - t_start:.1f}s -> {out_path} ===\n")

    for k, r in results.items():
        print(f"--- {r['database']} (N={r['analytic_n']:,}, Landmark24h={r['landmark_24h_n']:,}, {r['n_available_indicators']}/10 indicators) ---")
        print(f"  AvgMaxPostProb={r['avg_max_post_prob']} | ARI(Proj vs DeNovo)={r['ari_proj_vs_denovo']} | Cosine={r['centroid_cosine_sim']}")
        for s in r["subtypes"]:
            extra = ""
            if "SAPS3_med" in s:
                extra += f" SAPS3={s['SAPS3_med']}"
            if "CRRT_pct" in s:
                extra += f" CRRT={s['CRRT_pct']}%"
            if "AKI168_pct" in s:
                extra += f" AKI168={s['AKI168_pct']}%"
            if "PAPD_med" in s:
                extra += f" PAPD={s['PAPD_med']}"
            print(f"    {s['Subtype']}: N={s['N']:,} ({s['Pct']}%) | Mort={s['Mort_pct']}%{extra}")
        print(f"  S3 vs S0 OR: Crude={r['s3_vs_s0_crude_or']['or']} ({r['s3_vs_s0_crude_or']['ci_lo']}-{r['s3_vs_s0_crude_or']['ci_hi']}) | Adj={r['s3_vs_s0_adj_or']['or']} ({r['s3_vs_s0_adj_or']['ci_lo']}-{r['s3_vs_s0_adj_or']['ci_hi']})")
        pvr = r["persistent_vs_early_resolved_s3_or"]
        print(f"  Persistent vs Early-Resolved S3 OR={pvr['or']} ({pvr['ci_lo']}-{pvr['ci_hi']}, P={pvr['p']})")
        if r["fluid_hte"]:
            ad = r["fluid_hte"]["active_decongestion_lt_neg0.5L"]
            ow = r["fluid_hte"]["ow_active_decongestion"]
            print(f"  Active Decongestion (< -0.5 L/day, N={ad['n']:,}):")
            print(f"    Marginal ARD: S0={ad['marginal_ard']['S0']['ard_pct']:+.2f}% | S3={ad['marginal_ard']['S3']['ard_pct']:+.2f}% | ROR(S3 vs S0)={ad['ror_s3_vs_s0']['or']} (P={ad['ror_s3_vs_s0']['p']})")
            if ow["S0"] and ow["S3"]:
                print(f"    OW ARD:       S0={ow['S0']['ow_ard_pct']:+.2f}% ({ow['S0']['ci_lo']:+.2f}% to {ow['S0']['ci_hi']:+.2f}%) | S3={ow['S3']['ow_ard_pct']:+.2f}% ({ow['S3']['ci_lo']:+.2f}% to {ow['S3']['ci_hi']:+.2f}%)")


if __name__ == "__main__":
    main()
