#!/usr/bin/env python3
"""
Generate Publication-Grade (300 DPI) 5-Database Transatlantic Figures for
Intensive Care Medicine (ICM):
  - Fig 1: 5-Database Transatlantic Phenotypic Architecture & Zero-Refit Validation
  - Fig 2: 5-Database Dynamic Day 1 -> Day 2 Trajectories, Meta-Analysis & Incremental NRI
  - Fig 3: 4-Database Causal Overlap-Weighted Active Decongestion HTE & Pooled Meta-Analysis
  - Fig 4: Clean Bolus Responsiveness, LOFO Ablation, Sensitivity & Subgroups (carried over)
"""
import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np
import pandas as pd
from _paths import FIGURE_DIR, RESULTS_DIR

CC_DIR = RESULTS_DIR
OUT_DIR = RESULTS_DIR
FIG_DIR = FIGURE_DIR
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Clean Nature / ICM palette
C_S0 = "#2B6CB0"   # Steel Blue (Normovolemic)
C_S1 = "#2F855A"   # Emerald Green (High-Output/Decongesting)
C_S2 = "#D69E2E"   # Amber Gold (Vasodilated/Hemodiluted)
C_S3 = "#C53030"   # Deep Crimson (Congested-Cardiorenal)
C_NAVY = "#1A365D"
C_SLATE = "#4A5568"
C_LIGHT = "#EDF2F7"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 9.0,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.2,
    "axes.labelweight": "bold",
    "xtick.labelsize": 8.4,
    "ytick.labelsize": 8.4,
    "legend.fontsize": 8.0,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def load_data():
    m_dual = json.loads((CC_DIR / "master_results.json").read_text())
    s_dual = json.loads((CC_DIR / "sensitivity_results.json").read_text())
    m_5db = json.loads((OUT_DIR / "master_5db_results.json").read_text())
    return m_dual, s_dual, m_5db


# ==============================================================================
# FIG 1: 5-Database Transatlantic Profiles, Zero-Refit Cosine & External Validators
# ==============================================================================
def make_fig1(m_dual, m_5db):
    fig = plt.figure(figsize=(13.6, 9.6), dpi=300)
    gs = gridspec.GridSpec(2, 2, hspace=0.38, wspace=0.40, left=0.10, right=0.97, top=0.92, bottom=0.08)

    # Panel A: MIMIC-IV 10-indicator Z-score heatmap + 4-External-DB Zero-Refit Cosine Matrix
    gs_a = gridspec.GridSpecFromSubplotSpec(1, 2, subplot_spec=gs[0, 0], width_ratios=[2.3, 1.15], wspace=0.10)
    ax_h = fig.add_subplot(gs_a[0])
    ax_c = fig.add_subplot(gs_a[1])

    feats = ["CVP", "Natriuretic_Peptide", "MAP", "Lactate", "Creatinine",
             "BUN_Cr_Ratio", "Hematocrit", "Albumin", "Urine_Output", "Net_Fluid_Balance"]
    feat_lbls = ["CVP", "NT-proBNP/BNP", "MAP", "Lactate", "Creatinine",
                 "BUN/Cr", "Hematocrit", "Albumin", "Urine Output", "Net Balance"]
    z_mat = np.array([[m_dual["external_validation_agreement"]["mimic_centroids_z"][f"S{k}"][f] for f in feats] for k in range(4)])

    im = ax_h.imshow(z_mat.T, cmap="RdBu_r", vmin=-1.3, vmax=1.3, aspect="auto")
    ax_h.set_xticks(range(4))
    ax_h.set_xticklabels(["S0", "S1", "S2", "S3"], fontweight="bold")
    ax_h.set_yticks(range(10))
    ax_h.set_yticklabels(feat_lbls)
    ax_h.set_title("a  MIMIC-IV Derivation Centroids (Z)", loc="left", pad=8, color=C_NAVY)
    for i in range(10):
        for j in range(4):
            val = z_mat[j, i]
            ax_h.text(j, i, f"{val:+.2f}", ha="center", va="center", fontsize=7.2,
                      color="white" if abs(val) > 0.72 else "#1A202C", fontweight="bold" if abs(val) > 0.5 else "normal")

    # Zero-refit cosine matrix (4 subtypes x 4 external DBs)
    cos_mat = np.array([
        m_dual["external_validation_agreement"]["centroid_cosine_sim_s0_s3"],
        m_5db["NWICU"]["centroid_cosine_sim"],
        m_5db["SICdb"]["centroid_cosine_sim"],
        m_5db["HiRID"]["centroid_cosine_sim"],
    ]).T  # shape (4 subtypes, 4 ext DBs)
    ax_c.imshow(cos_mat, cmap="YlGn", vmin=0.60, vmax=1.0, aspect="auto")
    ax_c.set_xticks(range(4))
    ax_c.set_xticklabels(["eICU\n(US)", "NWICU\n(US*)", "SICdb\n(AT)", "HiRID\n(CH)"], fontsize=7.5, fontweight="bold")
    ax_c.set_yticks(range(4))
    ax_c.set_yticklabels(["S0", "S1", "S2", "S3"], fontweight="bold")
    ax_c.set_title("Zero-Refit Cosine", loc="left", pad=8, color=C_NAVY, fontsize=9.5)
    for i in range(4):
        for j in range(4):
            v = cos_mat[i, j]
            ax_c.text(j, i, f"{v:.3f}", ha="center", va="center", fontsize=7.4,
                      color="white" if v > 0.88 else "#1A202C", fontweight="bold")
    ax_c.set_xlabel("*7/10 indicators (no CVP/UO/FB)", fontsize=7.2, color=C_SLATE, labelpad=4)

    # Panel B: 5-Database Subtype Prevalence Stacked Horizontal Bars
    ax_b = fig.add_subplot(gs[0, 1])
    db_names = [
        f"MIMIC-IV (US, Deriv.)\nN = 50,255 | P = 0.800",
        f"eICU-CRD (US, 206 Hosp.)\nN = 95,412 | P = 0.798",
        f"NWICU (US, 7/10 Feat.)\nN = {m_5db['NWICU']['analytic_n']:,} | P = {m_5db['NWICU']['avg_max_post_prob']:.3f}",
        f"SICdb (Austria)\nN = {m_5db['SICdb']['analytic_n']:,} | P = {m_5db['SICdb']['avg_max_post_prob']:.3f}",
        f"HiRID (Switzerland)\nN = {m_5db['HiRID']['analytic_n']:,} | P = {m_5db['HiRID']['avg_max_post_prob']:.3f}",
    ]
    prev = np.array([
        [r["Pct"] for r in m_dual["table1_mimic"]],
        [r["Pct"] for r in m_dual["table2_eicu"]],
        [r["Pct"] for r in m_5db["NWICU"]["subtypes"]],
        [r["Pct"] for r in m_5db["SICdb"]["subtypes"]],
        [r["Pct"] for r in m_5db["HiRID"]["subtypes"]],
    ])
    y_pos = np.arange(5)[::-1]
    colors = [C_S0, C_S1, C_S2, C_S3]
    lbls = ["S0 Normovolemic", "S1 High-Output", "S2 Vasodilated", "S3 Congested-Cardiorenal"]
    left = np.zeros(5)
    for k in range(4):
        ax_b.barh(y_pos, prev[:, k], left=left, height=0.58, color=colors[k], edgecolor="white", linewidth=1.0, label=lbls[k])
        for i in range(5):
            if prev[i, k] >= 6.0:
                ax_b.text(left[i] + prev[i, k] / 2.0, y_pos[i], f"{prev[i, k]:.1f}%", ha="center", va="center",
                          color="white", fontsize=7.8, fontweight="bold")
        left += prev[:, k]
    ax_b.set_yticks(y_pos)
    ax_b.set_yticklabels(db_names, fontsize=8.0)
    ax_b.set_xlim(0, 100)
    ax_b.set_xlabel("Subtype Prevalence (%)")
    ax_b.set_title("b  Zero-Refit Subtype Prevalence Across 5 Databases (N = 194,044)", loc="left", pad=8, color=C_NAVY)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, frameon=False, fontsize=7.8)

    # Panel C: 5-Database Mortality Gradients across S0 -> S1 -> S2 -> S3
    ax_c2 = fig.add_subplot(gs[1, 0])
    morts = {
        "MIMIC-IV (28-d, US)": [r["Death_28d_pct"] for r in m_dual["table1_mimic"]],
        "eICU-CRD (Hosp., US)": [r["Hosp_Death_pct"] for r in m_dual["table2_eicu"]],
        "NWICU (28-d, US)": [r["Mort_pct"] for r in m_5db["NWICU"]["subtypes"]],
        "SICdb (28-d, AT)": [r["Mort_pct"] for r in m_5db["SICdb"]["subtypes"]],
        "HiRID (ICU, CH)": [r["Mort_pct"] for r in m_5db["HiRID"]["subtypes"]],
    }
    db_cols = [C_NAVY, "#3182CE", "#805AD5", "#C53030", "#2F855A"]
    markers = ["o", "s", "^", "D", "P"]
    x_k = np.arange(4)
    for (name, vals), col, mk in zip(morts.items(), db_cols, markers):
        ax_c2.plot(x_k, vals, marker=mk, color=col, linewidth=2.0, markersize=6.5, label=name)
        ax_c2.text(3.07, vals[3], f"{vals[3]:.1f}%", va="center", fontsize=7.6, color=col, fontweight="bold")
    ax_c2.set_xticks(x_k)
    ax_c2.set_xticklabels(["S0\nNormovolemic", "S1\nHigh-Output", "S2\nVasodilated", "S3\nCongested"], fontweight="bold")
    ax_c2.set_xlim(-0.2, 3.55)
    ax_c2.set_ylim(0, 32)
    ax_c2.set_ylabel("Crude Mortality (%)")
    ax_c2.grid(axis="y", linestyle="--", alpha=0.35)
    ax_c2.set_title("c  Mortality Stratification Across All 5 International Cohorts", loc="left", pad=8, color=C_NAVY)
    ax_c2.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=7.6)

    # Panel D: Transatlantic External Organ Validators (S0 vs S3 Dumbbell Plot)
    ax_d = fig.add_subplot(gs[1, 1])
    sic_s = {r["Subtype"]: r for r in m_5db["SICdb"]["subtypes"]}
    mim_s = {r["Subtype"]: r for r in m_dual["table1_mimic"]}
    eic_s = {r["Subtype"]: r for r in m_dual["table2_eicu"]}
    validators = [
        ("SICdb (AT): KDIGO AKI-168 h (%)", sic_s["S0"]["AKI168_pct"], sic_s["S3"]["AKI168_pct"]),
        ("MIMIC-IV (US): 7-d KDIGO AKI (%)", mim_s["S0"]["AKI_7d_pct"], mim_s["S3"]["AKI_7d_pct"]),
        ("MIMIC-IV (US): CXR Pulm. Edema (%)", mim_s["S0"]["CXR_Edema_pct"], mim_s["S3"]["CXR_Edema_pct"]),
        ("eICU-CRD (US): APACHE IV (pts)", float(eic_s["S0"]["APACHE_IV_med_IQR"].split(" ")[0]), float(eic_s["S3"]["APACHE_IV_med_IQR"].split(" ")[0])),
        ("SICdb (AT): SAPS-3 Score (pts)", sic_s["S0"]["SAPS3_med"], sic_s["S3"]["SAPS3_med"]),
        ("SICdb (AT): PAP Diastolic (mmHg)", sic_s["S0"]["PAPD_med"], sic_s["S3"]["PAPD_med"]),
        ("SICdb (AT): CRRT Use (%)", sic_s["S0"]["CRRT_pct"], sic_s["S3"]["CRRT_pct"]),
        ("MIMIC-IV (US): 7-d RRT Use (%)", mim_s["S0"]["RRT_7d_pct"], mim_s["S3"]["RRT_7d_pct"]),
    ]
    yv = np.arange(len(validators))[::-1]
    for idx, (lbl, v0, v3) in enumerate(validators):
        y = yv[idx]
        ax_d.plot([v0, v3], [y, y], color="#CBD5E0", linewidth=2.6, zorder=1)
        ax_d.scatter([v0], [y], color=C_S0, s=55, zorder=3, label="S0 Normovolemic" if idx == 0 else "")
        ax_d.scatter([v3], [y], color=C_S3, s=62, zorder=3, label="S3 Congested-Cardiorenal" if idx == 0 else "")
        ax_d.text(v0 - 1.5, y, f"{v0:.1f}", ha="right", va="center", fontsize=7.3, color=C_S0, fontweight="bold")
        ax_d.text(v3 + 1.5, y, f"{v3:.1f}", ha="left", va="center", fontsize=7.3, color=C_S3, fontweight="bold")
    ax_d.set_yticks(yv)
    ax_d.set_yticklabels([v[0] for v in validators], fontsize=8.0)
    ax_d.set_xlim(-8, 92)
    ax_d.set_xlabel("Validator Value (% or Score / mmHg)")
    ax_d.grid(axis="x", linestyle="--", alpha=0.35)
    ax_d.set_title("d  Independent External Organ & Congestion Validators (US & Europe)", loc="left", pad=8, color=C_NAVY)
    ax_d.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=7.8)

    fig.suptitle("Transatlantic Zero-Refit Validation of Dynamic Volume Subtypes Across 5 ICU Databases (N = 194,044)",
                 fontsize=12.5, fontweight="bold", color=C_NAVY, y=0.975)
    out_p = FIG_DIR / "Fig1_5DB_Transatlantic_Profiles_and_Validation.png"
    fig.savefig(out_p, dpi=300)
    plt.close(fig)
    return out_p


# ==============================================================================
# FIG 2: 5-Database Dynamic Day 1 -> Day 2 Trajectories, Meta-Analysis & NRI
# ==============================================================================
def make_fig2(m_dual, m_5db):
    fig = plt.figure(figsize=(13.6, 9.2), dpi=300)
    gs = gridspec.GridSpec(2, 2, hspace=0.38, wspace=0.38, left=0.14, right=0.97, top=0.91, bottom=0.08)

    # Panel A: 5-DB Trajectory Mortality Rates (Grouped Bars)
    ax_a = fig.add_subplot(gs[0, 0])
    dbs = ["MIMIC-IV\n(US)", "eICU-CRD\n(US)", "NWICU\n(US)", "SICdb\n(AT)", "HiRID\n(CH)"]
    traj_m = np.array([
        [r["Rate_pct"] for r in m_dual["dynamic_trajectories"]["mimic_death28d"]],
        [r["Rate_pct"] for r in m_dual["dynamic_trajectories"]["eicu_hosp_death"]],
        [r["Mort_pct"] for r in m_5db["NWICU"]["dynamic_trajectories"]],
        [r["Mort_pct"] for r in m_5db["SICdb"]["dynamic_trajectories"]],
        [r["Mort_pct"] for r in m_5db["HiRID"]["dynamic_trajectories"]],
    ])
    x = np.arange(5)
    w = 0.19
    t_cols = ["#4A90E2", "#38A169", "#DD6B20", "#C53030"]
    t_lbls = ["Persistently Non-Congested", "Early-Resolved S3", "New-Onset S3", "Persistent S3"]
    for k in range(4):
        bars = ax_a.bar(x + (k - 1.5) * w, traj_m[:, k], width=w, color=t_cols[k], edgecolor="white", label=t_lbls[k])
        if k in (1, 3):
            for b in bars:
                h = b.get_height()
                ax_a.text(b.get_x() + b.get_width() / 2, h + 0.5, f"{h:.0f}%", ha="center", va="bottom", fontsize=6.8,
                          color=t_cols[k], fontweight="bold")
    ax_a.set_xticks(x)
    ax_a.set_xticklabels(dbs, fontweight="bold")
    ax_a.set_ylim(0, 41)
    ax_a.set_ylabel("Crude Mortality (%)")
    ax_a.grid(axis="y", linestyle="--", alpha=0.35)
    ax_a.set_title("a  Day 1 to Day 2 Trajectory Mortality Across 5 Databases (N = 111,512)", loc="left", pad=8, color=C_NAVY)
    ax_a.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=7.3, ncol=2)

    # Helper for forest plots
    def draw_or_forest(ax, rows, pooled, title, xlim=(0.8, 6.2)):
        y_pos = np.arange(len(rows) + 1)[::-1]
        ax.axvline(1.0, color="#718096", linestyle="--", linewidth=1.1)
        for i, (lbl, or_v, lo, hi, col) in enumerate(rows):
            y = y_pos[i]
            ax.errorbar(or_v, y, xerr=[[or_v - lo], [hi - or_v]], fmt="s", color=col,
                        ecolor=col, elinewidth=1.8, capsize=3.5, markersize=6.2, zorder=3)
            ax.text(xlim[1] * 0.99, y, f"{or_v:.2f} ({lo:.2f}–{hi:.2f})", ha="right", va="center",
                    fontsize=7.8, fontweight="bold", color=col)
        # Pooled diamond
        yp = y_pos[-1]
        po, plo, phi = pooled["pooled_or"], pooled["ci_lo"], pooled["ci_hi"]
        ax.fill([plo, po, phi, po], [yp, yp + 0.24, yp, yp - 0.24], color=C_NAVY, alpha=0.9, zorder=4)
        ax.text(xlim[1] * 0.99, yp, f"{po:.2f} ({plo:.2f}–{phi:.2f})", ha="right", va="center",
                fontsize=8.2, fontweight="bold", color=C_NAVY)
        ax.axhline(0.5, color="#CBD5E0", linewidth=0.9)
        ax.set_xscale("log")
        ax.set_xlim(xlim)
        ax.set_xticks([1.0, 1.5, 2.0, 3.0, 4.5])
        ax.xaxis.set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_yticks(y_pos)
        ax.set_yticklabels([r[0] for r in rows] + [f"Pooled RE (5 DBs)\nI² = {pooled['I2_pct']:.0f}%, P < 0.001"], fontsize=8.0)
        ax.set_xlabel("Adjusted Mortality Odds Ratio (log scale)")
        ax.set_title(title, loc="left", pad=8, color=C_NAVY)
        ax.grid(axis="x", linestyle=":", alpha=0.4)

    # Panel B: Persistent vs Early-Resolved S3 Forest Plot (5 DBs + RE Pooled)
    ax_b = fig.add_subplot(gs[0, 1])
    mpvr = m_dual["dynamic_trajectories"]["mimic_pers_vs_res_death28d"]
    epvr = m_dual["dynamic_trajectories"]["eicu_pers_vs_res_death"]
    pvr_rows = [
        ("MIMIC-IV (US, n=29,956)", mpvr["or"], mpvr["ci_lo"], mpvr["ci_hi"], C_S3),
        ("eICU-CRD (US, n=53,874)", epvr["or"], epvr["ci_lo"], epvr["ci_hi"], C_S3),
        ("NWICU (US, n=9,916)", m_5db["NWICU"]["persistent_vs_early_resolved_s3_or"]["or"],
         m_5db["NWICU"]["persistent_vs_early_resolved_s3_or"]["ci_lo"],
         m_5db["NWICU"]["persistent_vs_early_resolved_s3_or"]["ci_hi"], C_S3),
        ("SICdb (AT, n=9,044)", m_5db["SICdb"]["persistent_vs_early_resolved_s3_or"]["or"],
         m_5db["SICdb"]["persistent_vs_early_resolved_s3_or"]["ci_lo"],
         m_5db["SICdb"]["persistent_vs_early_resolved_s3_or"]["ci_hi"], C_S3),
        ("HiRID (CH, n=8,722)", m_5db["HiRID"]["persistent_vs_early_resolved_s3_or"]["or"],
         m_5db["HiRID"]["persistent_vs_early_resolved_s3_or"]["ci_lo"],
         m_5db["HiRID"]["persistent_vs_early_resolved_s3_or"]["ci_hi"], C_S3),
    ]
    draw_or_forest(ax_b, pvr_rows, m_5db["pooled_meta"]["persistent_vs_early_resolved_s3_or_5db"],
                   "b  Persistent vs Early-Resolved S3 (Head-to-Head, 5 DBs)", xlim=(0.95, 5.4))

    # Panel C: Day-1 S3 vs S0 Adjusted Mortality OR Forest Plot (5 DBs + RE Pooled)
    ax_c = fig.add_subplot(gs[1, 0])
    ms3 = m_dual["missingness_sensitivity"]["mimic_or_base"]["S3_vs_S0"]
    es3 = m_dual["missingness_sensitivity"]["eicu_or_base"]["S3_vs_S0"]
    s3_rows = [
        ("MIMIC-IV (US, N=50,255)", ms3["or"], ms3["ci_lo"], ms3["ci_hi"], "#2B6CB0"),
        ("eICU-CRD (US, N=95,412)", es3["or"], es3["ci_lo"], es3["ci_hi"], "#2B6CB0"),
        ("NWICU (US, N=17,190)", m_5db["NWICU"]["s3_vs_s0_adj_or"]["or"],
         m_5db["NWICU"]["s3_vs_s0_adj_or"]["ci_lo"], m_5db["NWICU"]["s3_vs_s0_adj_or"]["ci_hi"], "#2B6CB0"),
        ("SICdb (AT, N=14,725)", m_5db["SICdb"]["s3_vs_s0_adj_or"]["or"],
         m_5db["SICdb"]["s3_vs_s0_adj_or"]["ci_lo"], m_5db["SICdb"]["s3_vs_s0_adj_or"]["ci_hi"], "#2B6CB0"),
        ("HiRID (CH, N=16,462)", m_5db["HiRID"]["s3_vs_s0_adj_or"]["or"],
         m_5db["HiRID"]["s3_vs_s0_adj_or"]["ci_lo"], m_5db["HiRID"]["s3_vs_s0_adj_or"]["ci_hi"], "#2B6CB0"),
    ]
    draw_or_forest(ax_c, s3_rows, m_5db["pooled_meta"]["s3_vs_s0_adj_or_5db"],
                   "c  Day-1 S3 vs S0 Multivariable Adjusted Mortality (5 DBs)", xlim=(0.9, 8.8))

    # Panel D: Incremental Discrimination (AUROC Gain & Day-2 Category-Free NRI across 5 DBs)
    ax_d = fig.add_subplot(gs[1, 1])
    im = m_dual["dynamic_trajectories"]["incremental_mimic"]
    ie = m_dual["dynamic_trajectories"]["incremental_eicu"]
    nris = [
        im["M3_vs_M2_NRI"],
        ie["M3_vs_M2_NRI"],
        m_5db["NWICU"]["incremental"]["D2_vs_D1_NRI"],
        m_5db["SICdb"]["incremental"]["D2_vs_D1_NRI"],
        m_5db["HiRID"]["incremental"]["D2_vs_D1_NRI"],
    ]
    d_auroc = [
        100 * (im["M3_PlusD1D2_AUROC"] - im["M1_Baseline_AUROC"]),
        100 * (ie["M3_PlusD1D2_AUROC"] - ie["M1_Baseline_AUROC"]),
        100 * (m_5db["NWICU"]["incremental"]["M3_PlusD1D2_AUROC"] - m_5db["NWICU"]["incremental"]["M1_AUROC"]),
        100 * (m_5db["SICdb"]["incremental"]["M3_PlusD1D2_AUROC"] - m_5db["SICdb"]["incremental"]["M1_AUROC"]),
        100 * (m_5db["HiRID"]["incremental"]["M3_PlusD1D2_AUROC"] - m_5db["HiRID"]["incremental"]["M1_AUROC"]),
    ]
    x5 = np.arange(5)
    b1 = ax_d.bar(x5 - 0.18, nris, width=0.34, color=C_NAVY, label="Day-2 Category-Free NRI (vs Base+D1)")
    for b in b1:
        ax_d.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.01, f"+{b.get_height():.3f}",
                  ha="center", va="bottom", fontsize=7.4, fontweight="bold", color=C_NAVY)
    ax_d.set_ylim(0, 0.54)
    ax_d.set_ylabel("Category-Free NRI (+D2 vs +D1)", color=C_NAVY)
    ax_d.set_xticks(x5)
    ax_d.set_xticklabels(dbs, fontweight="bold")
    ax_d.grid(axis="y", linestyle="--", alpha=0.3)

    ax_d2 = ax_d.twinx()
    ax_d2.spines["top"].set_visible(False)
    b2 = ax_d2.bar(x5 + 0.18, d_auroc, width=0.34, color="#319795", alpha=0.85, label="Total ΔAUROC (+D1+D2 vs Base, ×100)")
    for b in b2:
        ax_d2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.15, f"+{b.get_height():.2f}",
                   ha="center", va="bottom", fontsize=7.4, fontweight="bold", color="#285E61")
    ax_d2.set_ylim(0, 8.0)
    ax_d2.set_ylabel("Total ΔAUROC (×100)", color="#285E61")
    ax_d.set_title("d  Incremental Prognostic Value of Day-2 Reassessment (5 DBs)", loc="left", pad=8, color=C_NAVY)
    h1, l1 = ax_d.get_legend_handles_labels()
    h2, l2 = ax_d2.get_legend_handles_labels()
    ax_d.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=7.2)

    fig.suptitle("Dynamic Day 1 to Day 2 Trajectory Phenotypes and Prognostic Reclassification Across 5 Databases",
                 fontsize=12.5, fontweight="bold", color=C_NAVY, y=0.97)
    out_p = FIG_DIR / "Fig2_5DB_Dynamic_Trajectories_and_Meta.png"
    fig.savefig(out_p, dpi=300)
    plt.close(fig)
    return out_p


# ==============================================================================
# FIG 3: 4-Database Causal Overlap-Weighted Active Decongestion HTE & Meta
# ==============================================================================
def make_fig3(m_dual, s_dual, m_5db):
    fig = plt.figure(figsize=(13.6, 9.2), dpi=300)
    gs = gridspec.GridSpec(2, 2, hspace=0.44, wspace=0.30, left=0.13, right=0.97, top=0.91, bottom=0.11)

    # Panels A & B: Continuous Nonlinear Dose-Response Curves (MIMIC-IV & eICU-CRD)
    for idx, (s_key, title, ylab) in enumerate([
        ("dose_response_mimic", "a  MIMIC-IV (US): Adjusted 28-Day Mortality vs Fluid Balance", "Adjusted 28-Day Mortality (%)"),
        ("dose_response_eicu", "b  eICU-CRD (US, 206 Hosp.): Adjusted Hospital Mortality", "Adjusted Hospital Mortality (%)"),
    ]):
        ax = fig.add_subplot(gs[0, idx])
        d_curves = s_dual[s_key]
        for k, col, lbl in [(0, C_S0, "S0 Normovolemic"), (1, C_S1, "S1 High-Output"),
                            (2, C_S2, "S2 Vasodilated"), (3, C_S3, "S3 Congested-Cardiorenal")]:
            g = pd.DataFrame(d_curves[f"S{k}"]).sort_values("fb")
            ax.plot(g["fb"], g["risk_pct"], color=col, linewidth=2.2 if k == 3 else 1.7, label=lbl)
            ax.fill_between(g["fb"], g["ci_lo"], g["ci_hi"], color=col, alpha=0.14)
        ax.axvline(-0.5, color=C_NAVY, linestyle="--", linewidth=1.1, alpha=0.8)
        ax.text(-0.42 if idx == 0 else -0.58, ax.get_ylim()[1] * 0.93, "Active Decongestion\n(< −0.5 L/d)", ha="left" if idx == 0 else "right", va="top",
                fontsize=7.3, color=C_NAVY, fontweight="bold")
        ax.set_xlabel("Post-24 h Net Fluid Balance (L/day)")
        ax.set_ylabel(ylab)
        ax.set_title(title, loc="left", pad=8, color=C_NAVY)
        ax.grid(linestyle="--", alpha=0.3)
        if idx == 0:
            ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=7.5)

    # Panel C: 4-Database Overlap-Weighted Active Decongestion ARD (S3 vs S0 + Pooled RE)
    ax_c = fig.add_subplot(gs[1, 0])
    ow_m = {r["Subtype"]: r for r in s_dual["overlap_weighting_decongestion"] if r["Database"] == "MIMIC-IV"}
    ow_e = {r["Subtype"]: r for r in s_dual["overlap_weighting_decongestion"] if r["Database"] == "eICU-CRD"}
    ow_sic = m_5db["SICdb"]["fluid_hte"]["ow_active_decongestion"]
    ow_hir = m_5db["HiRID"]["fluid_hte"]["ow_active_decongestion"]
    pm_s3 = m_5db["pooled_meta"]["ow_decongestion_ard_s3_4db"]
    pm_s0 = m_5db["pooled_meta"]["ow_decongestion_ard_s0_4db"]

    db_lbls = [
        "MIMIC-IV (US)\nSMD = 0.000",
        "eICU-CRD (US)\nSMD = 0.000",
        "SICdb (Austria)\nSMD = 0.000",
        "HiRID (Switzerland)\nSMD = 0.000",
        "Pooled RE (4 DBs)\nS3: NNT 12 vs S0: 34",
    ]
    s3_vals = [
        (ow_m["S3"]["OW_ARD_pct"], ow_m["S3"]["OW_ARD_CI_lo"], ow_m["S3"]["OW_ARD_CI_hi"]),
        (ow_e["S3"]["OW_ARD_pct"], ow_e["S3"]["OW_ARD_CI_lo"], ow_e["S3"]["OW_ARD_CI_hi"]),
        (ow_sic["S3"]["ow_ard_pct"], ow_sic["S3"]["ci_lo"], ow_sic["S3"]["ci_hi"]),
        (ow_hir["S3"]["ow_ard_pct"], ow_hir["S3"]["ci_lo"], ow_hir["S3"]["ci_hi"]),
        (pm_s3["pooled_est"], pm_s3["ci_lo"], pm_s3["ci_hi"]),
    ]
    s0_vals = [
        (ow_m["S0"]["OW_ARD_pct"], ow_m["S0"]["OW_ARD_CI_lo"], ow_m["S0"]["OW_ARD_CI_hi"]),
        (ow_e["S0"]["OW_ARD_pct"], ow_e["S0"]["OW_ARD_CI_lo"], ow_e["S0"]["OW_ARD_CI_hi"]),
        (ow_sic["S0"]["ow_ard_pct"], ow_sic["S0"]["ci_lo"], ow_sic["S0"]["ci_hi"]),
        (ow_hir["S0"]["ow_ard_pct"], ow_hir["S0"]["ci_lo"], ow_hir["S0"]["ci_hi"]),
        (pm_s0["pooled_est"], pm_s0["ci_lo"], pm_s0["ci_hi"]),
    ]
    y_c = np.arange(5)[::-1]
    ax_c.axvline(0.0, color="#718096", linestyle="--", linewidth=1.1)
    ax_c.axhline(0.5, color="#CBD5E0", linewidth=0.9)
    for i in range(5):
        y = y_c[i]
        v3, l3, h3 = s3_vals[i]
        v0, l0, h0 = s0_vals[i]
        mk = "D" if i == 4 else "o"
        ms = 7.5 if i == 4 else 6.2
        ax_c.errorbar(v3, y - 0.14, xerr=[[v3 - l3], [h3 - v3]], fmt=mk, color=C_S3, ecolor=C_S3,
                      elinewidth=2.0, capsize=3.2, markersize=ms, label="S3 Congested-Cardiorenal" if i == 0 else "")
        ax_c.errorbar(v0, y + 0.14, xerr=[[v0 - l0], [h0 - v0]], fmt=mk, color=C_S0, ecolor=C_S0,
                      elinewidth=1.8, capsize=3.2, markersize=ms, label="S0 Normovolemic" if i == 0 else "")
        ax_c.text(11.3, y - 0.14, f"{v3:+.2f}%", ha="right", va="center", fontsize=7.6, fontweight="bold", color=C_S3)
        ax_c.text(11.3, y + 0.14, f"{v0:+.2f}%", ha="right", va="center", fontsize=7.6, fontweight="bold", color=C_S0)
    ax_c.set_yticks(y_c)
    ax_c.set_yticklabels(db_lbls, fontsize=8.0)
    ax_c.set_xlim(-17.5, 11.8)
    ax_c.set_xlabel("Overlap-Weighted Absolute Risk Difference (ARD, %)")
    ax_c.set_title("c  Transatlantic Causal OW Active Decongestion (< −0.5 L/d, 4 DBs)", loc="left", pad=8, color=C_NAVY)
    ax_c.grid(axis="x", linestyle=":", alpha=0.4)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=2, frameon=False, fontsize=7.8)

    # Panel D: Multi-Threshold & Landmark-72 h Sensitivity
    ax_d = fig.add_subplot(gs[1, 1])
    cut_df = pd.DataFrame(s_dual["decongestion_thresholds"])
    m_cut_s3 = cut_df[(cut_df["Database"] == "MIMIC-IV") & (cut_df["Subtype"] == "S3")].sort_values("Threshold_L", ascending=False)
    m_cut_s0 = cut_df[(cut_df["Database"] == "MIMIC-IV") & (cut_df["Subtype"] == "S0")].sort_values("Threshold_L", ascending=False)
    cuts = ["< 0.0 L/d", "< −0.5 L/d", "< −1.0 L/d", "< −1.5 L/d"]
    s3_ard = list(m_cut_s3["ARD_pct"])
    s0_ard = list(m_cut_s0["ARD_pct"])
    lm_df = pd.DataFrame(s_dual["landmark_72h_decongestion"])
    lm_m_s3 = float(lm_df[(lm_df["Database"] == "MIMIC-IV") & (lm_df["Subtype"] == "S3")]["ARD_pct"].iloc[0])
    lm_m_s0 = float(lm_df[(lm_df["Database"] == "MIMIC-IV") & (lm_df["Subtype"] == "S0")]["ARD_pct"].iloc[0])
    lm_e_s3 = float(lm_df[(lm_df["Database"] == "eICU-CRD") & (lm_df["Subtype"] == "S3")]["ARD_pct"].iloc[0])
    lm_e_s0 = float(lm_df[(lm_df["Database"] == "eICU-CRD") & (lm_df["Subtype"] == "S0")]["ARD_pct"].iloc[0])

    cats = cuts + ["LM-72 h\n(MIMIC)", "LM-72 h\n(eICU)"]
    v_s3 = s3_ard + [lm_m_s3, lm_e_s3]
    v_s0 = s0_ard + [lm_m_s0, lm_e_s0]
    x_d = np.arange(len(cats))
    ax_d.axhline(0.0, color="#718096", linewidth=1.0)
    b3 = ax_d.bar(x_d - 0.18, v_s3, width=0.35, color=C_S3, label="S3 Congested-Cardiorenal")
    b0 = ax_d.bar(x_d + 0.18, v_s0, width=0.35, color=C_S0, label="S0 Normovolemic")
    for b in b3:
        ax_d.text(b.get_x() + b.get_width() / 2, b.get_height() - 0.45, f"{b.get_height():.1f}%",
                  ha="center", va="top", fontsize=7.0, fontweight="bold", color=C_S3)
    for b in b0:
        ax_d.text(b.get_x() + b.get_width() / 2, b.get_height() - 0.45, f"{b.get_height():.1f}%",
                  ha="center", va="top", fontsize=7.0, fontweight="bold", color=C_S0)
    ax_d.axvline(3.5, color="#CBD5E0", linestyle="--", linewidth=1.1)
    ax_d.set_xticks(x_d)
    ax_d.set_xticklabels(cats, fontsize=7.8, fontweight="bold")
    ax_d.set_ylim(-16.5, 2.0)
    ax_d.set_ylabel("Adjusted Absolute Risk Difference (ARD, %)")
    ax_d.set_title("d  Multi-Threshold Cutoffs & Landmark-72 h Immortal-Time Check", loc="left", pad=8, color=C_NAVY)
    ax_d.grid(axis="y", linestyle="--", alpha=0.3)
    ax_d.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=7.6)

    fig.suptitle("Transatlantic Fluid Treatment Heterogeneity and Causal Active Decongestion Benefit (4 Fluid-Balance Databases)",
                 fontsize=12.5, fontweight="bold", color=C_NAVY, y=0.97)
    out_p = FIG_DIR / "Fig3_4DB_Causal_Decongestion_HTE_and_Meta.png"
    fig.savefig(out_p, dpi=300)
    plt.close(fig)
    return out_p


def main():
    m_dual, s_dual, m_5db = load_data()
    p1 = make_fig1(m_dual, m_5db)
    p2 = make_fig2(m_dual, m_5db)
    p3 = make_fig3(m_dual, s_dual, m_5db)

    # Fig. 4 and ESM Figs. E1-E4 are generated by script 09 and already ship with
    # this repository. Copy them only when an external FIGURE_DIR source is given.
    for fname in [
        "Fig4_Bolus_Subgroups_and_Robustness.png",
        "FigS1_Model_Selection_BIC_ARI.png",
        "FigS2_4x4_Transition_Mortality_Heatmaps.png",
        "FigS3_Missingness_and_OW_LovePlot.png",
        "FigS4_Cross_ICU_Transportability.png",
    ]:
        src = FIGURE_DIR / fname
        dst = FIG_DIR / fname
        if src.resolve() != dst.resolve() and src.exists() and not dst.exists():
            shutil.copy2(src, dst)

    print("Generated 5-DB ICM Figures:")
    for p in [p1, p2, p3, FIG_DIR / "Fig4_Bolus_Subgroups_and_Robustness.png"]:
        print(" ", p)


if __name__ == "__main__":
    main()
