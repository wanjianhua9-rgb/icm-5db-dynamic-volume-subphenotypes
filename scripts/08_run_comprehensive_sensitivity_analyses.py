import json
import math
from pathlib import Path
import numpy as np
import pandas as pd

TMP_DIR = Path('/Volumes/万剑华硬盘/液体管理/tmp/Dynamic_Volume_Subtypes_DualDB_20261215')
OUT_DIR = Path('/Volumes/万剑华硬盘/液体管理/output/Dynamic_Volume_Subtypes_CC_v1')
TAB_DIR = OUT_DIR / 'tables'
TAB_DIR.mkdir(parents=True, exist_ok=True)


# ----------------------------- Shared Statistical Engines -----------------------------
def fit_marginalized_gmm(X, K=4, n_init=4, max_iter=55, tol=1e-4, seed=42):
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
                gk = gamma[:, k:k+1]
                denom = np.sum(gk * obs_f, axis=0) + 1e-6
                mu[k] = np.sum(gk * obs_f * X0, axis=0) / denom
                diff2 = (X0 - mu[k]) ** 2
                var[k] = np.clip(np.sum(gk * obs_f * diff2, axis=0) / denom, 0.05, 50.0)
            if abs(ll - prev_ll) < tol * max(1.0, abs(prev_ll)):
                break
            prev_ll = ll
        if best is None or ll > best['ll']:
            best = {'mu': mu, 'var': var, 'pi': pi, 'gamma': gamma, 'll': ll}
    return best


def predict_marginalized_gmm(X, model):
    mu, var, pi = model['mu'], model['var'], model['pi']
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


def fit_logit_robust(X, y, weights=None, cluster_ids=None, max_iter=50):
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    n, p = X.shape
    w_obs = np.ones(n, dtype=float) if weights is None else np.asarray(weights, dtype=float)
    beta = np.zeros(p, dtype=float)
    for _ in range(max_iter):
        eta = np.clip(X @ beta, -25, 25)
        mu = 1.0 / (1.0 + np.exp(-eta))
        W = w_obs * np.clip(mu * (1.0 - mu), 1e-12, None)
        H = (X.T * W) @ X + 1e-8 * np.eye(p)
        step = np.linalg.lstsq(H, X.T @ (w_obs * (y - mu)), rcond=None)[0]
        beta += step
        if np.max(np.abs(step)) < 1e-8:
            break
    eta = np.clip(X @ beta, -25, 25)
    mu = 1.0 / (1.0 + np.exp(-eta))
    W = w_obs * np.clip(mu * (1.0 - mu), 1e-12, None)
    bread = np.linalg.inv((X.T * W) @ X + 1e-8 * np.eye(p))
    U = X * (w_obs * (y - mu))[:, None]
    if cluster_ids is None:
        meat = U.T @ U
    else:
        _, inv = np.unique(cluster_ids, return_inverse=True)
        G = int(inv.max()) + 1
        U_c = np.zeros((G, p), dtype=float)
        np.add.at(U_c, inv, U)
        scale = (G / max(G - 1, 1)) * ((n - 1) / max(n - p, 1))
        meat = scale * (U_c.T @ U_c)
    cov = bread @ meat @ bread
    se = np.sqrt(np.clip(np.diag(cov), 1e-18, None))
    return beta, se, cov, mu


def or_ci(b, s):
    z = b / s if s > 0 else 0.0
    p = math.erfc(abs(z) / math.sqrt(2.0))
    return {
        'or': round(float(np.exp(b)), 3),
        'ci_lo': round(float(np.exp(b - 1.96 * s)), 3),
        'ci_hi': round(float(np.exp(b + 1.96 * s)), 3),
        'p': round(float(p), 4),
    }


def e_value_from_or(or_val, ci_lo, ci_hi, rare=False):
    """VanderWeele & Ding (2017) E-value for OR (using sqrt(OR) approximation for non-rare outcomes)."""
    def calc_ev(rr):
        if rr < 1.0:
            rr = 1.0 / max(rr, 1e-6)
        if rr <= 1.0:
            return 1.0
        return rr + math.sqrt(rr * (rr - 1.0))
    rr_pt = or_val if rare else math.sqrt(or_val) if or_val >= 1.0 else 1.0 / math.sqrt(1.0 / max(or_val, 1e-6))
    if or_val >= 1.0:
        rr_ci = ci_lo if rare else math.sqrt(max(ci_lo, 1.0))
        ev_ci = 1.0 if ci_lo <= 1.0 else calc_ev(rr_ci)
    else:
        rr_ci = ci_hi if rare else 1.0 / math.sqrt(1.0 / min(ci_hi, 1.0))
        ev_ci = 1.0 if ci_hi >= 1.0 else calc_ev(rr_ci)
    return round(calc_ev(rr_pt), 2), round(ev_ci, 2)


def build_cov_matrix(df, cov_cols):
    cols = []
    names = []
    for c in cov_cols:
        if c not in df.columns:
            continue
        v = pd.to_numeric(df[c], errors='coerce')
        if v.notna().sum() < 20 or v.nunique(dropna=True) < 2:
            continue
        v = v.fillna(v.median())
        sd = v.std()
        if sd == 0 or np.isnan(sd):
            continue
        cols.append(((v - v.mean()) / sd).to_numpy(dtype=float))
        names.append(c)
    return cols, names


def standardize_features(df, feat_defs):
    X = np.zeros((len(df), len(feat_defs)), dtype=float)
    stats = {}
    for j, (col, tf) in enumerate(feat_defs):
        v = pd.to_numeric(df[col], errors='coerce').to_numpy(dtype=float)
        if tf == 'log1p':
            v = np.where(~np.isnan(v) & (v >= 0), np.log1p(v), np.nan)
        obs_v = v[~np.isnan(v)]
        lo, hi = np.percentile(obs_v, [1, 99])
        v = np.clip(v, lo, hi)
        mu, sd = float(np.nanmean(v)), float(np.nanstd(v))
        stats[col] = {'mu': mu, 'sd': sd, 'lo': float(lo), 'hi': float(hi), 'tf': tf}
        X[:, j] = (v - mu) / (sd + 1e-8)
    return X, stats


def kmeans_numpy(X_imp, K=4, n_init=5, max_iter=40, seed=42):
    rng = np.random.default_rng(seed)
    N, D = X_imp.shape
    best_inertia = np.inf
    best_lbl = None
    for _ in range(n_init):
        centers = X_imp[rng.choice(N, size=K, replace=False)].copy()
        for _ in range(max_iter):
            dists = np.sum((X_imp[:, None, :] - centers[None, :, :]) ** 2, axis=2)
            lbl = np.argmin(dists, axis=1)
            new_c = np.array([X_imp[lbl == k].mean(axis=0) if np.any(lbl == k) else centers[k] for k in range(K)])
            if np.allclose(centers, new_c, atol=1e-4):
                break
            centers = new_c
        inertia = float(np.sum((X_imp - centers[lbl]) ** 2))
        if inertia < best_inertia:
            best_inertia = inertia
            best_lbl = lbl
    return best_lbl


def main():
    print("=== Running 10-Battery Comprehensive Sensitivity Analyses ===")
    mimic = pd.read_pickle(TMP_DIR / 'mimic_full.pkl')
    eicu = pd.read_pickle(TMP_DIR / 'eicu_full.pkl')

    mimic_feats = [
        ('cvp_d1', 'raw'), ('ntprobnp', 'log1p'), ('map_d1', 'raw'),
        ('lactate_base', 'log1p'), ('creat_base_adj', 'log1p'), ('buncr_d1', 'log1p'),
        ('hct_base', 'raw'), ('albumin_base', 'raw'), ('uo_d1', 'log1p'), ('fb_d1', 'raw'),
    ]
    eicu_feats = [
        ('cvp_d1', 'raw'), ('bnp', 'log1p'), ('map_d1', 'raw'),
        ('lactate_d1', 'log1p'), ('creat_d1', 'log1p'), ('buncr_d1', 'log1p'),
        ('hct_d1', 'raw'), ('albumin_d1', 'raw'), ('uo_d1', 'log1p'), ('fb_d1', 'raw'),
    ]
    feat_names = ['CVP', 'Natriuretic_Peptide', 'MAP', 'Lactate', 'Creatinine', 'BUN_Cr_Ratio', 'Hematocrit', 'Albumin', 'Urine_Output', 'Net_Fluid_Balance']

    X_m, stats_m = standardize_features(mimic, mimic_feats)
    mimic['n_obs_feats'] = np.sum(~np.isnan(X_m), axis=1)
    X_e_all, stats_e = standardize_features(eicu, eicu_feats)
    eicu['n_obs_feats'] = np.sum(~np.isnan(X_e_all), axis=1)
    keep_e = eicu['n_obs_feats'] >= 3
    eicu = eicu[keep_e].copy().reset_index(drop=True)
    X_e = X_e_all[keep_e]

    # Fit exact same primary K=4 EM-GMM (seed=42, n_init=5, max_iter=60)
    m4 = fit_marginalized_gmm(X_m, K=4, n_init=5, max_iter=60, seed=42)
    raw_m = np.argmax(m4['gamma'], axis=1)
    mimic['raw_c'] = raw_m
    order = mimic.groupby('raw_c')['death_28d'].mean().sort_values().index.tolist()
    m4_ord = {'mu': m4['mu'][order], 'var': m4['var'][order], 'pi': m4['pi'][order]}
    mimic['subtype_d1'], mimic['post_prob_d1'], _ = predict_marginalized_gmm(X_m, m4_ord)
    eicu['subtype_d1'], eicu['post_prob_d1'], _ = predict_marginalized_gmm(X_e, m4_ord)

    m_covs = ['age_at_intime', 'male', 'cvicu', 'chf', 'ckd', 'liver', 'sepsis', 'shock', 'vaso_any_24h', 'invasive_vent_24h']
    e_covs = ['age_num', 'male', 'cardiac_icu', 'sepsis_dx', 'apachescore', 'vaso_d1', 'imv_d1']

    def get_s3_vs_s0(df_in, out_c, cov_c, clust_c=None, label_col='subtype_d1', hi_val=3, lo_val=0):
        c_list, _ = build_cov_matrix(df_in, cov_c)
        cats = sorted(df_in[label_col].unique())
        dummies = [(df_in[label_col] == c).astype(float).to_numpy() for c in cats if c != lo_val]
        hi_idx = 1 + [c for c in cats if c != lo_val].index(hi_val)
        X = np.column_stack([np.ones(len(df_in))] + dummies + c_list)
        cl = df_in[clust_c].to_numpy() if clust_c else None
        b, se, _, _ = fit_logit_robust(X, df_in[out_c].to_numpy(), cluster_ids=cl)
        return or_ci(b[hi_idx], se[hi_idx])

    sens_out = {}

    # ---------------- [S0] Save 2D PCA Embedding Sample for Top-Journal Fig 1a ----------------
    X_m_imp = np.where(np.isnan(X_m), 0.0, X_m)
    Xc = X_m_imp - X_m_imp.mean(axis=0)
    U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
    pc_scores = Xc @ Vt[:2].T
    var_exp = (S[:2] ** 2) / np.sum(S ** 2)
    rng = np.random.default_rng(2026)
    sub_idx = rng.choice(len(mimic), size=8000, replace=False)
    pca_df = pd.DataFrame({
        'PC1': pc_scores[sub_idx, 0],
        'PC2': pc_scores[sub_idx, 1],
        'Subtype': mimic['subtype_d1'].to_numpy()[sub_idx],
    })
    pca_df.to_csv(TMP_DIR / 'mimic_pca_8000_sample.csv', index=False)
    sens_out['pca_var_explained'] = [round(100 * float(var_exp[0]), 1), round(100 * float(var_exp[1]), 1)]
    print(f"[PCA] Explained variance PC1={sens_out['pca_var_explained'][0]}%, PC2={sens_out['pca_var_explained'][1]}%")

    # ---------------- [S1] High-Certainty Posterior Probability Thresholds ----------------
    s1_rows = []
    for thr in [0.0, 0.70, 0.80, 0.90]:
        sub_m = mimic[mimic['post_prob_d1'] >= thr]
        sub_e = eicu[eicu['post_prob_d1'] >= thr]
        rm = get_s3_vs_s0(sub_m, 'death_28d', m_covs)
        re_ = get_s3_vs_s0(sub_e, 'hosp_death', e_covs, clust_c='hospitalid')
        s1_rows.append({
            'Threshold': f'P_max >= {thr:.2f}' if thr > 0 else 'All Patients (Primary)',
            'MIMIC_N': int(len(sub_m)), 'MIMIC_Pct': round(100 * len(sub_m) / len(mimic), 1),
            'MIMIC_OR': rm['or'], 'MIMIC_CI_lo': rm['ci_lo'], 'MIMIC_CI_hi': rm['ci_hi'],
            'eICU_N': int(len(sub_e)), 'eICU_Pct': round(100 * len(sub_e) / len(eicu), 1),
            'eICU_OR': re_['or'], 'eICU_CI_lo': re_['ci_lo'], 'eICU_CI_hi': re_['ci_hi'],
        })
    sens_out['posterior_thresholds'] = s1_rows
    pd.DataFrame(s1_rows).to_csv(TAB_DIR / 'TableS8_sensitivity_posterior_thresholds.csv', index=False)
    print("[S1] Posterior Thresholds Done:", [(r['Threshold'], r['MIMIC_OR'], r['eICU_OR']) for r in s1_rows])

    # ---------------- [S2] Alternative Algorithms (K-Means, Complete-Case >=8, K=3, K=5) ----------------
    s2_rows = []
    # (a) Median-Imputed K-Means (K=4)
    km_lbl = kmeans_numpy(X_m_imp, K=4, n_init=5, seed=42)
    ari_km = adjusted_rand_index(mimic['subtype_d1'], km_lbl)
    mimic['km_lbl'] = km_lbl
    km_ord = mimic.groupby('km_lbl')['death_28d'].mean().sort_values().index.tolist()
    r_km = get_s3_vs_s0(mimic, 'death_28d', m_covs, label_col='km_lbl', hi_val=km_ord[-1], lo_val=km_ord[0])
    s2_rows.append({'Method': 'Median-Imputed K-Means (K=4)', 'N': int(len(mimic)), 'ARI_vs_Primary': round(ari_km, 3), 'OR': r_km['or'], 'CI_lo': r_km['ci_lo'], 'CI_hi': r_km['ci_hi']})

    # (b) Complete-Case Subcohort (>= 8 observed features)
    cc_mask = mimic['n_obs_feats'] >= 8
    m_cc = fit_marginalized_gmm(X_m[cc_mask], K=4, n_init=4, max_iter=50, seed=42)
    cc_lbl = np.argmax(m_cc['gamma'], axis=1)
    ari_cc = adjusted_rand_index(mimic.loc[cc_mask, 'subtype_d1'], cc_lbl)
    sub_cc = mimic[cc_mask].copy()
    sub_cc['cc_lbl'] = cc_lbl
    cc_ord = sub_cc.groupby('cc_lbl')['death_28d'].mean().sort_values().index.tolist()
    r_cc = get_s3_vs_s0(sub_cc, 'death_28d', m_covs, label_col='cc_lbl', hi_val=cc_ord[-1], lo_val=cc_ord[0])
    s2_rows.append({'Method': 'High-Completeness Subcohort (>=8 Feats)', 'N': int(len(sub_cc)), 'ARI_vs_Primary': round(ari_cc, 3), 'OR': r_cc['or'], 'CI_lo': r_cc['ci_lo'], 'CI_hi': r_cc['ci_hi']})

    # (c) K=3 and K=5 EM-GMM
    for K_alt in [3, 5]:
        mk = fit_marginalized_gmm(X_m, K=K_alt, n_init=4, max_iter=50, seed=42)
        klbl = np.argmax(mk['gamma'], axis=1)
        mimic['k_alt'] = klbl
        k_ord = mimic.groupby('k_alt')['death_28d'].mean().sort_values().index.tolist()
        r_k = get_s3_vs_s0(mimic, 'death_28d', m_covs, label_col='k_alt', hi_val=k_ord[-1], lo_val=k_ord[0])
        s2_rows.append({'Method': f'Alternative EM-GMM (K={K_alt}, High vs Low)', 'N': int(len(mimic)), 'ARI_vs_Primary': round(adjusted_rand_index(mimic['subtype_d1'], klbl), 3), 'OR': r_k['or'], 'CI_lo': r_k['ci_lo'], 'CI_hi': r_k['ci_hi']})

    # (d) Alternative Endpoints & Exclusions (Hospital Mortality, Severe AKI Stage 2-3, RRT, ICU>=7d, Excl CKD, Excl Cardiac, Landmark-72h)
    r_hosp = get_s3_vs_s0(mimic, 'hosp_death', m_covs)
    mimic['aki_stg23'] = (mimic['aki_stage_7d'] >= 2).astype(int)
    r_aki23 = get_s3_vs_s0(mimic, 'aki_stg23', m_covs)
    r_rrt = get_s3_vs_s0(mimic, 'rrt_7d', m_covs)
    r_los7 = get_s3_vs_s0(mimic, 'icu_los_7d', m_covs)
    r_lm72 = get_s3_vs_s0(mimic[mimic['los'] >= 3.0], 'death_28d', m_covs)
    r_nockd = get_s3_vs_s0(mimic[mimic['ckd'] == 0], 'death_28d', m_covs)
    r_nocard = get_s3_vs_s0(mimic[mimic['cardiac_icu'] == 0], 'death_28d', m_covs)
    for lbl_n, sub_n, res_d in [
        ('MIMIC: Hospital Mortality Endpoint', len(mimic), r_hosp),
        ('MIMIC: Severe AKI (KDIGO Stage 2–3)', len(mimic), r_aki23),
        ('MIMIC: 7-Day RRT Requirement', len(mimic), r_rrt),
        ('MIMIC: Prolonged ICU LOS >= 7 d', len(mimic), r_los7),
        ('MIMIC: Landmark-72 h Survivors', int((mimic['los'] >= 3.0).sum()), r_lm72),
        ('MIMIC: Excluding Baseline CKD', int((mimic['ckd'] == 0).sum()), r_nockd),
        ('MIMIC: Excluding Cardiac/CVICU', int((mimic['cardiac_icu'] == 0).sum()), r_nocard),
    ]:
        s2_rows.append({'Method': lbl_n, 'N': int(sub_n), 'ARI_vs_Primary': None, 'OR': res_d['or'], 'CI_lo': res_d['ci_lo'], 'CI_hi': res_d['ci_hi']})

    sens_out['method_and_endpoint_sensitivity'] = s2_rows
    pd.DataFrame(s2_rows).to_csv(TAB_DIR / 'TableS9_sensitivity_methods_endpoints.csv', index=False)
    print("[S2] Method & Endpoint Sensitivity Done:", len(s2_rows), "rows")

    # ---------------- [S3] Leave-One-Feature-Out (LOFO) Ablation across ALL 10 Indicators ----------------
    lofo_rows = []
    for drop_j, fname in enumerate(feat_names):
        keep_idx = [j for j in range(10) if j != drop_j]
        m_sub = fit_marginalized_gmm(X_m[:, keep_idx], K=4, n_init=3, max_iter=45, seed=42)
        lbl_sub = np.argmax(m_sub['gamma'], axis=1)
        ari_j = adjusted_rand_index(mimic['subtype_d1'], lbl_sub)
        mimic['lofo_lbl'] = lbl_sub
        l_ord = mimic.groupby('lofo_lbl')['death_28d'].mean().sort_values().index.tolist()
        r_j = get_s3_vs_s0(mimic, 'death_28d', m_covs, label_col='lofo_lbl', hi_val=l_ord[-1], lo_val=l_ord[0])
        lofo_rows.append({
            'Dropped_Feature': fname, 'ARI_vs_Full10': round(ari_j, 3),
            'S3_vs_S0_OR': r_j['or'], 'CI_lo': r_j['ci_lo'], 'CI_hi': r_j['ci_hi'],
        })
    sens_out['lofo_ablation'] = lofo_rows
    pd.DataFrame(lofo_rows).to_csv(TAB_DIR / 'TableS10_sensitivity_LOFO_ablation.csv', index=False)
    print("[S3] LOFO Ablation Done (ARI range:", min(r['ARI_vs_Full10'] for r in lofo_rows), "to", max(r['ARI_vs_Full10'] for r in lofo_rows), ")")

    # ---------------- [S4] Continuous Nonlinear Fluid Balance Dose-Response Curves (MIMIC & eICU) ----------------
    def compute_dose_response(df_in, fb_col, out_c, cov_c, grid_vals, clust_c=None):
        sub = df_in.dropna(subset=[fb_col, out_c, 'subtype_d1']).copy()
        fb = sub[fb_col].to_numpy(dtype=float)
        # Cubic polynomial basis (fb, fb^2, fb^3) interacted with subtype for smooth nonlinear curves
        fb1 = fb; fb2 = fb ** 2; fb3 = np.clip(fb, -3, 5) ** 3
        s1 = (sub['subtype_d1'] == 1).astype(float).to_numpy()
        s2 = (sub['subtype_d1'] == 2).astype(float).to_numpy()
        s3 = (sub['subtype_d1'] == 3).astype(float).to_numpy()
        c_list, _ = build_cov_matrix(sub, cov_c)
        X = np.column_stack([
            np.ones(len(sub)), s1, s2, s3,
            fb1, fb2, fb3,
            fb1*s1, fb2*s1, fb1*s2, fb2*s2, fb1*s3, fb2*s3
        ] + c_list)
        cl = sub[clust_c].to_numpy() if clust_c else None
        b, _, cov, _ = fit_logit_robust(X, sub[out_c].to_numpy(), cluster_ids=cl)
        curves = {}
        for k in range(4):
            idx_k = (sub['subtype_d1'].to_numpy() == k)
            Xk_base = X[idx_k].copy()
            # Subsample 2,500 patients inside subtype for fast exact marginal standardization
            if len(Xk_base) > 2500:
                Xk_base = Xk_base[rng.choice(len(Xk_base), 2500, replace=False)]
            pts = []
            for gval in grid_vals:
                Xk = Xk_base.copy()
                g2 = gval ** 2; g3 = np.clip(gval, -3, 5) ** 3
                Xk[:, 4] = gval; Xk[:, 5] = g2; Xk[:, 6] = g3
                Xk[:, 7] = gval * float(k == 1); Xk[:, 8] = g2 * float(k == 1)
                Xk[:, 9] = gval * float(k == 2); Xk[:, 10] = g2 * float(k == 2)
                Xk[:, 11] = gval * float(k == 3); Xk[:, 12] = g2 * float(k == 3)
                p_hat = 1.0 / (1.0 + np.exp(-np.clip(Xk @ b, -25, 25)))
                mean_p = 100.0 * float(np.mean(p_hat))
                grad = np.mean((p_hat * (1.0 - p_hat))[:, None] * Xk, axis=0)
                se_p = 100.0 * float(np.sqrt(max(float(grad @ cov @ grad), 1e-18)))
                pts.append({'fb': round(float(gval), 2), 'risk_pct': round(mean_p, 2), 'ci_lo': round(max(0.0, mean_p - 1.96*se_p), 2), 'ci_hi': round(min(100.0, mean_p + 1.96*se_p), 2)})
            curves[f'S{k}'] = pts
        return curves

    m_hte = mimic[(mimic['los'] >= 2.0) & mimic['fb24_72_L_day'].between(-4.0, 6.0)].copy()
    e_hte = eicu[(eicu['unitdischargeoffset'] >= 2880) & eicu['fb24_48_L'].between(-4.0, 6.0)].copy()
    grid_fb = np.linspace(-2.5, 4.0, 27)
    sens_out['dose_response_mimic'] = compute_dose_response(m_hte, 'fb24_72_L_day', 'death_28d', m_covs, grid_fb)
    sens_out['dose_response_eicu'] = compute_dose_response(e_hte, 'fb24_48_L', 'hosp_death', e_covs, grid_fb, clust_c='hospitalid')
    print("[S4a] Nonlinear Dose-Response Curves Computed for Both Databases!")

    # ---------------- [S4b] Alternative Decongestion Thresholds (<0, <-0.5, <-1.0, <-1.5 L/day) ----------------
    thr_rows = []
    for db_n, df_h, fb_c, out_c, cov_c, cl_c in [
        ('MIMIC-IV', m_hte, 'fb24_72_L_day', 'death_28d', m_covs, None),
        ('eICU-CRD', e_hte, 'fb24_48_L', 'hosp_death', e_covs, 'hospitalid'),
    ]:
        for thr in [0.0, -0.5, -1.0, -1.5]:
            df_h['neg_t'] = (df_h[fb_c] < thr).astype(float)
            s1 = (df_h['subtype_d1'] == 1).astype(float).to_numpy()
            s2 = (df_h['subtype_d1'] == 2).astype(float).to_numpy()
            s3 = (df_h['subtype_d1'] == 3).astype(float).to_numpy()
            e_v = df_h['neg_t'].to_numpy()
            c_list, _ = build_cov_matrix(df_h, cov_c)
            X = np.column_stack([np.ones(len(df_h)), e_v, s1, s2, s3, e_v*s1, e_v*s2, e_v*s3] + c_list)
            cl = df_h[cl_c].to_numpy() if cl_c else None
            b, _, cov, _ = fit_logit_robust(X, df_h[out_c].to_numpy(), cluster_ids=cl)
            for k in [0, 3]:
                idx_k = (df_h['subtype_d1'].to_numpy() == k)
                Xk0 = X[idx_k].copy(); Xk1 = X[idx_k].copy()
                Xk0[:, 1] = 0.0; Xk0[:, 5] = 0.0; Xk0[:, 6] = 0.0; Xk0[:, 7] = 0.0
                Xk1[:, 1] = 1.0; Xk1[:, 5] = float(k == 1); Xk1[:, 6] = float(k == 2); Xk1[:, 7] = float(k == 3)
                p0 = 1.0 / (1.0 + np.exp(-np.clip(Xk0 @ b, -25, 25)))
                p1 = 1.0 / (1.0 + np.exp(-np.clip(Xk1 @ b, -25, 25)))
                ard = 100.0 * float(np.mean(p1 - p0))
                grad = np.mean((p1*(1-p1))[:, None]*Xk1 - (p0*(1-p0))[:, None]*Xk0, axis=0)
                se_ard = 100.0 * float(np.sqrt(max(float(grad @ cov @ grad), 1e-18)))
                thr_rows.append({
                    'Database': db_n, 'Threshold_L': thr, 'Subtype': f'S{k}',
                    'ARD_pct': round(ard, 2), 'CI_lo': round(ard - 1.96*se_ard, 2), 'CI_hi': round(ard + 1.96*se_ard, 2),
                })
    sens_out['decongestion_thresholds'] = thr_rows
    pd.DataFrame(thr_rows).to_csv(TAB_DIR / 'TableS11_sensitivity_decongestion_thresholds.csv', index=False)
    print("[S4b] Decongestion Threshold Sensitivity Done!")

    # ---------------- [S5] Propensity Score Overlap Weighting (OW) for Active Decongestion (< -0.5 L/day) ----------------
    ow_rows = []
    love_rows = []
    for db_n, df_h, fb_c, out_c, cov_c, cl_c in [
        ('MIMIC-IV', m_hte, 'fb24_72_L_day', 'death_28d', m_covs, None),
        ('eICU-CRD', e_hte, 'fb24_48_L', 'hosp_death', e_covs, 'hospitalid'),
    ]:
        df_h['neg_05'] = (df_h[fb_c] < -0.5).astype(float)
        for k in range(4):
            sub_k = df_h[df_h['subtype_d1'] == k].copy()
            A = sub_k['neg_05'].to_numpy()
            Y = sub_k[out_c].to_numpy()
            c_list, c_names = build_cov_matrix(sub_k, cov_c)
            X_ps = np.column_stack([np.ones(len(sub_k))] + c_list)
            _, _, _, ps = fit_logit_robust(X_ps, A)
            ps = np.clip(ps, 0.01, 0.99)
            w_ow = np.where(A == 1, 1.0 - ps, ps)
            # Compute Overlap-Weighted Risk in Treated vs Control & ARD + OR
            r1 = float(np.sum(w_ow[A == 1] * Y[A == 1]) / np.sum(w_ow[A == 1]))
            r0 = float(np.sum(w_ow[A == 0] * Y[A == 0]) / np.sum(w_ow[A == 0]))
            ard_ow = 100.0 * (r1 - r0)
            # Weighted logistic regression for robust SE of OR & ARD
            cl = sub_k[cl_c].to_numpy() if cl_c else None
            b_ow, se_ow, cov_ow, _ = fit_logit_robust(np.column_stack([np.ones(len(sub_k)), A]), Y, weights=w_ow, cluster_ids=cl)
            o_ow = or_ci(b_ow[1], se_ow[1])
            # Delta-method SE for OW ARD
            p0_ow = 1.0 / (1.0 + np.exp(-b_ow[0]))
            p1_ow = 1.0 / (1.0 + np.exp(-(b_ow[0] + b_ow[1])))
            g_ow = np.array([p1_ow*(1-p1_ow) - p0_ow*(1-p0_ow), p1_ow*(1-p1_ow)])
            se_ard_ow = 100.0 * float(np.sqrt(max(float(g_ow @ cov_ow @ g_ow), 1e-18)))
            ow_rows.append({
                'Database': db_n, 'Subtype': f'S{k}', 'N': int(len(sub_k)), 'N_Decongested': int(A.sum()),
                'OW_Risk0_pct': round(100*r0, 2), 'OW_Risk1_pct': round(100*r1, 2),
                'OW_ARD_pct': round(ard_ow, 2), 'OW_ARD_CI_lo': round(ard_ow - 1.96*se_ard_ow, 2), 'OW_ARD_CI_hi': round(ard_ow + 1.96*se_ard_ow, 2),
                'OW_OR': o_ow['or'], 'OW_OR_CI_lo': o_ow['ci_lo'], 'OW_OR_CI_hi': o_ow['ci_hi'],
            })
            # Save Covariate Balance (Unweighted vs OW SMD) for S3 in both databases!
            if k == 3:
                for ci, cname in enumerate(c_names):
                    x_col = c_list[ci]
                    m1_u, m0_u = x_col[A == 1].mean(), x_col[A == 0].mean()
                    sd_u = math.sqrt(0.5 * (x_col[A == 1].var() + x_col[A == 0].var()) + 1e-12)
                    smd_u = abs(m1_u - m0_u) / sd_u
                    m1_w = float(np.sum(w_ow[A == 1] * x_col[A == 1]) / np.sum(w_ow[A == 1]))
                    m0_w = float(np.sum(w_ow[A == 0] * x_col[A == 0]) / np.sum(w_ow[A == 0]))
                    smd_w = abs(m1_w - m0_w) / sd_u
                    love_rows.append({'Database': db_n, 'Covariate': cname, 'SMD_Unweighted': round(smd_u, 4), 'SMD_OverlapWeighted': round(smd_w, 4)})
    sens_out['overlap_weighting_decongestion'] = ow_rows
    sens_out['ow_covariate_balance_s3'] = love_rows
    pd.DataFrame(ow_rows).to_csv(TAB_DIR / 'TableS12_sensitivity_overlap_weighting.csv', index=False)
    print("[S5] Overlap Weighting (OW) Decongestion Done! S3 OW ARD:", [(r['Database'], r['OW_ARD_pct'], r['OW_OR']) for r in ow_rows if r['Subtype'] == 'S3'])

    # ---------------- [S6] Landmark-72 h Active Decongestion Sensitivity ----------------
    lm72_rows = []
    for db_n, df_h, los_m, fb_c, out_c, cov_c, cl_c in [
        ('MIMIC-IV', m_hte, m_hte['los'] >= 3.0, 'fb24_72_L_day', 'death_28d', m_covs, None),
        ('eICU-CRD', e_hte, e_hte['unitdischargeoffset'] >= 4320, 'fb24_48_L', 'hosp_death', e_covs, 'hospitalid'),
    ]:
        sub72 = df_h[los_m].copy()
        sub72['neg_05'] = (sub72[fb_c] < -0.5).astype(float)
        for k in [0, 3]:
            sk = sub72[sub72['subtype_d1'] == k]
            A = sk['neg_05'].to_numpy(); Y = sk[out_c].to_numpy()
            c_list, _ = build_cov_matrix(sk, cov_c)
            X = np.column_stack([np.ones(len(sk)), A] + c_list)
            cl = sk[cl_c].to_numpy() if cl_c else None
            b, se, cov, _ = fit_logit_robust(X, Y, cluster_ids=cl)
            Xk0 = X.copy(); Xk0[:, 1] = 0.0; Xk1 = X.copy(); Xk1[:, 1] = 1.0
            p0 = 1/(1+np.exp(-np.clip(Xk0 @ b, -25, 25))); p1 = 1/(1+np.exp(-np.clip(Xk1 @ b, -25, 25)))
            ard = 100.0 * float(np.mean(p1 - p0))
            o = or_ci(b[1], se[1])
            lm72_rows.append({'Database': db_n, 'Subtype': f'S{k}', 'N_LM72h': int(len(sk)), 'OR': o['or'], 'CI_lo': o['ci_lo'], 'CI_hi': o['ci_hi'], 'ARD_pct': round(ard, 2)})
    sens_out['landmark_72h_decongestion'] = lm72_rows
    print("[S6] Landmark-72 h Decongestion Done:", lm72_rows)

    # ---------------- [S8] Cross-ICU Careunit (MIMIC) & Hospital-Size Transportability (eICU) ----------------
    icu_rows = []
    # MIMIC careunits
    for cu_name, pattern in [
        ('MICU', 'Medical Intensive Care'),
        ('MICU/SICU', 'Medical/Surgical Intensive Care'),
        ('SICU', 'Surgical Intensive Care'),
        ('CVICU', 'Cardiac Vascular Intensive Care'),
        ('CCU', 'Coronary Care Unit'),
        ('Trauma/Neuro', 'Trauma|Neuro'),
    ]:
        sub_cu = mimic[mimic['first_careunit'].astype(str).str.contains(pattern, case=False, na=False)]
        if len(sub_cu) >= 500:
            r_cu = get_s3_vs_s0(sub_cu, 'death_28d', m_covs)
            icu_rows.append({'Database': 'MIMIC-IV', 'Stratum': cu_name, 'N': int(len(sub_cu)), 'OR': r_cu['or'], 'CI_lo': r_cu['ci_lo'], 'CI_hi': r_cu['ci_hi']})
    # eICU unittypes
    for ut_name, pattern in [
        ('Med-Surg ICU', 'Med-Surg'),
        ('Cardiac/CTICU', 'Cardiac|CTICU|CSICU|CCU'),
        ('MICU', 'MICU'),
        ('SICU', 'SICU'),
        ('Neuro ICU', 'Neuro'),
    ]:
        sub_ut = eicu[eicu['unittype'].astype(str).str.contains(pattern, case=False, na=False)]
        if len(sub_ut) >= 500:
            r_ut = get_s3_vs_s0(sub_ut, 'hosp_death', e_covs, clust_c='hospitalid')
            icu_rows.append({'Database': 'eICU-CRD', 'Stratum': ut_name, 'N': int(len(sub_ut)), 'OR': r_ut['or'], 'CI_lo': r_ut['ci_lo'], 'CI_hi': r_ut['ci_hi']})
    sens_out['cross_icu_transportability'] = icu_rows
    pd.DataFrame(icu_rows).to_csv(TAB_DIR / 'TableS13_sensitivity_cross_icu_transportability.csv', index=False)
    print("[S8] Cross-ICU Transportability Done:", len(icu_rows), "units")

    # ---------------- [S9] E-Values for Unmeasured Confounding ----------------
    master = json.loads((OUT_DIR / 'master_results.json').read_text())
    ev_specs = [
        ('MIMIC-IV: S3 vs S0 (28-d Mortality)', master['missingness_sensitivity']['mimic_or_base']['S3_vs_S0']),
        ('eICU-CRD: S3 vs S0 (Hosp. Mortality)', master['missingness_sensitivity']['eicu_or_base']['S3_vs_S0']),
        ('MIMIC-IV: Persistent vs Early-Resolved S3', master['dynamic_trajectories']['mimic_pers_vs_res_death28d']),
        ('eICU-CRD: Persistent vs Early-Resolved S3', master['dynamic_trajectories']['eicu_pers_vs_res_death']),
        ('MIMIC-IV: Active Decongestion (< -0.5 L) in S3', master['fluid_hte']['mimic_negbal_death28d']['or_s3']),
        ('eICU-CRD: Active Decongestion (< -0.5 L) in S3', master['fluid_hte']['eicu_negbal_hosp_death']['or_s3']),
    ]
    ev_rows = []
    for name, d in ev_specs:
        ev_pt, ev_ci = e_value_from_or(d['or'], d['ci_lo'], d['ci_hi'], rare=False)
        ev_rows.append({'Association': name, 'OR': d['or'], 'CI_lo': d['ci_lo'], 'CI_hi': d['ci_hi'], 'E_value_Point': ev_pt, 'E_value_CI': ev_ci})
    sens_out['e_values'] = ev_rows
    pd.DataFrame(ev_rows).to_csv(TAB_DIR / 'TableS14_sensitivity_e_values.csv', index=False)
    print("[S9] E-Values Computed:", [(r['Association'][:28], r['E_value_Point'], r['E_value_CI']) for r in ev_rows])

    # ---------------- [S10] Clean Bolus Alternative Definitions (dMAP >= 5 mmHg, >= 10%, >= 15%) ----------------
    bol = mimic[mimic['map_pre_bol'].notna() & mimic['map_post_bol'].notna() & (mimic['vaso_new_after_bol'] == 0)].copy()
    bol['dmap_pct'] = 100.0 * (bol['map_post_bol'] - bol['map_pre_bol']) / bol['map_pre_bol']
    bol['resp5mm'] = ((bol['map_post_bol'] - bol['map_pre_bol']) >= 5.0).astype(int)
    bol['resp10pct'] = (bol['dmap_pct'] >= 10.0).astype(int)
    bol['resp15pct'] = (bol['dmap_pct'] >= 15.0).astype(int)
    bol_rows = []
    for resp_lbl, resp_c in [('ΔMAP ≥ 5 mmHg', 'resp5mm'), ('ΔMAP ≥ 10% (Primary)', 'resp10pct'), ('ΔMAP ≥ 15%', 'resp15pct')]:
        s1 = (bol['subtype_d1'] == 1).astype(float).to_numpy()
        s2 = (bol['subtype_d1'] == 2).astype(float).to_numpy()
        s3 = (bol['subtype_d1'] == 3).astype(float).to_numpy()
        c_list, _ = build_cov_matrix(bol, ['map_pre_bol', 'age_at_intime', 'male', 'cvicu'])
        X_b = np.column_stack([np.ones(len(bol)), s1, s2, s3] + c_list)
        bb, seb, _, _ = fit_logit_robust(X_b, bol[resp_c].to_numpy())
        for k in [1, 2, 3]:
            o = or_ci(bb[k], seb[k])
            bol_rows.append({'Definition': resp_lbl, 'Subtype': f'S{k}', 'OR': o['or'], 'CI_lo': o['ci_lo'], 'CI_hi': o['ci_hi'], 'P': o['p']})
    sens_out['bolus_alternative_definitions'] = bol_rows
    pd.DataFrame(bol_rows).to_csv(TAB_DIR / 'TableS15_sensitivity_bolus_definitions.csv', index=False)
    print("[S10] Bolus Alternative Definitions Done!")

    (OUT_DIR / 'sensitivity_results.json').write_text(json.dumps(sens_out, indent=2, ensure_ascii=False))
    print(f"\nALL 10 SENSITIVITY ANALYSES COMPLETE! Saved to {OUT_DIR / 'sensitivity_results.json'}")


if __name__ == '__main__':
    main()
