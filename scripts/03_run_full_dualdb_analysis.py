import json
import math
from pathlib import Path
import numpy as np
import pandas as pd

TMP_DIR = Path('/Volumes/万剑华硬盘/液体管理/tmp/Dynamic_Volume_Subtypes_DualDB_20261215')
OUT_DIR = Path('/Volumes/万剑华硬盘/液体管理/output/Dynamic_Volume_Subtypes_CC_v1')
TAB_DIR = OUT_DIR / 'tables'
TAB_DIR.mkdir(parents=True, exist_ok=True)


# ----------------------------- Core Statistical Engines -----------------------------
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
                gk = gamma[:, k:k+1]
                denom = np.sum(gk * obs_f, axis=0) + 1e-6
                mu[k] = np.sum(gk * obs_f * X0, axis=0) / denom
                diff2 = (X0 - mu[k]) ** 2
                var[k] = np.clip(np.sum(gk * obs_f * diff2, axis=0) / denom, 0.05, 50.0)

            if abs(ll - prev_ll) < tol * max(1.0, abs(prev_ll)):
                break
            prev_ll = ll

        n_params = K * (2 * D) + (K - 1)
        bic = -2.0 * ll + n_params * np.log(N)
        aic = -2.0 * ll + 2.0 * n_params
        ent = -float(np.sum(gamma * np.log(np.clip(gamma, 1e-12, 1.0)))) / (N * np.log(K))
        if best is None or ll > best['ll']:
            best = {
                'mu': mu, 'var': var, 'pi': pi, 'gamma': gamma,
                'll': ll, 'bic': bic, 'aic': aic, 'norm_entropy': 1.0 - ent
            }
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
    """Pure numpy Adjusted Rand Index (Hubert & Arabie)."""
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


def fit_logit_robust(X, y, cluster_ids=None, max_iter=50):
    """Logistic regression with Huber-White or cluster-robust (Liang-Zeger) sandwich SEs."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    n, p = X.shape
    beta = np.zeros(p, dtype=float)
    for _ in range(max_iter):
        eta = np.clip(X @ beta, -25, 25)
        mu = 1.0 / (1.0 + np.exp(-eta))
        W = np.clip(mu * (1.0 - mu), 1e-12, None)
        H = (X.T * W) @ X + 1e-8 * np.eye(p)
        step = np.linalg.lstsq(H, X.T @ (y - mu), rcond=None)[0]
        beta += step
        if np.max(np.abs(step)) < 1e-8:
            break
    eta = np.clip(X @ beta, -25, 25)
    mu = 1.0 / (1.0 + np.exp(-eta))
    W = np.clip(mu * (1.0 - mu), 1e-12, None)
    bread = np.linalg.inv((X.T * W) @ X + 1e-8 * np.eye(p))
    U = X * (y - mu)[:, None]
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
    sum_ranks_1 = float(np.sum(ranks[y_sorted == 1]))
    return (sum_ranks_1 - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def build_cov_matrix(df, cov_cols):
    cols = []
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
    return cols


def standardize_features(df, feat_defs, ref_stats=None):
    X = np.zeros((len(df), len(feat_defs)), dtype=float)
    stats = {}
    for j, (col, tf) in enumerate(feat_defs):
        v = pd.to_numeric(df[col], errors='coerce').to_numpy(dtype=float)
        cov_pct = 100.0 * np.mean(~np.isnan(v))
        if tf == 'log1p':
            v = np.where(~np.isnan(v) & (v >= 0), np.log1p(v), np.nan)
        if ref_stats is None or col not in ref_stats:
            obs_v = v[~np.isnan(v)]
            lo, hi = np.percentile(obs_v, [1, 99])
            v = np.clip(v, lo, hi)
            mu, sd = float(np.nanmean(v)), float(np.nanstd(v))
            stats[col] = {'cov_pct': round(cov_pct, 1), 'mu': mu, 'sd': sd, 'lo': float(lo), 'hi': float(hi), 'tf': tf}
        else:
            st = ref_stats[col]
            v = np.clip(v, st['lo'], st['hi'])
            mu, sd = st['mu'], st['sd']
            stats[col] = {'cov_pct': round(cov_pct, 1), 'mu': mu, 'sd': sd, 'lo': st['lo'], 'hi': st['hi'], 'tf': tf}
        X[:, j] = (v - mu) / (sd + 1e-8)
    return X, stats


def main():
    print("=== Loading Full Harmonized Dual-Database Pickles ===")
    mimic = pd.read_pickle(TMP_DIR / 'mimic_full.pkl')
    eicu = pd.read_pickle(TMP_DIR / 'eicu_full.pkl')
    print(f"MIMIC-IV loaded: N={len(mimic):,} | eICU-CRD loaded: N={len(eicu):,} ({eicu['hospitalid'].nunique()} hospitals)")

    # Harmonized 10-feature volume/congestion panel (exact 1-to-1 correspondence!)
    mimic_feats = [
        ('cvp_d1', 'raw'),
        ('ntprobnp', 'log1p'),
        ('map_d1', 'raw'),
        ('lactate_base', 'log1p'),
        ('creat_base_adj', 'log1p'),
        ('buncr_d1', 'log1p'),
        ('hct_base', 'raw'),
        ('albumin_base', 'raw'),
        ('uo_d1', 'log1p'),
        ('fb_d1', 'raw'),
    ]
    eicu_feats = [
        ('cvp_d1', 'raw'),
        ('bnp', 'log1p'),
        ('map_d1', 'raw'),
        ('lactate_d1', 'log1p'),
        ('creat_d1', 'log1p'),
        ('buncr_d1', 'log1p'),
        ('hct_d1', 'raw'),
        ('albumin_d1', 'raw'),
        ('uo_d1', 'log1p'),
        ('fb_d1', 'raw'),
    ]
    feat_names = ['CVP', 'Natriuretic_Peptide', 'MAP', 'Lactate', 'Creatinine', 'BUN_Cr_Ratio', 'Hematocrit', 'Albumin', 'Urine_Output', 'Net_Fluid_Balance']

    X_m, stats_m = standardize_features(mimic, mimic_feats)
    mimic['n_obs_feats'] = np.sum(~np.isnan(X_m), axis=1)

    # Standardize eICU within-cohort for assay-harmonized direct projection (NT-proBNP vs BNP have different scales!)
    X_e_all, stats_e = standardize_features(eicu, eicu_feats)
    eicu['n_obs_feats'] = np.sum(~np.isnan(X_e_all), axis=1)
    keep_e = eicu['n_obs_feats'] >= 3
    eicu = eicu[keep_e].copy().reset_index(drop=True)
    X_e = X_e_all[keep_e]
    print(f"eICU-CRD analytic cohort (>=3 observed volume indicators): N={len(eicu):,} across {eicu['hospitalid'].nunique()} hospitals")

    master = {
        'cohorts': {
            'mimic_n': int(len(mimic)),
            'mimic_los48_n': int((mimic['los'] >= 2.0).sum()),
            'eicu_n': int(len(eicu)),
            'eicu_hospitals': int(eicu['hospitalid'].nunique()),
            'eicu_los48_n': int((eicu['unitdischargeoffset'] >= 2880).sum()),
        },
        'feature_coverage': {
            feat_names[i]: {
                'mimic_pct': stats_m[mimic_feats[i][0]]['cov_pct'],
                'eicu_pct': stats_e[eicu_feats[i][0]]['cov_pct'],
            } for i in range(len(feat_names))
        }
    }

    # ----------------------------- 1. Model Selection (K=2..6) + Bootstrap Stability -----------------------------
    print("\n=== [1] Model Selection (K=2..6) & Bootstrap Stability in MIMIC-IV ===")
    sel_rows = []
    models_m = {}
    rng = np.random.default_rng(2026)
    for K in [2, 3, 4, 5, 6]:
        m = fit_marginalized_gmm(X_m, K=K, n_init=5, max_iter=60, seed=42)
        models_m[K] = m
        lbl = np.argmax(m['gamma'], axis=1)
        counts = np.bincount(lbl, minlength=K)
        min_share = 100.0 * float(np.min(counts)) / len(X_m)
        avg_prob = float(np.mean(np.max(m['gamma'], axis=1)))
        # 5-subsample 80% stability ARI for K=3,4,5
        ari_boot = np.nan
        if K in [3, 4, 5]:
            aris = []
            for b_i in range(5):
                sub_idx = rng.choice(len(X_m), size=int(0.8 * len(X_m)), replace=False)
                mb = fit_marginalized_gmm(X_m[sub_idx], K=K, n_init=2, max_iter=40, seed=100 + b_i)
                pred_all, _, _ = predict_marginalized_gmm(X_m, mb)
                aris.append(adjusted_rand_index(lbl, pred_all))
            ari_boot = float(np.mean(aris))
        sel_rows.append({
            'K': K, 'log_likelihood': round(m['ll'], 1), 'BIC': round(m['bic'], 1),
            'AIC': round(m['aic'], 1), 'norm_entropy': round(m['norm_entropy'], 3),
            'avg_max_post_prob': round(avg_prob, 3), 'min_cluster_pct': round(min_share, 1),
            'bootstrap_ari_5x80pct': round(ari_boot, 3) if not np.isnan(ari_boot) else None,
        })
        print(f"  K={K}: BIC={m['bic']:,.1f}, Entropy={m['norm_entropy']:.3f}, AvgProb={avg_prob:.3f}, MinPct={min_share:.1f}%, BootARI={ari_boot:.3f}" if not np.isnan(ari_boot) else f"  K={K}: BIC={m['bic']:,.1f}, Entropy={m['norm_entropy']:.3f}, AvgProb={avg_prob:.3f}, MinPct={min_share:.1f}%")
    pd.DataFrame(sel_rows).to_csv(TAB_DIR / 'TableS1_model_selection.csv', index=False)
    master['model_selection'] = sel_rows

    # Primary model: K=4, ordered by 28-day mortality ascending (S0 -> S1 -> S2 -> S3)
    m4 = models_m[4]
    raw_m = np.argmax(m4['gamma'], axis=1)
    mimic['raw_c'] = raw_m
    order = mimic.groupby('raw_c')['death_28d'].mean().sort_values().index.tolist()
    remap = {old: new for new, old in enumerate(order)}
    # Reorder m4 parameters cleanly so cluster 0,1,2,3 are permanently ordered S0..S3!
    m4_ord = {
        'mu': m4['mu'][order],
        'var': m4['var'][order],
        'pi': m4['pi'][order],
    }
    mimic['subtype_d1'], mimic['post_prob_d1'], _ = predict_marginalized_gmm(X_m, m4_ord)

    # ----------------------------- 2. External Validation: Direct Projection + De-Novo Agreement -----------------------------
    print("\n=== [2] External Validation on eICU-CRD 2.0 (Direct Projection & De-Novo Agreement) ===")
    eicu['subtype_d1'], eicu['post_prob_d1'], _ = predict_marginalized_gmm(X_e, m4_ord)
    eicu_denovo = fit_marginalized_gmm(X_e, K=4, n_init=4, max_iter=50, seed=42)
    denovo_lbl = np.argmax(eicu_denovo['gamma'], axis=1)
    ari_proj_vs_denovo = adjusted_rand_index(eicu['subtype_d1'], denovo_lbl)

    # Centroid cosine similarity between MIMIC-IV derivation centroids and eICU projected centroids
    eicu_cent = np.zeros((4, len(feat_names)))
    for k in range(4):
        eicu_cent[k] = np.nanmean(X_e[eicu['subtype_d1'] == k], axis=0)
    cos_sims = []
    for k in range(4):
        a, b = m4_ord['mu'][k], eicu_cent[k]
        cos_sims.append(round(float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12)), 3))
    print(f"  eICU Direct Projection AvgMaxPostProb={eicu['post_prob_d1'].mean():.3f} | ARI(Projected vs De-Novo eICU)={ari_proj_vs_denovo:.3f} | Centroid Cosine Sims (S0-S3)={cos_sims}")
    master['external_validation_agreement'] = {
        'eicu_proj_avg_post_prob': round(float(eicu['post_prob_d1'].mean()), 3),
        'ari_projected_vs_denovo': round(ari_proj_vs_denovo, 3),
        'centroid_cosine_sim_s0_s3': cos_sims,
        'mimic_centroids_z': {f'S{k}': {feat_names[j]: round(float(m4_ord['mu'][k, j]), 3) for j in range(len(feat_names))} for k in range(4)},
        'eicu_proj_centroids_z': {f'S{k}': {feat_names[j]: round(float(eicu_cent[k, j]), 3) for j in range(len(feat_names))} for k in range(4)},
    }

    # Build Table 1 (MIMIC-IV) & Table 2 (eICU-CRD Projected)
    def summarize_subtypes_mimic(df):
        rows = []
        for k in range(4):
            g = df[df['subtype_d1'] == k]
            med_iqr = lambda c: f"{g[c].median():.1f} ({g[c].quantile(0.25):.1f}-{g[c].quantile(0.75):.1f})" if g[c].notna().any() else "NA"
            rows.append({
                'Subtype': f'S{k}', 'N': int(len(g)), 'Pct': round(100*len(g)/len(df), 1),
                'Age_med_IQR': med_iqr('age_at_intime'), 'Male_pct': round(100*g['male'].mean(), 1),
                'CVICU_pct': round(100*g['cvicu'].mean(), 1), 'Sepsis_pct': round(100*g['sepsis'].mean(), 1),
                'CHF_pct': round(100*g['chf'].mean(), 1), 'CKD_pct': round(100*g['ckd'].mean(), 1),
                'CVP_obs_pct': round(100*g['cvp_d1'].notna().mean(), 1), 'CVP_med_IQR': med_iqr('cvp_d1'),
                'NTproBNP_med_IQR': med_iqr('ntprobnp'), 'MAP_med_IQR': med_iqr('map_d1'),
                'Lactate_med_IQR': med_iqr('lactate_base'), 'Creat_med_IQR': med_iqr('creat_base_adj'),
                'BUN_Cr_med_IQR': med_iqr('buncr_d1'), 'Hct_med_IQR': med_iqr('hct_base'),
                'Albumin_med_IQR': med_iqr('albumin_base'),
                'UO_mlkgh_med_IQR': f"{g['uo_d1'].median():.2f} ({g['uo_d1'].quantile(0.25):.2f}-{g['uo_d1'].quantile(0.75):.2f})",
                'FB_mlkg_med_IQR': med_iqr('fb_d1'),
                'CXR_Edema_pct': round(100*g['cxr_edema_d1'].mean(), 1),
                'Vasopressor_pct': round(100*g['vaso_any_24h'].mean(), 1),
                'IMV_pct': round(100*g['invasive_vent_24h'].mean(), 1),
                'AKI_7d_pct': round(100*g['aki_7d'].mean(), 1),
                'RRT_7d_pct': round(100*g['rrt_7d'].mean(), 1),
                'ICU_LOS_ge7d_pct': round(100*g['icu_los_7d'].mean(), 1),
                'Hosp_Death_pct': round(100*g['hosp_death'].mean(), 1),
                'Death_28d_pct': round(100*g['death_28d'].mean(), 1),
            })
        return pd.DataFrame(rows)

    def summarize_subtypes_eicu(df):
        rows = []
        for k in range(4):
            g = df[df['subtype_d1'] == k]
            med_iqr = lambda c: f"{g[c].median():.1f} ({g[c].quantile(0.25):.1f}-{g[c].quantile(0.75):.1f})" if g[c].notna().any() else "NA"
            rows.append({
                'Subtype': f'S{k}', 'N': int(len(g)), 'Pct': round(100*len(g)/len(df), 1),
                'Age_med_IQR': med_iqr('age_num'), 'Male_pct': round(100*g['male'].mean(), 1),
                'CardiacICU_pct': round(100*g['cardiac_icu'].mean(), 1), 'Sepsis_pct': round(100*g['sepsis_dx'].mean(), 1),
                'APACHE_IV_med_IQR': med_iqr('apachescore'),
                'CVP_obs_pct': round(100*g['cvp_d1'].notna().mean(), 1), 'CVP_med_IQR': med_iqr('cvp_d1'),
                'PADP_med_IQR': med_iqr('padp_d1'), 'BNP_med_IQR': med_iqr('bnp'),
                'MAP_med_IQR': med_iqr('map_d1'), 'Lactate_med_IQR': med_iqr('lactate_d1'),
                'Creat_med_IQR': med_iqr('creat_d1'), 'BUN_Cr_med_IQR': med_iqr('buncr_d1'),
                'Hct_med_IQR': med_iqr('hct_d1'), 'Albumin_med_IQR': med_iqr('albumin_d1'),
                'Out_mlkgh_med_IQR': f"{g['uo_d1'].median():.2f} ({g['uo_d1'].quantile(0.25):.2f}-{g['uo_d1'].quantile(0.75):.2f})",
                'FB_mlkg_med_IQR': med_iqr('fb_d1'),
                'PF_ratio_med_IQR': med_iqr('pf_ratio_d1'),
                'Vasopressor_pct': round(100*g['vaso_d1'].mean(), 1),
                'IMV_pct': round(100*g['imv_d1'].mean(), 1),
                'ICU_LOS_ge7d_pct': round(100*g['icu_los_7d'].mean(), 1),
                'Hosp_Death_pct': round(100*g['hosp_death'].mean(), 1),
            })
        return pd.DataFrame(rows)

    t1 = summarize_subtypes_mimic(mimic)
    t2 = summarize_subtypes_eicu(eicu)
    t1.to_csv(TAB_DIR / 'Table1_MIMIC_subtypes.csv', index=False)
    t2.to_csv(TAB_DIR / 'Table2_eICU_projected_subtypes.csv', index=False)
    master['table1_mimic'] = t1.to_dict(orient='records')
    master['table2_eicu'] = t2.to_dict(orient='records')
    print("\nMIMIC-IV Subtypes Summary:")
    print(t1[['Subtype', 'N', 'Pct', 'CVP_med_IQR', 'CXR_Edema_pct', 'AKI_7d_pct', 'Death_28d_pct']].to_string(index=False))
    print("\neICU-CRD Projected Subtypes Summary:")
    print(t2[['Subtype', 'N', 'Pct', 'CVP_med_IQR', 'PADP_med_IQR', 'PF_ratio_med_IQR', 'APACHE_IV_med_IQR', 'Hosp_Death_pct']].to_string(index=False))

    # ----------------------------- 3. Missingness & Robustness Sensitivity Analyses -----------------------------
    print("\n=== [3] Missingness & Robustness Sensitivity Analyses ===")
    sens_rows = []
    # (a) Stratified by CVP observed vs unobserved
    for db_name, df_db, out_c in [('MIMIC-IV', mimic, 'death_28d'), ('eICU-CRD', eicu, 'hosp_death')]:
        for has_cvp_val, lbl_str in [(1, 'CVP_Observed'), (0, 'CVP_Unobserved')]:
            sub = df_db[(df_db['cvp_d1'].notna().astype(int) == has_cvp_val)]
            morts = [round(100 * sub.loc[sub['subtype_d1'] == k, out_c].mean(), 1) for k in range(4)]
            sens_rows.append({
                'Analysis': f'{db_name}_{lbl_str}', 'N': int(len(sub)),
                'S0_mort_pct': morts[0], 'S1_mort_pct': morts[1], 'S2_mort_pct': morts[2], 'S3_mort_pct': morts[3],
                'S3_vs_S0_ratio': round(morts[3] / max(morts[0], 0.1), 2),
            })
    # (b) Core-6-feature sensitivity (drop CVP, NTproBNP, Albumin, Lactate -> indices [2, 4, 5, 6, 8, 9])
    core6_idx = [2, 4, 5, 6, 8, 9]
    m4_core6 = fit_marginalized_gmm(X_m[:, core6_idx], K=4, n_init=4, max_iter=50, seed=42)
    ari_core6 = adjusted_rand_index(mimic['subtype_d1'], np.argmax(m4_core6['gamma'], axis=1))
    # (c) Missingness-adjusted S3 vs S0 OR in MIMIC & eICU
    m_covs = ['age_at_intime', 'male', 'cvicu', 'chf', 'ckd', 'liver', 'sepsis', 'shock', 'vaso_any_24h', 'invasive_vent_24h']
    def subtype_or_check(df_db, out_c, cov_c, clust_c=None, add_miss=False):
        s1 = (df_db['subtype_d1'] == 1).astype(float).to_numpy()
        s2 = (df_db['subtype_d1'] == 2).astype(float).to_numpy()
        s3 = (df_db['subtype_d1'] == 3).astype(float).to_numpy()
        c_list = build_cov_matrix(df_db, cov_c)
        if add_miss:
            c_list += build_cov_matrix(df_db, ['n_obs_feats'])
            c_list.append(df_db['cvp_d1'].notna().astype(float).to_numpy())
        X = np.column_stack([np.ones(len(df_db)), s1, s2, s3] + c_list)
        cl = df_db[clust_c].to_numpy() if clust_c else None
        b, se, _, _ = fit_logit_robust(X, df_db[out_c].to_numpy(), cluster_ids=cl)
        return {'S1_vs_S0': or_ci(b[1], se[1]), 'S2_vs_S0': or_ci(b[2], se[2]), 'S3_vs_S0': or_ci(b[3], se[3])}

    m_or_base = subtype_or_check(mimic, 'death_28d', m_covs, add_miss=False)
    m_or_miss = subtype_or_check(mimic, 'death_28d', m_covs, add_miss=True)
    e_covs = ['age_num', 'male', 'cardiac_icu', 'sepsis_dx', 'apachescore', 'vaso_d1', 'imv_d1']
    e_or_base = subtype_or_check(eicu, 'hosp_death', e_covs, clust_c='hospitalid', add_miss=False)
    e_or_miss = subtype_or_check(eicu, 'hosp_death', e_covs, clust_c='hospitalid', add_miss=True)
    print(f"  Core-6-feature ARI vs Full 10-feature: {ari_core6:.3f}")
    print(f"  MIMIC S3 vs S0 28d death OR: Base={m_or_base['S3_vs_S0']['or']} ({m_or_base['S3_vs_S0']['ci_lo']}-{m_or_base['S3_vs_S0']['ci_hi']}) | +MissingnessAdj={m_or_miss['S3_vs_S0']['or']} ({m_or_miss['S3_vs_S0']['ci_lo']}-{m_or_miss['S3_vs_S0']['ci_hi']})")
    print(f"  eICU  S3 vs S0 Hosp death OR: Base={e_or_base['S3_vs_S0']['or']} ({e_or_base['S3_vs_S0']['ci_lo']}-{e_or_base['S3_vs_S0']['ci_hi']}) | +MissingnessAdj={e_or_miss['S3_vs_S0']['or']} ({e_or_miss['S3_vs_S0']['ci_lo']}-{e_or_miss['S3_vs_S0']['ci_hi']})")
    pd.DataFrame(sens_rows).to_csv(TAB_DIR / 'TableS2_missingness_cvp_stratified.csv', index=False)
    master['missingness_sensitivity'] = {
        'cvp_stratified': sens_rows, 'core6_vs_full10_ari': round(ari_core6, 3),
        'mimic_or_base': m_or_base, 'mimic_or_miss_adj': m_or_miss,
        'eicu_or_base': e_or_base, 'eicu_or_miss_adj': e_or_miss,
    }

    # ----------------------------- 4. Dynamic Day 1 -> Day 2 Subtype Transitions & Incremental Value -----------------------------
    print("\n=== [4] Dynamic Day 1 -> Day 2 Subtyping (Full Day-2 Labs + Vitals + I/O) ===")
    def project_day2(df_db, d1_feats, d2_map, ref_stats, los_mask):
        sub = df_db[los_mask].copy().reset_index(drop=True)
        X2 = np.full((len(sub), len(d1_feats)), np.nan, dtype=float)
        for j, (col1, tf) in enumerate(d1_feats):
            if col1 in d2_map and d2_map[col1] in sub.columns:
                v = pd.to_numeric(sub[d2_map[col1]], errors='coerce').to_numpy(dtype=float)
                if tf == 'log1p':
                    v = np.where(~np.isnan(v) & (v >= 0), np.log1p(v), np.nan)
                st = ref_stats[col1]
                v = np.clip(v, st['lo'], st['hi'])
                X2[:, j] = (v - st['mu']) / (st['sd'] + 1e-8)
        has_any = np.sum(~np.isnan(X2), axis=1) >= 2
        sub = sub[has_any].copy().reset_index(drop=True)
        sub['subtype_d2'], sub['post_prob_d2'], _ = predict_marginalized_gmm(X2[has_any], m4_ord)
        # 4 Dynamic Trajectory Phenotypes:
        # 0: Persistently Non-Congested (non-S3 -> non-S3)
        # 1: Early-Resolved Congestion (S3 -> non-S3)
        # 2: New-Onset Congestion (non-S3 -> S3)
        # 3: Persistent Congestion (S3 -> S3)
        s1_hi = (sub['subtype_d1'] == 3)
        s2_hi = (sub['subtype_d2'] == 3)
        sub['traj'] = np.where(~s1_hi & ~s2_hi, 0, np.where(s1_hi & ~s2_hi, 1, np.where(~s1_hi & s2_hi, 2, 3)))
        return sub

    m_d2_map = {'cvp_d1': 'cvp_d2', 'map_d1': 'map_d2', 'lactate_base': 'lactate_d2', 'creat_base_adj': 'creat_d2', 'buncr_d1': 'buncr_d2', 'hct_base': 'hct_d2', 'uo_d1': 'uo_d2', 'fb_d1': 'fb_d2'}
    e_d2_map = {'cvp_d1': 'cvp_d2', 'map_d1': 'map_d2', 'lactate_d1': 'lactate_d2', 'creat_d1': 'creat_d2', 'buncr_d1': 'buncr_d2', 'hct_d1': 'hct_d2', 'uo_d1': 'uo_d2', 'fb_d1': 'fb_d2'}
    mimic_d2 = project_day2(mimic, mimic_feats, m_d2_map, stats_m, mimic['los'] >= 2.0)
    eicu_d2 = project_day2(eicu, eicu_feats, e_d2_map, stats_e, eicu['unitdischargeoffset'] >= 2880)

    traj_labels = {0: 'Persistently_NonCongested', 1: 'Early_Resolved_S3', 2: 'New_Onset_S3', 3: 'Persistent_S3'}
    def analyze_trajectories(df_d2, out_c, cov_c, clust_c=None):
        t_rows = []
        t1 = (df_d2['traj'] == 1).astype(float).to_numpy()
        t2 = (df_d2['traj'] == 2).astype(float).to_numpy()
        t3 = (df_d2['traj'] == 3).astype(float).to_numpy()
        c_list = build_cov_matrix(df_d2, cov_c)
        X = np.column_stack([np.ones(len(df_d2)), t1, t2, t3] + c_list)
        cl = df_d2[clust_c].to_numpy() if clust_c else None
        b, se, cov, _ = fit_logit_robust(X, df_d2[out_c].to_numpy(), cluster_ids=cl)
        ors = {0: {'or': 1.0, 'ci_lo': 1.0, 'ci_hi': 1.0, 'p': None}, 1: or_ci(b[1], se[1]), 2: or_ci(b[2], se[2]), 3: or_ci(b[3], se[3])}
        # Direct head-to-head: Persistent_S3 vs Early_Resolved_S3 (b[3] - b[1])
        v_diff = np.zeros(X.shape[1]); v_diff[3] = 1.0; v_diff[1] = -1.0
        pers_vs_res = lincomb_or_ci(b, cov, v_diff)
        for k in range(4):
            g = df_d2[df_d2['traj'] == k]
            t_rows.append({
                'Trajectory': traj_labels[k], 'N': int(len(g)), 'Pct': round(100*len(g)/len(df_d2), 1),
                'Events': int(g[out_c].sum()), 'Rate_pct': round(100*g[out_c].mean(), 2),
                'Adj_OR': ors[k]['or'], 'CI_lo': ors[k]['ci_lo'], 'CI_hi': ors[k]['ci_hi'], 'P': ors[k]['p'],
            })
        # 4x4 transition matrix
        m4x4 = df_d2.groupby(['subtype_d1', 'subtype_d2']).agg(N=(out_c, 'count'), Events=(out_c, 'sum'), Rate_pct=(out_c, lambda s: round(100*s.mean(), 2))).reset_index()
        return t_rows, pers_vs_res, m4x4

    m_traj_d28, m_pvr_d28, m_4x4 = analyze_trajectories(mimic_d2, 'death_28d', m_covs)
    m_traj_aki, m_pvr_aki, _ = analyze_trajectories(mimic_d2.dropna(subset=['aki_24to7d_incident_kdigo']), 'aki_24to7d_incident_kdigo', m_covs)
    e_traj_mort, e_pvr_mort, e_4x4 = analyze_trajectories(eicu_d2, 'hosp_death', e_covs, clust_c='hospitalid')
    e_traj_los7, e_pvr_los7, _ = analyze_trajectories(eicu_d2, 'icu_los_7d', e_covs, clust_c='hospitalid')

    pd.DataFrame(m_traj_d28).to_csv(TAB_DIR / 'Table3a_MIMIC_dynamic_trajectories_death28d.csv', index=False)
    pd.DataFrame(e_traj_mort).to_csv(TAB_DIR / 'Table3b_eICU_dynamic_trajectories_hospdeath.csv', index=False)
    m_4x4.to_csv(TAB_DIR / 'TableS3a_MIMIC_4x4_transitions.csv', index=False)
    e_4x4.to_csv(TAB_DIR / 'TableS3b_eICU_4x4_transitions.csv', index=False)

    print("MIMIC-IV Dynamic Trajectories (28-day Mortality, N={:,}):".format(len(mimic_d2)))
    print(pd.DataFrame(m_traj_d28).to_string(index=False))
    print(f"  Head-to-head Persistent_S3 vs Early_Resolved_S3: OR={m_pvr_d28['or']} ({m_pvr_d28['ci_lo']}-{m_pvr_d28['ci_hi']}, P={m_pvr_d28['p']})")
    print("\neICU-CRD Dynamic Trajectories (Hospital Mortality, N={:,}, hospital-clustered SE):".format(len(eicu_d2)))
    print(pd.DataFrame(e_traj_mort).to_string(index=False))
    print(f"  Head-to-head Persistent_S3 vs Early_Resolved_S3: OR={e_pvr_mort['or']} ({e_pvr_mort['ci_lo']}-{e_pvr_mort['ci_hi']}, P={e_pvr_mort['p']})")

    # Incremental Prognostic Value (AUROC, Brier, Category-free NRI)
    def eval_incremental(df_d2, out_c, cov_c):
        y = df_d2[out_c].to_numpy(dtype=float)
        base_cols = build_cov_matrix(df_d2, cov_c)
        d1_cols = [(df_d2['subtype_d1'] == k).astype(float).to_numpy() for k in [1, 2, 3]]
        d2_cols = [(df_d2['subtype_d2'] == k).astype(float).to_numpy() for k in [1, 2, 3]]
        X1 = np.column_stack([np.ones(len(df_d2))] + base_cols)
        X2 = np.column_stack([np.ones(len(df_d2))] + base_cols + d1_cols)
        X3 = np.column_stack([np.ones(len(df_d2))] + base_cols + d1_cols + d2_cols)
        _, _, _, p1 = fit_logit_robust(X1, y)
        _, _, _, p2 = fit_logit_robust(X2, y)
        _, _, _, p3 = fit_logit_robust(X3, y)
        def nri_cf(p_old, p_new):
            ev = (y == 1); nev = (y == 0)
            nri_e = float(np.mean(p_new[ev] > p_old[ev]) - np.mean(p_new[ev] < p_old[ev]))
            nri_ne = float(np.mean(p_new[nev] < p_old[nev]) - np.mean(p_new[nev] > p_old[nev]))
            return round(nri_e + nri_ne, 4)
        return {
            'M1_Baseline_AUROC': round(auroc_fast(y, p1), 4), 'M1_Brier': round(float(np.mean((y - p1)**2)), 4),
            'M2_PlusD1_AUROC': round(auroc_fast(y, p2), 4), 'M2_Brier': round(float(np.mean((y - p2)**2)), 4),
            'M2_vs_M1_NRI': nri_cf(p1, p2),
            'M3_PlusD1D2_AUROC': round(auroc_fast(y, p3), 4), 'M3_Brier': round(float(np.mean((y - p3)**2)), 4),
            'M3_vs_M1_NRI': nri_cf(p1, p3), 'M3_vs_M2_NRI': nri_cf(p2, p3),
        }

    inc_m = eval_incremental(mimic_d2, 'death_28d', m_covs)
    inc_e = eval_incremental(eicu_d2, 'hosp_death', e_covs)
    print("\nIncremental Prognostic Value:")
    print("  MIMIC-IV:", inc_m)
    print("  eICU-CRD:", inc_e)
    pd.DataFrame([{'Database': 'MIMIC-IV', **inc_m}, {'Database': 'eICU-CRD', **inc_e}]).to_csv(TAB_DIR / 'TableS4_incremental_discrimination.csv', index=False)
    master['dynamic_trajectories'] = {
        'mimic_death28d': m_traj_d28, 'mimic_pers_vs_res_death28d': m_pvr_d28,
        'mimic_aki24_7d': m_traj_aki, 'mimic_pers_vs_res_aki': m_pvr_aki,
        'eicu_hosp_death': e_traj_mort, 'eicu_pers_vs_res_death': e_pvr_mort,
        'eicu_icu_los7d': e_traj_los7, 'eicu_pers_vs_res_los7d': e_pvr_los7,
        'incremental_mimic': inc_m, 'incremental_eicu': inc_e,
    }

    # ----------------------------- 5. Fluid Treatment Heterogeneity (HTE: Multiplicative OR + Additive ARD + Negative Balance + Furosemide) -----------------------------
    print("\n=== [5] Fluid Treatment Heterogeneity (Continuous Balance, Negative Balance & Furosemide) ===")
    def run_fluid_hte_full(df_in, exp_col, out_c, cov_c, clust_c=None):
        sub = df_in.dropna(subset=[exp_col, out_c, 'subtype_d1']).copy()
        e = sub[exp_col].to_numpy(dtype=float)
        y = sub[out_c].to_numpy(dtype=float)
        s1 = (sub['subtype_d1'] == 1).astype(float).to_numpy()
        s2 = (sub['subtype_d1'] == 2).astype(float).to_numpy()
        s3 = (sub['subtype_d1'] == 3).astype(float).to_numpy()
        c_list = build_cov_matrix(sub, cov_c)
        X = np.column_stack([np.ones(len(sub)), e, s1, s2, s3, e*s1, e*s2, e*s3] + c_list)
        cl = sub[clust_c].to_numpy() if clust_c else None
        b, se, cov, _ = fit_logit_robust(X, y, cluster_ids=cl)
        p_dim = X.shape[1]
        v0 = np.zeros(p_dim); v0[1] = 1.0
        v1 = np.zeros(p_dim); v1[1] = 1.0; v1[5] = 1.0
        v2 = np.zeros(p_dim); v2[1] = 1.0; v2[6] = 1.0
        v3 = np.zeros(p_dim); v3[1] = 1.0; v3[7] = 1.0

        # G-computation Marginal Standardization: Absolute Risk at exp=0 vs exp=1 (+1 L/day) inside each subtype!
        ard_res = {}
        for k in range(4):
            idx_k = (sub['subtype_d1'].to_numpy() == k)
            Xk0 = X[idx_k].copy(); Xk1 = X[idx_k].copy()
            # Set exposure=0 vs exposure=1 and corresponding interaction terms
            Xk0[:, 1] = 0.0; Xk0[:, 5] = 0.0; Xk0[:, 6] = 0.0; Xk0[:, 7] = 0.0
            Xk1[:, 1] = 1.0; Xk1[:, 5] = float(k == 1); Xk1[:, 6] = float(k == 2); Xk1[:, 7] = float(k == 3)
            p0 = 1.0 / (1.0 + np.exp(-np.clip(Xk0 @ b, -25, 25)))
            p1 = 1.0 / (1.0 + np.exp(-np.clip(Xk1 @ b, -25, 25)))
            ard_pct = 100.0 * float(np.mean(p1 - p0))
            # Delta-method SE for marginal ARD
            grad = np.mean((p1 * (1.0 - p1))[:, None] * Xk1 - (p0 * (1.0 - p0))[:, None] * Xk0, axis=0)
            ard_se = 100.0 * float(np.sqrt(max(float(grad @ cov @ grad), 1e-18)))
            ard_res[f'S{k}'] = {
                'risk_at_0_pct': round(100.0 * float(np.mean(p0)), 2),
                'risk_at_1_pct': round(100.0 * float(np.mean(p1)), 2),
                'ard_pct': round(ard_pct, 2),
                'ard_ci_lo': round(ard_pct - 1.96 * ard_se, 2),
                'ard_ci_hi': round(ard_pct + 1.96 * ard_se, 2),
            }
        return {
            'n': int(len(sub)), 'events': int(y.sum()),
            'or_s0': lincomb_or_ci(b, cov, v0), 'or_s1': lincomb_or_ci(b, cov, v1),
            'or_s2': lincomb_or_ci(b, cov, v2), 'or_s3': lincomb_or_ci(b, cov, v3),
            'ror_s1_vs_s0': or_ci(b[5], se[5]), 'ror_s2_vs_s0': or_ci(b[6], se[6]), 'ror_s3_vs_s0': or_ci(b[7], se[7]),
            'marginal_ard_0_to_1': ard_res,
        }

    m_hte_df = mimic[(mimic['los'] >= 2.0) & mimic['fb24_72_L_day'].between(-5.0, 10.0)].copy()
    e_hte_df = eicu[(eicu['unitdischargeoffset'] >= 2880) & eicu['fb24_48_L'].between(-5.0, 10.0)].copy()

    # Negative balance indicator (< -0.5 L/day vs >= -0.5 L/day)
    m_hte_df['neg_bal'] = (m_hte_df['fb24_72_L_day'] < -0.5).astype(float)
    e_hte_df['neg_bal'] = (e_hte_df['fb24_48_L'] < -0.5).astype(float)

    hte_m_cont_d28 = run_fluid_hte_full(m_hte_df, 'fb24_72_L_day', 'death_28d', m_covs)
    hte_m_cont_aki = run_fluid_hte_full(m_hte_df, 'fb24_72_L_day', 'aki_24to7d_incident_kdigo', m_covs)
    hte_e_cont_mort = run_fluid_hte_full(e_hte_df, 'fb24_48_L', 'hosp_death', e_covs, clust_c='hospitalid')

    hte_m_neg_d28 = run_fluid_hte_full(m_hte_df, 'neg_bal', 'death_28d', m_covs)
    hte_e_neg_mort = run_fluid_hte_full(e_hte_df, 'neg_bal', 'hosp_death', e_covs, clust_c='hospitalid')

    hte_m_furo_d28 = run_fluid_hte_full(m_hte_df, 'furosemide_24_48h', 'death_28d', m_covs)
    hte_e_furo_mort = run_fluid_hte_full(e_hte_df, 'furosemide_24_48h', 'hosp_death', e_covs, clust_c='hospitalid')

    print("  [MIMIC-IV +1 L/day Net IV Balance -> 28d Mortality ARD by Subtype]:")
    for k in range(4):
        a = hte_m_cont_d28['marginal_ard_0_to_1'][f'S{k}']
        o = hte_m_cont_d28[f'or_s{k}']
        print(f"    S{k}: OR={o['or']:.3f} ({o['ci_lo']:.3f}-{o['ci_hi']:.3f}) | ARD={a['ard_pct']:+.2f}% ({a['ard_ci_lo']:+.2f}% to {a['ard_ci_hi']:+.2f}%) [0L={a['risk_at_0_pct']:.1f}% -> 1L={a['risk_at_1_pct']:.1f}%]")
    print("  [eICU-CRD +1 L Net Balance (24-48h) -> Hosp Mortality ARD by Subtype]:")
    for k in range(4):
        a = hte_e_cont_mort['marginal_ard_0_to_1'][f'S{k}']
        o = hte_e_cont_mort[f'or_s{k}']
        print(f"    S{k}: OR={o['or']:.3f} ({o['ci_lo']:.3f}-{o['ci_hi']:.3f}) | ARD={a['ard_pct']:+.2f}% ({a['ard_ci_lo']:+.2f}% to {a['ard_ci_hi']:+.2f}%) [0L={a['risk_at_0_pct']:.1f}% -> 1L={a['risk_at_1_pct']:.1f}%]")
    print("  [Negative Balance (< -0.5 L/day) -> Mortality]:")
    print("    MIMIC S0 vs S3 OR:", hte_m_neg_d28['or_s0'], "|", hte_m_neg_d28['or_s3'], "| ROR:", hte_m_neg_d28['ror_s3_vs_s0'])
    print("    MIMIC S0 vs S3 ARD:", hte_m_neg_d28['marginal_ard_0_to_1']['S0']['ard_pct'], "% vs", hte_m_neg_d28['marginal_ard_0_to_1']['S3']['ard_pct'], "%")
    print("    eICU  S0 vs S3 OR:", hte_e_neg_mort['or_s0'], "|", hte_e_neg_mort['or_s3'], "| ROR:", hte_e_neg_mort['ror_s3_vs_s0'])
    print("    eICU  S0 vs S3 ARD:", hte_e_neg_mort['marginal_ard_0_to_1']['S0']['ard_pct'], "% vs", hte_e_neg_mort['marginal_ard_0_to_1']['S3']['ard_pct'], "%")
    print("  [Furosemide (24-48h) -> Mortality]:")
    print("    MIMIC S0 vs S3 OR:", hte_m_furo_d28['or_s0'], "|", hte_m_furo_d28['or_s3'], "| ROR:", hte_m_furo_d28['ror_s3_vs_s0'])
    print("    eICU  S0 vs S3 OR:", hte_e_furo_mort['or_s0'], "|", hte_e_furo_mort['or_s3'], "| ROR:", hte_e_furo_mort['ror_s3_vs_s0'])

    master['fluid_hte'] = {
        'mimic_cont_death28d': hte_m_cont_d28, 'mimic_cont_aki24_7d': hte_m_cont_aki,
        'eicu_cont_hosp_death': hte_e_cont_mort,
        'mimic_negbal_death28d': hte_m_neg_d28, 'eicu_negbal_hosp_death': hte_e_neg_mort,
        'mimic_furo_death28d': hte_m_furo_d28, 'eicu_furo_hosp_death': hte_e_furo_mort,
    }

    # Save Table 4 (Fluid HTE summary)
    t4_rows = []
    for db_n, exp_n, res in [
        ('MIMIC-IV', 'Net_Balance_+1L_day', hte_m_cont_d28),
        ('eICU-CRD', 'Net_Balance_+1L_24_48h', hte_e_cont_mort),
        ('MIMIC-IV', 'Negative_Balance_lt_neg0.5L', hte_m_neg_d28),
        ('eICU-CRD', 'Negative_Balance_lt_neg0.5L', hte_e_neg_mort),
        ('MIMIC-IV', 'Furosemide_24_48h', hte_m_furo_d28),
        ('eICU-CRD', 'Furosemide_24_48h', hte_e_furo_mort),
    ]:
        for k in range(4):
            o = res[f'or_s{k}']
            a = res['marginal_ard_0_to_1'][f'S{k}']
            t4_rows.append({
                'Database': db_n, 'Exposure': exp_n, 'Subtype': f'S{k}',
                'OR': o['or'], 'OR_CI_lo': o['ci_lo'], 'OR_CI_hi': o['ci_hi'], 'OR_P': o['p'],
                'Risk0_pct': a['risk_at_0_pct'], 'Risk1_pct': a['risk_at_1_pct'],
                'ARD_pct': a['ard_pct'], 'ARD_CI_lo': a['ard_ci_lo'], 'ARD_CI_hi': a['ard_ci_hi'],
                'ROR_vs_S0': res[f'ror_s{k}_vs_s0']['or'] if k > 0 else 1.0,
                'ROR_P': res[f'ror_s{k}_vs_s0']['p'] if k > 0 else None,
            })
    pd.DataFrame(t4_rows).to_csv(TAB_DIR / 'Table4_fluid_HTE_dualDB.csv', index=False)

    # ----------------------------- 6. Bedside Bolus Hemodynamic Response (No Vasopressor Escalation) -----------------------------
    bol = mimic[mimic['map_pre_bol'].notna() & mimic['map_post_bol'].notna() & (mimic['vaso_new_after_bol'] == 0)].copy()
    bol['dmap_pct'] = 100.0 * (bol['map_post_bol'] - bol['map_pre_bol']) / bol['map_pre_bol']
    bol['resp10'] = (bol['dmap_pct'] >= 10.0).astype(int)
    bol['resp5mm'] = ((bol['map_post_bol'] - bol['map_pre_bol']) >= 5.0).astype(int)
    # Adjusted for pre-bolus MAP
    s1 = (bol['subtype_d1'] == 1).astype(float).to_numpy()
    s2 = (bol['subtype_d1'] == 2).astype(float).to_numpy()
    s3 = (bol['subtype_d1'] == 3).astype(float).to_numpy()
    X_b = np.column_stack([np.ones(len(bol)), s1, s2, s3] + build_cov_matrix(bol, ['map_pre_bol', 'age_at_intime', 'male', 'cvicu']))
    bb, seb, _, _ = fit_logit_robust(X_b, bol['resp10'].to_numpy())
    fr_rows = []
    for k in range(4):
        g = bol[bol['subtype_d1'] == k]
        o = {'or': 1.0, 'ci_lo': 1.0, 'ci_hi': 1.0, 'p': None} if k == 0 else or_ci(bb[k], seb[k])
        fr_rows.append({
            'Subtype': f'S{k}', 'N_clean_bolus': int(len(g)), 'Pre_MAP_med': round(float(g['map_pre_bol'].median()), 1),
            'Resp_dMAP_ge10pct': round(100*g['resp10'].mean(), 1), 'Resp_dMAP_ge5mmHg': round(100*g['resp5mm'].mean(), 1),
            'Adj_OR_resp10': o['or'], 'CI_lo': o['ci_lo'], 'CI_hi': o['ci_hi'], 'P': o['p'],
        })
    pd.DataFrame(fr_rows).to_csv(TAB_DIR / 'TableS6_bolus_responsiveness.csv', index=False)
    master['bolus_responsiveness'] = fr_rows
    print("\n=== [6] Clean Bolus Hemodynamic Response (no vaso escalation, N={:,}) ===".format(len(bol)))
    print(pd.DataFrame(fr_rows).to_string(index=False))

    # ----------------------------- 7. Clinical Subgroups (Dual-DB) -----------------------------
    sub_rows = []
    def add_subgroup(db_n, sub_n, df_sub, out_c, cov_c, clust_c=None):
        if len(df_sub) < 200 or df_sub[out_c].sum() < 20:
            return
        res = subtype_or_check(df_sub, out_c, cov_c, clust_c=clust_c)
        sub_rows.append({
            'Database': db_n, 'Subgroup': sub_n, 'N': int(len(df_sub)), 'Events': int(df_sub[out_c].sum()),
            'S0_mort_pct': round(100*df_sub.loc[df_sub['subtype_d1']==0, out_c].mean(), 1),
            'S3_mort_pct': round(100*df_sub.loc[df_sub['subtype_d1']==3, out_c].mean(), 1),
            'S3_vs_S0_OR': res['S3_vs_S0']['or'], 'CI_lo': res['S3_vs_S0']['ci_lo'], 'CI_hi': res['S3_vs_S0']['ci_hi'], 'P': res['S3_vs_S0']['p'],
        })

    for sn, mask in [
        ('Sepsis', mimic['sepsis'] == 1), ('Non-Sepsis', mimic['sepsis'] == 0),
        ('Cardiac/CVICU', mimic['cardiac_icu'] == 1), ('Non-Cardiac ICU', mimic['cardiac_icu'] == 0),
        ('Vasopressor', mimic['vaso_any_24h'] == 1), ('No Vasopressor', mimic['vaso_any_24h'] == 0),
        ('Invasive MV', mimic['invasive_vent_24h'] == 1), ('Non-IMV', mimic['invasive_vent_24h'] == 0),
        ('Age >= 65', mimic['age_at_intime'] >= 65), ('Age < 65', mimic['age_at_intime'] < 65),
        ('CKD', mimic['ckd'] == 1), ('No CKD', mimic['ckd'] == 0),
    ]:
        add_subgroup('MIMIC-IV', sn, mimic[mask], 'death_28d', m_covs)

    for sn, mask in [
        ('Sepsis', eicu['sepsis_dx'] == 1), ('Non-Sepsis', eicu['sepsis_dx'] == 0),
        ('Cardiac ICU', eicu['cardiac_icu'] == 1), ('Non-Cardiac ICU', eicu['cardiac_icu'] == 0),
        ('Vasopressor', eicu['vaso_d1'] == 1), ('No Vasopressor', eicu['vaso_d1'] == 0),
        ('Invasive MV', eicu['imv_d1'] == 1), ('Non-IMV', eicu['imv_d1'] == 0),
        ('Age >= 65', eicu['age_num'] >= 65), ('Age < 65', eicu['age_num'] < 65),
    ]:
        add_subgroup('eICU-CRD', sn, eicu[mask], 'hosp_death', e_covs, clust_c='hospitalid')

    pd.DataFrame(sub_rows).to_csv(TAB_DIR / 'TableS7_subgroups_dualDB.csv', index=False)
    master['subgroups'] = sub_rows
    print("\n=== [7] Subgroups Complete ({} rows saved) ===".format(len(sub_rows)))

    # Save master JSON
    (OUT_DIR / 'master_results.json').write_text(json.dumps(master, indent=2, ensure_ascii=False))
    print(f"\nALL ANALYSES COMPLETE! Master JSON saved to {OUT_DIR / 'master_results.json'}")


if __name__ == '__main__':
    main()
