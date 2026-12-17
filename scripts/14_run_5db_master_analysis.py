#!/usr/bin/env python3
"""
Unified 5-Database Transatlantic Master Analysis for Intensive Care Medicine (ICM):
  - MIMIC-IV v3.1 (USA, Derivation, N = 50,255)
  - eICU-CRD v2.0 (USA, 206 Hospitals, N = 95,412)
  - NWICU v0.1.0 (USA, Northwestern Medicine, N = 17,190)
  - SICdb v1.0.8 (Austria, Salzburg University Hospital, N = 14,725)
  - HiRID v1.1.1 (Switzerland, Bern University Hospital, N = 16,462)
  Total N = 194,044 critically ill adults across 3 countries.

Enriches HiRID (vasopressors, IMV, HR, SpO2, INR, furosemide) and SICdb (vasopressors,
furosemide) for full confounder adjustment, computes exact overlap-weighted (OW) active
decongestion ARDs with post-weighting SMD checks, and computes DerSimonian-Laird
random-effects pooled estimates across all 5 databases.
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
CC_DIR = Path("/Volumes/万剑华硬盘/液体管理/output/选择投稿2 Dynamic_Volume_Subtypes_CC_v1")
OUT_DIR = Path("/Volumes/万剑华硬盘/液体管理/output/Dynamic_Volume_Subtypes_ICM_v2_5DB")
TAB_DIR = OUT_DIR / "tables"
TAB_DIR.mkdir(parents=True, exist_ok=True)

SICDB_ROOT = Path("/Volumes/万剑华硬盘/数据库/SICdb数据库/salzburg-intensive-care-database-sicdb-a-freely-accessible-intensive-care-database-1.0.8/salzburg-intensive-care-database-sicdb-a-freely-accessible-intensive-care-database-1.0.8")
HIRID_ROOT = Path("/Volumes/万剑华硬盘/数据库/HIRDI数据库/hirid-a-high-time-resolution-icu-dataset-1.1.1/hirid-a-high-time-resolution-icu-dataset-1.1.1")

FEAT_NAMES = [
    "CVP", "Natriuretic_Peptide", "MAP", "Lactate", "Creatinine",
    "BUN_Cr_Ratio", "Hematocrit", "Albumin", "Urine_Output", "Net_Fluid_Balance"
]
FEAT_TF = ["raw", "log1p", "raw", "log1p", "log1p", "log1p", "raw", "raw", "log1p", "raw"]


# ----------------------------- Core Engines -----------------------------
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
        "log_or": float(b),
        "se": float(s),
    }


def lincomb_or_ci(b, cov, v):
    v = np.asarray(v, dtype=float)
    return or_ci(float(v @ b), float(np.sqrt(max(float(v @ cov @ v), 1e-18))))


def auroc_fast(y_true, y_score):
    y = np.asarray(y_true, dtype=int)
    s = np.asarray(y_score, dtype=float)
    order = np.argsort(s)
    y_sorted = y[order]
    n1 = int(np.sum(y == 1))
    n0 = int(np.sum(y == 0))
    if n1 == 0 or n0 == 0:
        return np.nan
    ranks = np.arange(1, len(y) + 1, dtype=float)
    return float((np.sum(ranks[y_sorted == 1]) - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def build_cov_matrix(df, cov_cols):
    cols = []
    names = []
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
        names.append(c)
    return cols, names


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


def dl_random_effects(est_list, se_list, exp_transform=False):
    """DerSimonian-Laird random-effects meta-analysis."""
    y = np.asarray(est_list, dtype=float)
    v = np.asarray(se_list, dtype=float) ** 2
    w_fe = 1.0 / v
    mu_fe = np.sum(w_fe * y) / np.sum(w_fe)
    Q = float(np.sum(w_fe * (y - mu_fe) ** 2))
    df = len(y) - 1
    c = float(np.sum(w_fe) - np.sum(w_fe ** 2) / np.sum(w_fe))
    tau2 = max(0.0, (Q - df) / max(c, 1e-12))
    w_re = 1.0 / (v + tau2)
    mu_re = float(np.sum(w_re * y) / np.sum(w_re))
    se_re = float(math.sqrt(1.0 / np.sum(w_re)))
    i2 = max(0.0, 100.0 * (Q - df) / max(Q, 1e-12)) if Q > 0 else 0.0
    z = mu_re / se_re
    p = math.erfc(abs(z) / math.sqrt(2.0))
    if exp_transform:
        return {
            "pooled_or": round(math.exp(mu_re), 3),
            "ci_lo": round(math.exp(mu_re - 1.96 * se_re), 3),
            "ci_hi": round(math.exp(mu_re + 1.96 * se_re), 3),
            "p": round(p, 4),
            "I2_pct": round(i2, 1),
        }
    return {
        "pooled_est": round(mu_re, 2),
        "ci_lo": round(mu_re - 1.96 * se_re, 2),
        "ci_hi": round(mu_re + 1.96 * se_re, 2),
        "p": round(p, 4),
        "I2_pct": round(i2, 1),
    }


# ----------------------------- Enrich HiRID & SICdb Confounders -----------------------------
HIRID_VASO_IDS = {1000462, 1000656, 1000657, 1000658, 71, 1000750, 1000649, 1000650, 1000655, 112, 113, 426, 1000441}
HIRID_FURO_IDS = {1000747, 482, 1000232, 4}


def _read_hirid_pharma(args):
    fpath, adm_dict = args
    df = pd.read_csv(fpath, usecols=["patientid", "pharmaid", "givenat"])
    df = df[df["pharmaid"].isin(HIRID_VASO_IDS | HIRID_FURO_IDS)].copy()
    if len(df) == 0:
        return pd.DataFrame(columns=["patientid", "vaso_d1", "furo_24_48h"])
    df["adm"] = df["patientid"].map(adm_dict)
    df = df[df["adm"].notna()].copy()
    df["hr"] = (pd.to_datetime(df["givenat"], errors="coerce") - df["adm"]).dt.total_seconds() / 3600.0
    v_pids = set(df.loc[df["pharmaid"].isin(HIRID_VASO_IDS) & (df["hr"] >= -6) & (df["hr"] < 24), "patientid"])
    f_pids = set(df.loc[df["pharmaid"].isin(HIRID_FURO_IDS) & (df["hr"] >= 24) & (df["hr"] < 48), "patientid"])
    all_pids = sorted(v_pids | f_pids)
    return pd.DataFrame({
        "patientid": all_pids,
        "vaso_d1": [1 if p in v_pids else 0 for p in all_pids],
        "furo_24_48h": [1 if p in f_pids else 0 for p in all_pids],
    })


def _read_hirid_merged(args):
    fpath, adm_dict = args
    df = pd.read_csv(fpath, usecols=["patientid", "datetime", "vm1", "vm20", "vm62", "vm172"])
    df["adm"] = df["patientid"].map(adm_dict)
    df = df[df["adm"].notna()].copy()
    df["hr"] = (pd.to_datetime(df["datetime"], errors="coerce") - df["adm"]).dt.total_seconds() / 3600.0
    df = df[(df["hr"] >= -6) & (df["hr"] < 24)]
    if len(df) == 0:
        return pd.DataFrame(columns=["patientid", "imv_d1", "hr_max_d1", "spo2_min_d1", "inr_max_d1"])
    g = df.groupby("patientid").agg(
        imv_d1=("vm62", lambda s: int(s.notna().any())),
        hr_max_d1=("vm1", "max"),
        spo2_min_d1=("vm20", "min"),
        inr_max_d1=("vm172", "max"),
    ).reset_index()
    return g


def enrich_hirid(df_hirid):
    cache_p = TMP_DIR / "hirid_enriched.pkl"
    if cache_p.exists():
        print("[HiRID] Loading cached hirid_enriched.pkl...")
        return pd.read_pickle(cache_p)
    t0 = time.time()
    print("[HiRID] Enriching with Day-1 vasopressors, IMV, HR, SpO2, INR, and Day-2 furosemide...")
    adm_dict = df_hirid.set_index("patientid")["admissiontime"].to_dict()

    # 1. Pharma records (2.18 GB, fast!)
    p_dir = HIRID_ROOT / "raw_stage/pharma_records/csv"
    pparts = sorted([str(p_dir / f) for f in os.listdir(p_dir) if not f.startswith("._") and f.endswith(".csv")])
    with ThreadPoolExecutor(max_workers=6) as ex:
        ph_df = pd.concat(list(ex.map(_read_hirid_pharma, [(p, adm_dict) for p in pparts])), ignore_index=True)
    ph_agg = ph_df.groupby("patientid").max().reset_index()

    # 2. Merged stage (11.6 GB, 6 cols only)
    m_dir = HIRID_ROOT / "merged_stage/merged_stage/csv"
    mparts = sorted([str(m_dir / f) for f in os.listdir(m_dir) if not f.startswith("._") and f.endswith(".csv")])
    with ThreadPoolExecutor(max_workers=6) as ex:
        ms_df = pd.concat(list(ex.map(_read_hirid_merged, [(p, adm_dict) for p in mparts])), ignore_index=True)
    ms_agg = ms_df.groupby("patientid").agg(
        imv_d1=("imv_d1", "max"),
        hr_max_d1=("hr_max_d1", "max"),
        spo2_min_d1=("spo2_min_d1", "min"),
        inr_max_d1=("inr_max_d1", "max"),
    ).reset_index()

    df = df_hirid.merge(ph_agg, on="patientid", how="left").merge(ms_agg, on="patientid", how="left")
    df["vaso_d1"] = df["vaso_d1"].fillna(0).astype(int)
    df["furo_24_48h"] = df["furo_24_48h"].fillna(0).astype(int)
    df["imv_d1"] = df["imv_d1"].fillna(0).astype(int)
    df.loc[~df["hr_max_d1"].between(30, 240), "hr_max_d1"] = np.nan
    df.loc[~df["spo2_min_d1"].between(40, 100), "spo2_min_d1"] = np.nan
    df.loc[~df["inr_max_d1"].between(0.5, 15), "inr_max_d1"] = np.nan
    df.to_pickle(cache_p)
    print(f"[HiRID] Enriched in {time.time() - t0:.1f}s | vaso_d1={100*df['vaso_d1'].mean():.1f}%, imv_d1={100*df['imv_d1'].mean():.1f}%, furo_24_48h={100*df['furo_24_48h'].mean():.1f}%")
    return df


def enrich_sicdb(df_sicdb):
    cache_p = TMP_DIR / "sicdb_enriched.pkl"
    if cache_p.exists():
        print("[SICdb] Loading cached sicdb_enriched.pkl...")
        return pd.read_pickle(cache_p)
    t0 = time.time()
    print("[SICdb] Enriching with Day-1 vasopressors & Day-2 furosemide from medication.csv.gz...")
    case_ids = set(df_sicdb["CaseID"])
    vaso_ids = {1562, 1550, 1559}
    furo_ids = {1417, 1654}
    v_cases, f_cases = set(), set()
    for ch in pd.read_csv(SICDB_ROOT / "medication.csv.gz", usecols=["CaseID", "DrugID", "Offset"], chunksize=500000):
        ch = ch[ch["CaseID"].isin(case_ids) & ch["DrugID"].isin(vaso_ids | furo_ids)]
        if len(ch) == 0:
            continue
        v_cases.update(ch.loc[ch["DrugID"].isin(vaso_ids) & (ch["Offset"] >= -21600) & (ch["Offset"] < 86400), "CaseID"])
        f_cases.update(ch.loc[ch["DrugID"].isin(furo_ids) & (ch["Offset"] >= 86400) & (ch["Offset"] < 172800), "CaseID"])
    df = df_sicdb.copy()
    df["vaso_d1"] = df["CaseID"].isin(v_cases).astype(int)
    df["furo_24_48h"] = df["CaseID"].isin(f_cases).astype(int)
    df.to_pickle(cache_p)
    print(f"[SICdb] Enriched in {time.time() - t0:.1f}s | vaso_d1={100*df['vaso_d1'].mean():.1f}%, furo_24_48h={100*df['furo_24_48h'].mean():.1f}%")
    return df


# ----------------------------- Full Zero-Refit Evaluation -----------------------------
def evaluate_external_db(db_label, df, m4_ord, out_col, cov_cols, has_fb=True, has_furo=False):
    d1_cols = ["cvp_d1", "np_d1", "map_d1", "lactate_d1", "creat_d1", "buncr_d1", "hct_d1", "albumin_d1", "uo_d1", "fb_d1"]
    d2_cols = ["cvp_d2", "np_d2", "map_d2", "lactate_d2", "creat_d2", "buncr_d2", "hct_d2", "albumin_d2", "uo_d2", "fb_d2"]

    X1_all, stats1 = standardize_features(df, d1_cols)
    df = df.copy()
    df["n_obs_feats"] = np.sum(~np.isnan(X1_all), axis=1)
    keep = df["n_obs_feats"] >= 3
    df = df[keep].copy().reset_index(drop=True)
    X1 = X1_all[keep]
    df["subtype_d1"], df["post_prob_d1"], _ = predict_marginalized_gmm(X1, m4_ord)

    avail_idx = [j for j, f in enumerate(FEAT_NAMES) if stats1[f]["cov_pct"] >= 1.0]
    cos_sims = []
    for k in range(4):
        c_db = np.nanmean(X1[df["subtype_d1"] == k][:, avail_idx], axis=0)
        c_mi = m4_ord["mu"][k, avail_idx]
        valid = ~np.isnan(c_db)
        a, b = c_mi[valid], c_db[valid]
        cos_sims.append(round(float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12)), 3))

    # Subtype table
    sub_rows = []
    for k in range(4):
        g = df[df["subtype_d1"] == k]
        med = lambda c: round(float(g[c].median()), 1) if (c in g.columns and g[c].notna().any()) else None
        row = {
            "Subtype": f"S{k}", "N": int(len(g)), "Pct": round(100.0 * len(g) / len(df), 1),
            "CVP_med": med("cvp_d1"), "NP_med": med("np_d1"), "MAP_med": med("map_d1"),
            "Lactate_med": med("lactate_d1"), "Creat_med": med("creat_d1"),
            "FB_med": med("fb_d1"), "Mort_pct": round(100.0 * g[out_col].mean(), 2),
        }
        if "vaso_d1" in g.columns:
            row["Vaso_pct"] = round(100.0 * g["vaso_d1"].mean(), 1)
        if "imv_d1" in g.columns:
            row["IMV_pct"] = round(100.0 * g["imv_d1"].mean(), 1)
        if "saps3" in g.columns:
            row["SAPS3_med"] = med("saps3")
        if "crrt_any" in g.columns:
            row["CRRT_pct"] = round(100.0 * g["crrt_any"].mean(), 2)
        if "aki_168_any" in g.columns and g["aki_168_any"].notna().any():
            row["AKI168_pct"] = round(100.0 * g["aki_168_any"].mean(), 1)
        if "papd_d1" in g.columns and g["papd_d1"].notna().any():
            row["PAPD_med"] = med("papd_d1")
        sub_rows.append(row)

    # S3 vs S0 OR (crude & fully adjusted)
    s1 = (df["subtype_d1"] == 1).astype(float).to_numpy()
    s2 = (df["subtype_d1"] == 2).astype(float).to_numpy()
    s3 = (df["subtype_d1"] == 3).astype(float).to_numpy()
    b_cr, se_cr, _, _ = fit_logit_robust(np.column_stack([np.ones(len(df)), s1, s2, s3]), df[out_col].to_numpy())
    c_list, used_covs = build_cov_matrix(df, cov_cols)
    b_ad, se_ad, _, _ = fit_logit_robust(np.column_stack([np.ones(len(df)), s1, s2, s3] + c_list), df[out_col].to_numpy())

    # Dynamic Day 1 -> Day 2 Trajectories + Incremental AUROC/NRI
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
    c2_list, _ = build_cov_matrix(sub2, cov_cols)
    X_tr = np.column_stack([np.ones(len(sub2)), t1, t2, t3] + c2_list)
    b_tr, se_tr, cov_tr, _ = fit_logit_robust(X_tr, sub2[out_col].to_numpy())
    v_pvr = np.zeros(X_tr.shape[1]); v_pvr[3] = 1.0; v_pvr[1] = -1.0
    pvr_or = lincomb_or_ci(b_tr, cov_tr, v_pvr)

    traj_rows = []
    for k in range(4):
        g = sub2[sub2["traj"] == k]
        o = {"or": 1.0, "ci_lo": 1.0, "ci_hi": 1.0, "p": None} if k == 0 else or_ci(b_tr[k], se_tr[k])
        traj_rows.append({
            "Trajectory": t_names[k], "N": int(len(g)), "Pct": round(100.0 * len(g) / len(sub2), 1),
            "Mort_pct": round(100.0 * g[out_col].mean(), 2), **{kk: o[kk] for kk in ["or", "ci_lo", "ci_hi", "p"]}
        })

    # Incremental AUROC & Day-2 category-free NRI
    y2 = sub2[out_col].to_numpy(dtype=float)
    d1_dums = [(sub2["subtype_d1"] == k).astype(float).to_numpy() for k in [1, 2, 3]]
    d2_dums = [(sub2["subtype_d2"] == k).astype(float).to_numpy() for k in [1, 2, 3]]
    _, _, _, p1 = fit_logit_robust(np.column_stack([np.ones(len(sub2))] + c2_list), y2)
    _, _, _, p2 = fit_logit_robust(np.column_stack([np.ones(len(sub2))] + c2_list + d1_dums), y2)
    _, _, _, p3 = fit_logit_robust(np.column_stack([np.ones(len(sub2))] + c2_list + d1_dums + d2_dums), y2)
    ev = (y2 == 1); nev = (y2 == 0)
    nri_d2 = float((np.mean(p3[ev] > p2[ev]) - np.mean(p3[ev] < p2[ev])) + (np.mean(p3[nev] < p2[nev]) - np.mean(p3[nev] > p2[nev])))
    inc_metrics = {
        "M1_AUROC": round(auroc_fast(y2, p1), 4),
        "M2_PlusD1_AUROC": round(auroc_fast(y2, p2), 4),
        "M3_PlusD1D2_AUROC": round(auroc_fast(y2, p3), 4),
        "D2_vs_D1_NRI": round(nri_d2, 3),
    }

    # Fluid HTE & Exact Overlap Weighting (with post-weighting max SMD check!)
    hte_res = None
    if has_fb and "fb_d2_L" in df.columns:
        hdf = df[(df["los_ge48h"] == 1) & df["fb_d2_L"].notna()].copy().reset_index(drop=True)
        hdf["neg_bal"] = (hdf["fb_d2_L"] < -0.5).astype(float)

        def eval_hte(exp_col):
            e = hdf[exp_col].to_numpy(dtype=float)
            y = hdf[out_col].to_numpy(dtype=float)
            hs1 = (hdf["subtype_d1"] == 1).astype(float).to_numpy()
            hs2 = (hdf["subtype_d1"] == 2).astype(float).to_numpy()
            hs3 = (hdf["subtype_d1"] == 3).astype(float).to_numpy()
            hc, _ = build_cov_matrix(hdf, cov_cols)
            Xh = np.column_stack([np.ones(len(hdf)), e, hs1, hs2, hs3, e * hs1, e * hs2, e * hs3] + hc)
            bh, seh, covh, _ = fit_logit_robust(Xh, y)
            p_d = Xh.shape[1]
            ors, ards = {}, {}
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
                ards[f"S{k}"] = {"ard_pct": round(ard, 2), "ci_lo": round(ard - 1.96 * ard_se, 2), "ci_hi": round(ard + 1.96 * ard_se, 2), "se": round(ard_se, 3)}
            return {"n": int(len(hdf)), "or": ors, "ror_s3_vs_s0": or_ci(bh[7], seh[7]), "marginal_ard": ards}

        ow_ards = {}
        for k in range(4):
            gk = hdf[hdf["subtype_d1"] == k].copy()
            ps_cols, _ = build_cov_matrix(gk, cov_cols)
            Xps = np.column_stack([np.ones(len(gk))] + ps_cols)
            _, _, _, ps = fit_logit_robust(Xps, gk["neg_bal"].to_numpy())
            ps = np.clip(ps, 0.01, 0.99)
            A = gk["neg_bal"].to_numpy()
            Y = gk[out_col].to_numpy()
            w = np.where(A == 1, 1.0 - ps, ps)
            # Check post-weighting max SMD across all covariates
            max_smd = 0.0
            for c_vec in ps_cols:
                m1 = np.sum(w[A == 1] * c_vec[A == 1]) / np.sum(w[A == 1])
                m0 = np.sum(w[A == 0] * c_vec[A == 0]) / np.sum(w[A == 0])
                max_smd = max(max_smd, abs(m1 - m0))
            r1 = float(np.sum(w[A == 1] * Y[A == 1]) / np.sum(w[A == 1]))
            r0 = float(np.sum(w[A == 0] * Y[A == 0]) / np.sum(w[A == 0]))
            ard = 100.0 * (r1 - r0)
            v1 = np.sum((w[A == 1] ** 2) * ((Y[A == 1] - r1) ** 2)) / (np.sum(w[A == 1]) ** 2)
            v0 = np.sum((w[A == 0] ** 2) * ((Y[A == 0] - r0) ** 2)) / (np.sum(w[A == 0]) ** 2)
            se_ow = 100.0 * math.sqrt(max(v1 + v0, 1e-12))
            # OW OR
            b_ow, se_ow_or, _, _ = fit_logit_robust(np.column_stack([np.ones(len(gk)), A]), Y, weights=w)
            ow_ards[f"S{k}"] = {
                "n": int(len(gk)), "n_neg": int(A.sum()),
                "ow_ard_pct": round(ard, 2), "ci_lo": round(ard - 1.96 * se_ow, 2), "ci_hi": round(ard + 1.96 * se_ow, 2),
                "se_ard": round(se_ow, 3),
                "ow_or": or_ci(b_ow[1], se_ow_or[1]),
                "post_max_smd": round(float(max_smd), 4),
            }

        hte_res = {
            "cont_plus1L": eval_hte("fb_d2_L"),
            "active_decongestion": eval_hte("neg_bal"),
            "ow_active_decongestion": ow_ards,
            "furosemide_24_48h": eval_hte("furo_24_48h") if (has_furo and "furo_24_48h" in hdf.columns) else None,
        }

    return {
        "database": db_label,
        "analytic_n": int(len(df)),
        "landmark_24h_n": int(len(sub2)),
        "outcome": out_col,
        "overall_mort_pct": round(100.0 * df[out_col].mean(), 2),
        "n_available_indicators": int(len(avail_idx)),
        "coverage_pct": {f: stats1[f]["cov_pct"] for f in FEAT_NAMES},
        "avg_max_post_prob": round(float(df["post_prob_d1"].mean()), 3),
        "centroid_cosine_sim": cos_sims,
        "covariates_adjusted": used_covs,
        "subtypes": sub_rows,
        "s3_vs_s0_crude_or": or_ci(b_cr[3], se_cr[3]),
        "s3_vs_s0_adj_or": or_ci(b_ad[3], se_ad[3]),
        "dynamic_trajectories": traj_rows,
        "persistent_vs_early_resolved_s3_or": pvr_or,
        "incremental": inc_metrics,
        "fluid_hte": hte_res,
    }


def main():
    t0 = time.time()
    print("=== Step 1: Load Fixed MIMIC-IV Derivation EM-GMM ===")
    mimic = pd.read_pickle(TMP_DIR / "mimic_full.pkl")
    mimic_cols = ["cvp_d1", "ntprobnp", "map_d1", "lactate_base", "creat_base_adj",
                  "buncr_d1", "hct_base", "albumin_base", "uo_d1", "fb_d1"]
    X_m, _ = standardize_features(mimic, mimic_cols)
    m4 = fit_marginalized_gmm(X_m, K=4, n_init=5, max_iter=60, seed=42)
    mimic["raw_c"] = np.argmax(m4["gamma"], axis=1)
    order = mimic.groupby("raw_c")["death_28d"].mean().sort_values().index.tolist()
    m4_ord = {"mu": m4["mu"][order], "var": m4["var"][order], "pi": m4["pi"][order]}

    print("=== Step 2: Enrich SICdb & HiRID Confounders ===")
    df_nwicu = pd.read_pickle(TMP_DIR / "nwicu_audit.pkl")
    df_sicdb = enrich_sicdb(pd.read_pickle(TMP_DIR / "sicdb_audit.pkl"))
    df_hirid = enrich_hirid(pd.read_pickle(TMP_DIR / "hirid_audit.pkl"))

    print("=== Step 3: Run Full Zero-Refit Confounder-Adjusted Analyses ===")
    res_nwicu = evaluate_external_db(
        "NWICU v0.1.0 (USA)", df_nwicu, m4_ord,
        out_col="death_28d", cov_cols=["age", "male", "sepsis", "chf", "ckd"],
        has_fb=False, has_furo=False
    )
    res_sicdb = evaluate_external_db(
        "SICdb v1.0.8 (Austria)", df_sicdb, m4_ord,
        out_col="death_28d", cov_cols=["age", "male", "sepsis", "saps3", "vaso_d1"],
        has_fb=True, has_furo=True
    )
    res_hirid = evaluate_external_db(
        "HiRID v1.1.1 (Switzerland)", df_hirid, m4_ord,
        out_col="hosp_death", cov_cols=["age", "male", "vaso_d1", "imv_d1"],
        has_fb=True, has_furo=True
    )

    # Load verified MIMIC-IV & eICU-CRD master results
    m_dual = json.loads((CC_DIR / "master_results.json").read_text())
    s_dual = json.loads((CC_DIR / "sensitivity_results.json").read_text())

    # Step 4: Random-Effects Meta-Analysis across all 5 DBs (and 4 Fluid-Balance DBs)
    def se_from_or_ci(or_val, lo, hi):
        return (math.log(hi) - math.log(lo)) / (2.0 * 1.96)

    def se_from_ci(lo, hi):
        return (hi - lo) / (2.0 * 1.96)

    # 5-DB Pooled S3 vs S0 Adjusted Mortality OR
    m_s3 = m_dual["missingness_sensitivity"]["mimic_or_base"]["S3_vs_S0"]
    e_s3 = m_dual["missingness_sensitivity"]["eicu_or_base"]["S3_vs_S0"]
    pooled_s3_or = dl_random_effects(
        [math.log(m_s3["or"]), math.log(e_s3["or"]), res_nwicu["s3_vs_s0_adj_or"]["log_or"],
         res_sicdb["s3_vs_s0_adj_or"]["log_or"], res_hirid["s3_vs_s0_adj_or"]["log_or"]],
        [se_from_or_ci(m_s3["or"], m_s3["ci_lo"], m_s3["ci_hi"]),
         se_from_or_ci(e_s3["or"], e_s3["ci_lo"], e_s3["ci_hi"]),
         res_nwicu["s3_vs_s0_adj_or"]["se"],
         res_sicdb["s3_vs_s0_adj_or"]["se"],
         res_hirid["s3_vs_s0_adj_or"]["se"]],
        exp_transform=True
    )

    # 5-DB Pooled Persistent vs Early-Resolved S3 Adjusted Mortality OR
    m_pvr = m_dual["dynamic_trajectories"]["mimic_pers_vs_res_death28d"]
    e_pvr = m_dual["dynamic_trajectories"]["eicu_pers_vs_res_death"]
    pooled_pvr_or = dl_random_effects(
        [math.log(m_pvr["or"]), math.log(e_pvr["or"]), res_nwicu["persistent_vs_early_resolved_s3_or"]["log_or"],
         res_sicdb["persistent_vs_early_resolved_s3_or"]["log_or"], res_hirid["persistent_vs_early_resolved_s3_or"]["log_or"]],
        [se_from_or_ci(m_pvr["or"], m_pvr["ci_lo"], m_pvr["ci_hi"]),
         se_from_or_ci(e_pvr["or"], e_pvr["ci_lo"], e_pvr["ci_hi"]),
         res_nwicu["persistent_vs_early_resolved_s3_or"]["se"],
         res_sicdb["persistent_vs_early_resolved_s3_or"]["se"],
         res_hirid["persistent_vs_early_resolved_s3_or"]["se"]],
        exp_transform=True
    )

    # 4-DB Pooled Active Decongestion OW ARD (S3 and S0)
    ow_m = {r["Subtype"]: r for r in s_dual["overlap_weighting_decongestion"] if r["Database"] == "MIMIC-IV"}
    ow_e = {r["Subtype"]: r for r in s_dual["overlap_weighting_decongestion"] if r["Database"] == "eICU-CRD"}
    ow_sic = res_sicdb["fluid_hte"]["ow_active_decongestion"]
    ow_hir = res_hirid["fluid_hte"]["ow_active_decongestion"]

    pooled_ow_s3 = dl_random_effects(
        [ow_m["S3"]["OW_ARD_pct"], ow_e["S3"]["OW_ARD_pct"], ow_sic["S3"]["ow_ard_pct"], ow_hir["S3"]["ow_ard_pct"]],
        [se_from_ci(ow_m["S3"]["OW_ARD_CI_lo"], ow_m["S3"]["OW_ARD_CI_hi"]),
         se_from_ci(ow_e["S3"]["OW_ARD_CI_lo"], ow_e["S3"]["OW_ARD_CI_hi"]),
         ow_sic["S3"]["se_ard"], ow_hir["S3"]["se_ard"]],
        exp_transform=False
    )
    pooled_ow_s0 = dl_random_effects(
        [ow_m["S0"]["OW_ARD_pct"], ow_e["S0"]["OW_ARD_pct"], ow_sic["S0"]["ow_ard_pct"], ow_hir["S0"]["ow_ard_pct"]],
        [se_from_ci(ow_m["S0"]["OW_ARD_CI_lo"], ow_m["S0"]["OW_ARD_CI_hi"]),
         se_from_ci(ow_e["S0"]["OW_ARD_CI_lo"], ow_e["S0"]["OW_ARD_CI_hi"]),
         ow_sic["S0"]["se_ard"], ow_hir["S0"]["se_ard"]],
        exp_transform=False
    )

    total_n = 50255 + 95412 + res_nwicu["analytic_n"] + res_sicdb["analytic_n"] + res_hirid["analytic_n"]
    total_lm = 29956 + 53874 + res_nwicu["landmark_24h_n"] + res_sicdb["landmark_24h_n"] + res_hirid["landmark_24h_n"]

    master_5db = {
        "total_n": total_n,
        "total_landmark_24h_n": total_lm,
        "n_databases": 5,
        "n_countries": 3,
        "NWICU": res_nwicu,
        "SICdb": res_sicdb,
        "HiRID": res_hirid,
        "pooled_meta": {
            "s3_vs_s0_adj_or_5db": pooled_s3_or,
            "persistent_vs_early_resolved_s3_or_5db": pooled_pvr_or,
            "ow_decongestion_ard_s3_4db": pooled_ow_s3,
            "ow_decongestion_ard_s0_4db": pooled_ow_s0,
        },
    }

    (OUT_DIR / "master_5db_results.json").write_text(json.dumps(master_5db, indent=2, ensure_ascii=False))

    # Print crisp verification summary
    print(f"\n=== 5-DATABASE TRANSATLANTIC MASTER RESULTS (Total N={total_n:,}, Landmark-24h={total_lm:,}) [{time.time()-t0:.1f}s] ===")
    for nm, r in [("NWICU (USA)", res_nwicu), ("SICdb (Austria)", res_sicdb), ("HiRID (Switzerland)", res_hirid)]:
        print(f"\n[{nm}] N={r['analytic_n']:,} | LM24h={r['landmark_24h_n']:,} | Covs={r['covariates_adjusted']}")
        print(f"  AvgProb={r['avg_max_post_prob']} | Cosine={r['centroid_cosine_sim']}")
        print(f"  S3 vs S0 Adj OR = {r['s3_vs_s0_adj_or']['or']} ({r['s3_vs_s0_adj_or']['ci_lo']}-{r['s3_vs_s0_adj_or']['ci_hi']}, P={r['s3_vs_s0_adj_or']['p']})")
        pvr = r["persistent_vs_early_resolved_s3_or"]
        print(f"  Persistent vs Early-Resolved S3 OR = {pvr['or']} ({pvr['ci_lo']}-{pvr['ci_hi']}, P={pvr['p']})")
        print(f"  Incremental AUROC: {r['incremental']}")
        if r["fluid_hte"]:
            ow = r["fluid_hte"]["ow_active_decongestion"]
            ad = r["fluid_hte"]["active_decongestion"]
            fu = r["fluid_hte"]["furosemide_24_48h"]
            print(f"  Active Decongestion OW ARD (max SMD S0={ow['S0']['post_max_smd']}, S3={ow['S3']['post_max_smd']}):")
            print(f"    S0 OW ARD = {ow['S0']['ow_ard_pct']:+.2f}% ({ow['S0']['ci_lo']:+.2f}% to {ow['S0']['ci_hi']:+.2f}%) | OW OR = {ow['S0']['ow_or']['or']}")
            print(f"    S3 OW ARD = {ow['S3']['ow_ard_pct']:+.2f}% ({ow['S3']['ci_lo']:+.2f}% to {ow['S3']['ci_hi']:+.2f}%) | OW OR = {ow['S3']['ow_or']['or']}")
            print(f"    Marginal ARD: S0={ad['marginal_ard']['S0']['ard_pct']:+.2f}% vs S3={ad['marginal_ard']['S3']['ard_pct']:+.2f}% | ROR={ad['ror_s3_vs_s0']['or']} (P={ad['ror_s3_vs_s0']['p']})")
            if fu:
                print(f"  Furosemide 24-48h S3 OR = {fu['or']['S3']['or']} ({fu['or']['S3']['ci_lo']}-{fu['or']['S3']['ci_hi']}, P={fu['or']['S3']['p']})")

    print("\n=== RANDOM-EFFECTS POOLED ESTIMATES (DerSimonian-Laird) ===")
    print("  5-DB S3 vs S0 Adj OR:                 ", pooled_s3_or)
    print("  5-DB Persistent vs Early-Resolved S3: ", pooled_pvr_or)
    print("  4-DB Active Decongestion OW ARD (S3): ", pooled_ow_s3)
    print("  4-DB Active Decongestion OW ARD (S0): ", pooled_ow_s0)


if __name__ == "__main__":
    main()
