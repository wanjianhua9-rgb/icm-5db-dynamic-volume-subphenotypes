#!/usr/bin/env python3
"""
09_generate_top_journal_figures.py
Generates publication-grade top-journal (Nature Medicine / Lancet / Critical Care) figures:
  - 4 Main Figures (Fig1 - Fig4) [strictly within 4 Figs + 2 Tables = 6 main display items]
  - 4 Supplementary Figures (FigS1 - FigS4)
  - 1 Widescreen Graphical Abstract with embedded real data mini-plots
All saved in 300-dpi PNG, vector PDF, and LZW-compressed TIFF.
"""

import os
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Ellipse, PathPatch
from matplotlib.path import Path
from matplotlib.lines import Line2D
from PIL import Image

OUT_DIR = "/Volumes/万剑华硬盘/液体管理/output/Dynamic_Volume_Subtypes_CC_v1"
FIG_DIR = os.path.join(OUT_DIR, "figures")
TAB_DIR = os.path.join(OUT_DIR, "tables")
os.makedirs(FIG_DIR, exist_ok=True)

with open(os.path.join(OUT_DIR, "master_results.json")) as f:
    M = json.load(f)
with open(os.path.join(OUT_DIR, "sensitivity_results.json")) as f:
    S = json.load(f)

def load_4x4_matrices(csv_name):
    df = pd.read_csv(os.path.join(TAB_DIR, csv_name))
    cnt = np.zeros((4, 4), dtype=float)
    mrt = np.zeros((4, 4), dtype=float)
    for _, r in df.iterrows():
        i, j = int(r["subtype_d1"]), int(r["subtype_d2"])
        cnt[i, j] = float(r["N"])
        mrt[i, j] = float(r["Rate_pct"])
    return cnt, mrt

TMP_DIR = "/Volumes/万剑华硬盘/液体管理/tmp/Dynamic_Volume_Subtypes_DualDB_20261215"
pca_df = pd.read_csv(os.path.join(TMP_DIR, "mimic_pca_8000_sample.csv"))
pca_df["subtype"] = "S" + pca_df["Subtype"].astype(str)

# ── Top-Journal Typography & Styling ─────────────────────────────────────────
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "axes.labelsize": 11.5,
    "axes.labelweight": "bold",
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "xtick.labelsize": 10.0,
    "ytick.labelsize": 10.0,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "xtick.major.width": 0.85,
    "ytick.major.width": 0.85,
    "legend.fontsize": 9.8,
    "legend.frameon": False,
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
    "savefig.facecolor": "#FFFFFF",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

# Desaturated Editorial Palette (Lancet / Nature Medicine / Critical Care)
PAL = {
    "S0": "#2B6CB0",  # Editorial Cobalt Blue
    "S1": "#2E8B78",  # Teal Emerald
    "S2": "#D68910",  # Warm Ochre Amber
    "S3": "#B8332A",  # Lancet Crimson
}
SHORT_NAMES = {
    "S0": "S0: Normovolemic",
    "S1": "S1: High-Output",
    "S2": "S2: Vasodilated",
    "S3": "S3: Congested-Cardiorenal",
}
C_MIMIC = "#1E4E79"   # Deep Navy
C_EICU  = "#C05621"   # Burnt Terracotta
C_SLATE = "#334155"
C_MUTED = "#64748B"
C_GRID  = "#E2E8F0"
C_BG    = "#F8FAFC"


def save_all_formats(fig, base_name, dpi=300):
    png_p = os.path.join(FIG_DIR, f"{base_name}.png")
    pdf_p = os.path.join(FIG_DIR, f"{base_name}.pdf")
    tif_p = os.path.join(FIG_DIR, f"{base_name}.tiff")
    fig.savefig(png_p, dpi=dpi, bbox_inches="tight", pad_inches=0.12)
    fig.savefig(pdf_p, bbox_inches="tight", pad_inches=0.12)
    im = Image.open(png_p).convert("RGB")
    im.save(tif_p, compression="tiff_lzw", dpi=(dpi, dpi))
    plt.close(fig)
    print(f"Saved {base_name} (.png/.pdf/.tiff)")


def add_panel_label(ax, label, x=-0.10, y=1.06, fontsize=15.5):
    ax.text(x, y, label, transform=ax.transAxes, fontsize=fontsize,
            fontweight="bold", va="bottom", ha="left", color="#0F172A")


def style_ax(ax, grid_axis="x"):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if grid_axis:
        ax.grid(axis=grid_axis, linestyle="--", linewidth=0.6, color=C_GRID, alpha=0.85, zorder=0)
    ax.set_axisbelow(True)


def draw_cov_ellipse(ax, x, y, color, n_std=1.5):
    cov = np.cov(x, y)
    vals, vecs = np.linalg.eigh(cov)
    order = vals.argsort()[::-1]
    vals, vecs = vals[order], vecs[:, order]
    theta = np.degrees(np.arctan2(*vecs[:, 0][::-1]))
    w, h = 2 * n_std * np.sqrt(np.maximum(vals, 1e-6))
    ell = Ellipse((np.mean(x), np.mean(y)), width=w, height=h, angle=theta,
                  facecolor=color, alpha=0.11, edgecolor=color, linewidth=1.8, linestyle="-", zorder=4)
    ax.add_patch(ell)


def draw_sankey_ribbon(ax, x0, y0_bot, y0_top, x1, y1_bot, y1_top, color, alpha=0.38):
    dx = (x1 - x0) * 0.45
    verts = [
        (x0, y0_bot),
        (x0 + dx, y0_bot), (x1 - dx, y1_bot), (x1, y1_bot),
        (x1, y1_top),
        (x1 - dx, y1_top), (x0 + dx, y0_top), (x0, y0_top),
        (x0, y0_bot),
    ]
    codes = [
        Path.MOVETO,
        Path.CURVE4, Path.CURVE4, Path.CURVE4,
        Path.LINETO,
        Path.CURVE4, Path.CURVE4, Path.CURVE4,
        Path.CLOSEPOLY,
    ]
    patch = PathPatch(Path(verts, codes), facecolor=color, edgecolor="none", alpha=alpha, zorder=2)
    ax.add_patch(patch)


# ==============================================================================
# FIGURE 1: Physiological Manifold, Z-Score Heatmap, Radar & External Validators
# ==============================================================================
def make_fig1():
    fig = plt.figure(figsize=(15.8, 11.5))
    gs = gridspec.GridSpec(2, 2, figure=fig, hspace=0.36, wspace=0.44,
                           height_ratios=[1.05, 1.0], width_ratios=[1.02, 1.18])

    # ── Panel a: 2D PCA Physiological Manifold with 1.5-SD Ellipses ──────────
    ax_a = fig.add_subplot(gs[0, 0])
    style_ax(ax_a, grid_axis="both")
    for s in ["S0", "S1", "S2", "S3"]:
        sub = pca_df[pca_df["subtype"] == s]
        ax_a.scatter(sub["PC1"], sub["PC2"], s=8, color=PAL[s], alpha=0.22, edgecolors="none", rasterized=True, zorder=2)
    for s in ["S0", "S1", "S2", "S3"]:
        sub = pca_df[pca_df["subtype"] == s]
        draw_cov_ellipse(ax_a, sub["PC1"].values, sub["PC2"].values, PAL[s], n_std=1.5)
        cx, cy = sub["PC1"].mean(), sub["PC2"].mean()
        ax_a.scatter([cx], [cy], s=140, marker="*", color=PAL[s], edgecolor="#FFFFFF", linewidth=1.0, zorder=6)

    # Clean direct centroid callouts
    pcts = {"S0": "31.0%", "S1": "13.3%", "S2": "33.2%", "S3": "22.6%"}
    offsets = {"S0": (-2.4, -1.7), "S1": (-3.0, 2.3), "S2": (0.8, 2.2), "S3": (1.6, -2.5)}
    for s in ["S0", "S1", "S2", "S3"]:
        sub = pca_df[pca_df["subtype"] == s]
        cx, cy = sub["PC1"].mean(), sub["PC2"].mean()
        ox, oy = offsets[s]
        ax_a.annotate(f"{s} ({pcts[s]})", xy=(cx, cy), xytext=(cx + ox, cy + oy),
                      fontsize=9.8, fontweight="bold", color=PAL[s],
                      bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFFFFF", edgecolor=PAL[s], alpha=0.92, lw=1.0),
                      arrowprops=dict(arrowstyle="->", color=PAL[s], lw=1.0, shrinkA=0, shrinkB=5), zorder=7)

    v1, v2 = S["pca_var_explained"]
    ax_a.set_xlim(-5.2, 5.8)
    ax_a.set_ylim(-5.0, 4.8)
    ax_a.set_xlabel(f"Principal Component 1 ({v1:.1f}% variance)")
    ax_a.set_ylabel(f"Principal Component 2 ({v2:.1f}% variance)")
    ax_a.set_title("Physiological Manifold & 1.5-SD Subtype Ellipses (MIMIC-IV)", pad=10)
    add_panel_label(ax_a, "a", x=-0.12, y=1.04)

    # ── Panel b: 10-Indicator Standardized Centroid Heatmap + Cosine Strip ───
    ax_b = fig.add_subplot(gs[0, 1])
    feats = ["CVP", "Natriuretic_Peptide", "MAP", "Lactate", "Creatinine", "BUN_Cr_Ratio", "Hematocrit", "Albumin", "Urine_Output", "Net_Fluid_Balance"]
    feat_labels = ["CVP", "log(BNP/NT-proBNP)", "MAP", "log(Lactate)", "log(Creatinine)",
                   "log(BUN/Cr)", "Hematocrit", "Albumin", "Urine Output", "24-h Net Balance"]
    centroids_z = M["external_validation_agreement"]["mimic_centroids_z"]
    mimic_z = np.array([[centroids_z[f"S{k}"][ft] for ft in feats] for k in range(4)])
    cos_vals = M["external_validation_agreement"]["centroid_cosine_sim_s0_s3"]

    im = ax_b.imshow(mimic_z, cmap="RdBu_r", vmin=-1.35, vmax=1.35, aspect="auto")
    ax_b.set_xticks(range(len(feats)))
    ax_b.set_xticklabels(feat_labels, rotation=36, ha="right", fontsize=9.5)
    ax_b.set_yticks(range(4))
    ylabels = [f"{SHORT_NAMES[f'S{k}']}\n(eICU cos = {cos_vals[k]:.3f})" for k in range(4)]
    ax_b.set_yticklabels(ylabels, fontsize=9.6, fontweight="bold")
    for k, tick_lbl in enumerate(ax_b.get_yticklabels()):
        tick_lbl.set_color(PAL[f"S{k}"])

    for i in range(4):
        for j in range(len(feats)):
            val = mimic_z[i, j]
            txt_c = "#FFFFFF" if abs(val) > 0.72 else "#0F172A"
            ax_b.text(j, i, f"{val:+.2f}", ha="center", va="center", fontsize=8.6, fontweight="bold", color=txt_c)

    # White cell borders
    ax_b.set_xticks(np.arange(-0.5, len(feats), 1), minor=True)
    ax_b.set_yticks(np.arange(-0.5, 4, 1), minor=True)
    ax_b.grid(which="minor", color="#FFFFFF", linestyle="-", linewidth=1.6)
    ax_b.tick_params(which="minor", bottom=False, left=False)
    for sp in ax_b.spines.values():
        sp.set_visible(False)

    cbar = fig.colorbar(im, ax=ax_b, fraction=0.032, pad=0.025, shrink=0.88)
    cbar.set_label("Standardized Z-Score", fontsize=9.8, fontweight="bold")
    cbar.ax.tick_params(labelsize=9)
    ax_b.set_title("10-Indicator Centroid Z-Scores & Zero-Refit eICU Conservation", pad=10)
    add_panel_label(ax_b, "b", x=-0.18, y=1.04)

    # ── Panel c: 6-Domain Polar Radar Fingerprint ────────────────────────────
    ax_c = fig.add_subplot(gs[1, 0], polar=True)
    domains = ["Venous\nCongestion\n(CVP)", "Cardiac\nStretch\n(BNP)", "Renal\nInjury\n(Cr)",
               "Hypoperfusion\n(Lactate)", "Hemodilution\n(−Hct/−Alb)", "Fluid\nAccumulation\n(+Bal/−UO)"]
    N_dom = len(domains)
    angles = np.linspace(0, 2 * np.pi, N_dom, endpoint=False).tolist()
    angles += angles[:1]

    for k in range(4):
        s = f"S{k}"
        cz = M["external_validation_agreement"]["mimic_centroids_z"][s]
        vals = [
            cz["CVP"],
            cz["Natriuretic_Peptide"],
            cz["Creatinine"],
            cz["Lactate"],
            -0.5 * (cz["Hematocrit"] + cz["Albumin"]),
            0.5 * (cz["Net_Fluid_Balance"] - cz["Urine_Output"]),
        ]
        vals += vals[:1]
        ax_c.plot(angles, vals, linewidth=2.2, color=PAL[s], label=SHORT_NAMES[s], zorder=4)
        ax_c.fill(angles, vals, color=PAL[s], alpha=0.10, zorder=3)

    ax_c.set_theta_offset(np.pi / 2)
    ax_c.set_theta_direction(-1)
    ax_c.set_xticks(angles[:-1])
    ax_c.set_xticklabels(domains, fontsize=9.3, fontweight="bold", color="#1E293B")
    ax_c.tick_params(axis="x", pad=7)
    ax_c.set_ylim(-1.1, 1.35)
    ax_c.set_yticks([-0.5, 0.0, 0.5, 1.0])
    ax_c.set_yticklabels(["−0.5", "0", "+0.5", "+1.0"], fontsize=8.5, color=C_MUTED)
    ax_c.yaxis.grid(True, color="#CBD5E1", linestyle="--", linewidth=0.7)
    ax_c.xaxis.grid(True, color="#CBD5E1", linestyle="-", linewidth=0.7)
    ax_c.spines["polar"].set_color("#94A3B8")
    ax_c.spines["polar"].set_linewidth(0.8)
    ax_c.set_title("Six-Domain Pathophysiological Fingerprint (Z-Scale)", pad=18)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2, frameon=False, fontsize=9.4)
    add_panel_label(ax_c, "c", x=-0.18, y=1.10)

    # ── Panel d: Multi-Metric Cleveland Lollipop External Validators ─────────
    ax_d = fig.add_subplot(gs[1, 1])
    style_ax(ax_d, grid_axis="x")
    m_prof = {r["Subtype"]: r for r in M["table1_mimic"]}
    e_prof = {r["Subtype"]: r for r in M["table2_eicu"]}

    metrics = [
        ("MIMIC-IV: 7-d KDIGO AKI (%)", [m_prof[f"S{k}"]["AKI_7d_pct"] for k in range(4)]),
        ("MIMIC-IV: CXR Pulmonary Edema (%)", [m_prof[f"S{k}"]["CXR_Edema_pct"] for k in range(4)]),
        ("MIMIC-IV: 28-d Mortality (%)", [m_prof[f"S{k}"]["Death_28d_pct"] for k in range(4)]),
        ("eICU-CRD: Hospital Mortality (%)", [e_prof[f"S{k}"]["Hosp_Death_pct"] for k in range(4)]),
        ("MIMIC-IV: 7-d RRT Requirement (%)", [m_prof[f"S{k}"]["RRT_7d_pct"] for k in range(4)]),
    ]
    y_base = np.arange(len(metrics))[::-1]
    offsets_y = [0.24, 0.08, -0.08, -0.24]

    for idx, (m_label, vals) in enumerate(metrics):
        yb = y_base[idx]
        # Connect min to max with thin range bar
        ax_d.plot([min(vals), max(vals)], [yb, yb], color="#CBD5E1", lw=2.2, zorder=1)
        for k in range(4):
            s = f"S{k}"
            v = vals[k]
            yy = yb + offsets_y[k]
            ax_d.plot([0, v], [yy, yy], color=PAL[s], lw=1.2, alpha=0.45, zorder=2)
            ax_d.scatter([v], [yy], s=62, color=PAL[s], edgecolor="#FFFFFF", linewidth=0.8, zorder=4)
            if k in (0, 3):
                ha_al = "left"
                dx_txt = 1.1
                ax_d.text(v + dx_txt, yy, f"{v:.1f}%", va="center", ha=ha_al,
                          fontsize=8.6, fontweight="bold", color=PAL[s])

    ax_d.set_yticks(y_base)
    ax_d.set_yticklabels([m[0] for m in metrics], fontsize=10.0, fontweight="bold")
    ax_d.set_xlim(0, 68)
    ax_d.set_xlabel("Incidence / Event Rate (%)")
    ax_d.set_title("External Organ-Congestion & Mortality Validators", pad=10)

    handles = [Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL[f"S{k}"], markersize=8,
                      label=f"S{k}") for k in range(4)]
    ax_d.legend(handles=handles, loc="lower right", ncol=2, frameon=True, facecolor="#FFFFFF",
                edgecolor=C_GRID, fontsize=9.5, title="Volume Subtype", title_fontsize=9.5)
    add_panel_label(ax_d, "d", x=-0.18, y=1.04)

    save_all_formats(fig, "Fig1_Subtype_Profiles_and_Validation")


# ==============================================================================
# FIGURE 2: Dual-DB Day 1 -> Day 2 Alluvial Sankey, Trajectories & Incremental AUC
# ==============================================================================
def plot_sankey_panel(ax, trans_mat, d2_mort, title, panel_lbl):
    mat = np.array(trans_mat, dtype=float)
    total = mat.sum()
    row_sums = mat.sum(axis=1)
    col_sums = mat.sum(axis=0)

    gap = 0.032
    avail = 1.0 - 3 * gap
    # Left bar positions (bottom-up: S3 at bottom, S0 at top)
    order = [3, 2, 1, 0]
    left_pos = {}
    y = 0.0
    for k in order:
        h = (row_sums[k] / total) * avail
        left_pos[k] = (y, y + h)
        y += h + gap

    right_pos = {}
    y = 0.0
    for k in order:
        h = (col_sums[k] / total) * avail
        right_pos[k] = (y, y + h)
        y += h + gap

    # Draw ribbons
    left_cur = {k: left_pos[k][0] for k in range(4)}
    right_cur = {k: right_pos[k][0] for k in range(4)}
    for i in order:
        for j in order:
            h_ij = (mat[i, j] / total) * avail
            y0_b, y0_t = left_cur[i], left_cur[i] + h_ij
            y1_b, y1_t = right_cur[j], right_cur[j] + h_ij
            left_cur[i] = y0_t
            right_cur[j] = y1_t
            alpha_v = 0.56 if (i == 3 or j == 3) else 0.25
            draw_sankey_ribbon(ax, 0.14, y0_b, y0_t, 0.86, y1_b, y1_t, PAL[f"S{i}"], alpha=alpha_v)

    # Draw Day 1 & Day 2 blocks
    for k in order:
        yb, yt = left_pos[k]
        ax.add_patch(FancyBboxPatch((0.02, yb), 0.12, yt - yb, boxstyle="round,pad=0.004,rounding_size=0.012",
                                    facecolor=PAL[f"S{k}"], edgecolor="#FFFFFF", lw=1.0, zorder=5))
        pct = 100.0 * row_sums[k] / total
        ax.text(0.08, 0.5 * (yb + yt), f"S{k}\n{pct:.1f}%", ha="center", va="center",
                color="#FFFFFF", fontsize=9.2, fontweight="bold", zorder=6)

        yb2, yt2 = right_pos[k]
        ax.add_patch(FancyBboxPatch((0.86, yb2), 0.12, yt2 - yb2, boxstyle="round,pad=0.004,rounding_size=0.012",
                                    facecolor=PAL[f"S{k}"], edgecolor="#FFFFFF", lw=1.0, zorder=5))
        pct2 = 100.0 * col_sums[k] / total
        ax.text(0.92, 0.5 * (yb2 + yt2), f"S{k}\n{pct2:.1f}%", ha="center", va="center",
                color="#FFFFFF", fontsize=9.2, fontweight="bold", zorder=6)
        # Right mortality badge
        ax.text(1.01, 0.5 * (yb2 + yt2), f"Mort:\n{d2_mort[k]:.1f}%", ha="left", va="center",
                color=PAL[f"S{k}"], fontsize=8.8, fontweight="bold")

    ax.text(0.08, 1.03, "Day 1 Subtype", ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=C_SLATE)
    ax.text(0.92, 1.03, "Day 2 Subtype", ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=C_SLATE)
    ax.set_xlim(-0.02, 1.18)
    ax.set_ylim(-0.02, 1.09)
    ax.axis("off")
    ax.set_title(title, pad=10)
    add_panel_label(ax, panel_lbl, x=-0.04, y=1.04)


def make_fig2():
    fig = plt.figure(figsize=(14.8, 11.0))
    gs = gridspec.GridSpec(2, 2, figure=fig, hspace=0.35, wspace=0.28, height_ratios=[1.12, 1.0])

    # Compute Day-2 marginal mortality per subtype from transition matrices
    m_mat, m_mrt = load_4x4_matrices("TableS3a_MIMIC_4x4_transitions.csv")
    m_d2_mort = [(m_mat[:, j] * m_mrt[:, j]).sum() / m_mat[:, j].sum() for j in range(4)]

    e_mat, e_mrt = load_4x4_matrices("TableS3b_eICU_4x4_transitions.csv")
    e_d2_mort = [(e_mat[:, j] * e_mrt[:, j]).sum() / e_mat[:, j].sum() for j in range(4)]

    ax_a = fig.add_subplot(gs[0, 0])
    plot_sankey_panel(ax_a, m_mat, m_d2_mort, "MIMIC-IV Day 1 → Day 2 Transitions (N = 29,956)", "a")

    ax_b = fig.add_subplot(gs[0, 1])
    plot_sankey_panel(ax_b, e_mat, e_d2_mort, "eICU-CRD Day 1 → Day 2 Transitions (N = 53,874)", "b")

    # ── Panel c: Dual-DB Trajectory Forest Plot ──────────────────────────────
    ax_c = fig.add_subplot(gs[1, 0])
    style_ax(ax_c, grid_axis="x")

    traj_order = ["Persistently_NonCongested", "Early_Resolved_S3", "New_Onset_S3", "Persistent_S3"]
    m_traj = {r["Trajectory"]: r for r in M["dynamic_trajectories"]["mimic_death28d"]}
    e_traj = {r["Trajectory"]: r for r in M["dynamic_trajectories"]["eicu_hosp_death"]}

    y_pos = np.arange(len(traj_order))[::-1]
    ax_c.axvline(1.0, color="#475569", linestyle="--", lw=1.1, zorder=1)

    for idx, tname in enumerate(traj_order):
        y = y_pos[idx]
        mr = m_traj[tname]
        er = e_traj[tname]
        if tname == "Persistently_NonCongested":
            ax_c.scatter([1.0], [y + 0.14], s=75, marker="D", color=C_MIMIC, zorder=4)
            ax_c.scatter([1.0], [y - 0.14], s=75, marker="s", color=C_EICU, zorder=4)
            ax_c.text(1.08, y + 0.14, "Ref (1.00)", va="center", fontsize=9.0, fontweight="bold", color=C_MIMIC)
            ax_c.text(1.08, y - 0.14, "Ref (1.00)", va="center", fontsize=9.0, fontweight="bold", color=C_EICU)
        else:
            ax_c.errorbar(mr["Adj_OR"], y + 0.14, xerr=[[mr["Adj_OR"] - mr["CI_lo"]], [mr["CI_hi"] - mr["Adj_OR"]]],
                          fmt="D", color=C_MIMIC, markersize=7.2, elinewidth=1.8, capsize=3.2, zorder=4)
            ax_c.text(mr["CI_hi"] + 0.06, y + 0.14, f"{mr['Adj_OR']:.2f} ({mr['CI_lo']:.2f}–{mr['CI_hi']:.2f})",
                      va="center", fontsize=8.8, fontweight="bold", color=C_MIMIC)

            ax_c.errorbar(er["Adj_OR"], y - 0.14, xerr=[[er["Adj_OR"] - er["CI_lo"]], [er["CI_hi"] - er["Adj_OR"]]],
                          fmt="s", color=C_EICU, markersize=7.0, elinewidth=1.8, capsize=3.2, zorder=4)
            ax_c.text(er["CI_hi"] + 0.06, y - 0.14, f"{er['Adj_OR']:.2f} ({er['CI_lo']:.2f}–{er['CI_hi']:.2f})",
                      va="center", fontsize=8.8, fontweight="bold", color=C_EICU)

    # Head-to-head callout box in open upper-right whitespace
    ax_c.text(0.98, 0.77,
              "Head-to-Head (Persistent vs Early-Resolved S3):\n"
              "MIMIC-IV OR 2.21 (1.97–2.49), P < 0.0001\n"
              "eICU-CRD OR 1.57 (1.43–1.73), P < 0.0001",
              transform=ax_c.transAxes, ha="right", va="top", fontsize=8.6, fontweight="bold",
              color="#7F1D1D", bbox=dict(boxstyle="round,pad=0.36", facecolor="#FEF2F2", edgecolor="#FCA5A5", lw=1.0))

    ax_c.set_yticks(y_pos)
    ax_c.set_yticklabels(["Never S3\n(Reference)", "Early-Resolved S3\n(Day 1 S3 → Non-S3)",
                          "New-Onset S3\n(Non-S3 → Day 2 S3)", "Persistent S3\n(Day 1 & Day 2 S3)"],
                         fontsize=9.8, fontweight="bold")
    ax_c.set_xlim(0.75, 4.05)
    ax_c.set_xlabel("Adjusted Odds Ratio for Mortality (95% CI)")
    ax_c.set_title("Dynamic S3 Trajectory Risk Stratification", pad=10)
    h_leg = [
        Line2D([0], [0], marker="D", color=C_MIMIC, lw=1.8, markersize=7, label="MIMIC-IV (28-d Mortality)"),
        Line2D([0], [0], marker="s", color=C_EICU, lw=1.8, markersize=7, label="eICU-CRD (Hosp. Mortality)"),
    ]
    ax_c.legend(handles=h_leg, loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=9.0)
    add_panel_label(ax_c, "c", x=-0.16, y=1.04)

    # ── Panel d: Incremental Discrimination (AUROC & Day-2 Continuous NRI) ───
    ax_d = fig.add_subplot(gs[1, 1])
    style_ax(ax_d, grid_axis="y")
    inc_m = M["dynamic_trajectories"]["incremental_mimic"]
    inc_e = M["dynamic_trajectories"]["incremental_eicu"]
    stages = ["Baseline\nClinical Model", "+ Day 1\nVolume Subtype", "+ Day 2\nDynamic Subtype"]
    x = np.arange(3)
    m_aucs = [inc_m["M1_Baseline_AUROC"], inc_m["M2_PlusD1_AUROC"], inc_m["M3_PlusD1D2_AUROC"]]
    e_aucs = [inc_e["M1_Baseline_AUROC"], inc_e["M2_PlusD1_AUROC"], inc_e["M3_PlusD1D2_AUROC"]]

    ax_d.plot(x, m_aucs, "-D", color=C_MIMIC, lw=2.5, markersize=8.5, label="MIMIC-IV (28-d Death)", zorder=4)
    ax_d.plot(x, e_aucs, "-s", color=C_EICU, lw=2.5, markersize=8.2, label="eICU-CRD (Hosp. Death)", zorder=4)
    for i in range(3):
        if m_aucs[i] >= e_aucs[i]:
            ax_d.text(x[i], m_aucs[i] + 0.0014, f"{m_aucs[i]:.4f}", ha="center", va="bottom",
                      fontsize=9.4, fontweight="bold", color=C_MIMIC)
            ax_d.text(x[i], e_aucs[i] - 0.0018, f"{e_aucs[i]:.4f}", ha="center", va="top",
                      fontsize=9.4, fontweight="bold", color=C_EICU)
        else:
            ax_d.text(x[i], m_aucs[i] - 0.0018, f"{m_aucs[i]:.4f}", ha="center", va="top",
                      fontsize=9.4, fontweight="bold", color=C_MIMIC)
            ax_d.text(x[i], e_aucs[i] + 0.0014, f"{e_aucs[i]:.4f}", ha="center", va="bottom",
                      fontsize=9.4, fontweight="bold", color=C_EICU)

    # Shaded callout showing Day-2 Continuous NRI
    ax_d.text(0.04, 0.88,
              f"Day-2 Dynamic Reclassification (Continuous NRI):\n"
              f"• MIMIC-IV: +{inc_m['M3_vs_M2_NRI']:.4f}  (ΔAUROC +{m_aucs[2]-m_aucs[0]:.4f})\n"
              f"• eICU-CRD: +{inc_e['M3_vs_M2_NRI']:.4f}  (ΔAUROC +{e_aucs[2]-e_aucs[0]:.4f})",
              transform=ax_d.transAxes, ha="left", va="top", fontsize=9.1, fontweight="bold",
              color="#0F172A", bbox=dict(boxstyle="round,pad=0.38", facecolor=C_BG, edgecolor="#CBD5E1", lw=1.0))

    ax_d.set_xticks(x)
    ax_d.set_xticklabels(stages, fontsize=10.2, fontweight="bold")
    ax_d.set_ylim(0.752, 0.781)
    ax_d.set_xlim(-0.35, 2.35)
    ax_d.set_ylabel("Model Discrimination (AUROC)")
    ax_d.set_title("Incremental Prognostic Value of Dynamic Subtyping", pad=10)
    ax_d.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=9.3)
    add_panel_label(ax_d, "d", x=-0.15, y=1.04)

    save_all_formats(fig, "Fig2_Dynamic_Sankey_and_Trajectories")


# ==============================================================================
# FIGURE 3: Nonlinear Fluid Dose-Response Curves, Overlap-Weighted ARD & Thresholds
# ==============================================================================
def make_fig3():
    fig = plt.figure(figsize=(14.8, 11.2))
    gs = gridspec.GridSpec(2, 2, figure=fig, hspace=0.35, wspace=0.28)

    # ── Panel a: MIMIC-IV Nonlinear Dose-Response Curves ─────────────────────
    ax_a = fig.add_subplot(gs[0, 0])
    style_ax(ax_a, grid_axis="both")
    ax_a.axvline(0.0, color="#64748B", linestyle=":", lw=1.1, zorder=1)
    ax_a.axvline(-0.5, color="#0F766E", linestyle="--", lw=1.1, alpha=0.8, zorder=1)
    ax_a.axvspan(-2.5, -0.5, color="#CCFBF1", alpha=0.22, zorder=0)

    for s in ["S0", "S1", "S2", "S3"]:
        pts = S["dose_response_mimic"][s]
        fb = [p["fb"] for p in pts]
        rk = [p["risk_pct"] for p in pts]
        lo = [p["ci_lo"] for p in pts]
        hi = [p["ci_hi"] for p in pts]
        lw_v = 2.8 if s == "S3" else 2.0
        ax_a.plot(fb, rk, color=PAL[s], lw=lw_v, label=SHORT_NAMES[s], zorder=4 if s == "S3" else 3)
        ax_a.fill_between(fb, lo, hi, color=PAL[s], alpha=0.14, zorder=2)

    ax_a.text(-1.55, 31.5, "Active Decongestion\n(< −0.5 L/day)", ha="center", va="top",
              fontsize=8.8, fontweight="bold", color="#0F766E")
    ax_a.annotate("S3: 16.7% → 43.1%", xy=(3.0, 41.2), xytext=(0.9, 44.5),
                  fontsize=9.2, fontweight="bold", color=PAL["S3"],
                  arrowprops=dict(arrowstyle="->", color=PAL["S3"], lw=1.1))
    ax_a.set_xlim(-2.5, 4.0)
    ax_a.set_ylim(0, 52)
    ax_a.set_xlabel("24–48 h Net Fluid Balance (L/day)")
    ax_a.set_ylabel("Adjusted 28-Day Mortality (%)")
    ax_a.set_title("MIMIC-IV Nonlinear Fluid Balance Dose-Response (N = 29,527)", pad=10)
    ax_a.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=8.8)
    add_panel_label(ax_a, "a", x=-0.12, y=1.04)

    # ── Panel b: eICU-CRD Nonlinear Dose-Response Curves ─────────────────────
    ax_b = fig.add_subplot(gs[0, 1])
    style_ax(ax_b, grid_axis="both")
    ax_b.axvline(0.0, color="#64748B", linestyle=":", lw=1.1, zorder=1)
    ax_b.axvline(-0.5, color="#0F766E", linestyle="--", lw=1.1, alpha=0.8, zorder=1)
    ax_b.axvspan(-2.5, -0.5, color="#CCFBF1", alpha=0.22, zorder=0)

    for s in ["S0", "S1", "S2", "S3"]:
        pts = S["dose_response_eicu"][s]
        fb = [p["fb"] for p in pts]
        rk = [p["risk_pct"] for p in pts]
        lo = [p["ci_lo"] for p in pts]
        hi = [p["ci_hi"] for p in pts]
        lw_v = 2.8 if s == "S3" else 2.0
        ax_b.plot(fb, rk, color=PAL[s], lw=lw_v, label=SHORT_NAMES[s], zorder=4 if s == "S3" else 3)
        ax_b.fill_between(fb, lo, hi, color=PAL[s], alpha=0.14, zorder=2)

    ax_b.text(-1.55, 22.8, "Active Decongestion\n(< −0.5 L/day)", ha="center", va="top",
              fontsize=8.8, fontweight="bold", color="#0F766E")
    ax_b.annotate("S3 Steepest Benefit:\n18.6% → 13.8%", xy=(-2.0, 15.4), xytext=(-0.3, 21.3),
                  fontsize=9.0, fontweight="bold", color=PAL["S3"],
                  arrowprops=dict(arrowstyle="->", color=PAL["S3"], lw=1.1))
    ax_b.set_xlim(-2.5, 4.0)
    ax_b.set_ylim(2, 24.5)
    ax_b.set_xlabel("24–48 h Net Fluid Balance (L/day)")
    ax_b.set_ylabel("Adjusted Hospital Mortality (%)")
    ax_b.set_title("eICU-CRD Nonlinear Fluid Balance Dose-Response (N = 39,271)", pad=10)
    ax_b.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=8.8)
    add_panel_label(ax_b, "b", x=-0.12, y=1.04)

    # ── Panel c: Propensity Overlap-Weighted (OW) Active Decongestion ARD + NNT ─
    ax_c = fig.add_subplot(gs[1, 0])
    style_ax(ax_c, grid_axis="y")
    ow_m = {r["Subtype"]: r for r in S["overlap_weighting_decongestion"] if r["Database"] == "MIMIC-IV"}
    ow_e = {r["Subtype"]: r for r in S["overlap_weighting_decongestion"] if r["Database"] == "eICU-CRD"}

    subtypes = ["S0", "S1", "S2", "S3"]
    x = np.arange(4)
    w = 0.34
    m_ard = [ow_m[s]["OW_ARD_pct"] for s in subtypes]
    m_err_lo = [ow_m[s]["OW_ARD_pct"] - ow_m[s]["OW_ARD_CI_lo"] for s in subtypes]
    m_err_hi = [ow_m[s]["OW_ARD_CI_hi"] - ow_m[s]["OW_ARD_pct"] for s in subtypes]

    e_ard = [ow_e[s]["OW_ARD_pct"] for s in subtypes]
    e_err_lo = [ow_e[s]["OW_ARD_pct"] - ow_e[s]["OW_ARD_CI_lo"] for s in subtypes]
    e_err_hi = [ow_e[s]["OW_ARD_CI_hi"] - ow_e[s]["OW_ARD_pct"] for s in subtypes]

    ax_c.axhline(0.0, color="#334155", lw=1.0, zorder=1)
    ax_c.bar(x - w/2, m_ard, width=w, color=C_MIMIC, alpha=0.88, edgecolor="#FFFFFF", lw=0.8,
             label="MIMIC-IV (Overlap-Weighted 28-d ARD)", zorder=3)
    ax_c.errorbar(x - w/2, m_ard, yerr=[m_err_lo, m_err_hi], fmt="none", ecolor="#0F172A", elinewidth=1.4, capsize=3.2, zorder=4)

    ax_c.bar(x + w/2, e_ard, width=w, color=C_EICU, alpha=0.88, edgecolor="#FFFFFF", lw=0.8,
             label="eICU-CRD (Overlap-Weighted Hosp. ARD)", zorder=3)
    ax_c.errorbar(x + w/2, e_ard, yerr=[e_err_lo, e_err_hi], fmt="none", ecolor="#0F172A", elinewidth=1.4, capsize=3.2, zorder=4)

    for i, s in enumerate(subtypes):
        nnt_m = int(round(100.0 / abs(m_ard[i])))
        ax_c.text(x[i] - w/2, ow_m[s]["OW_ARD_CI_lo"] - 0.55,
                  f"{m_ard[i]:.1f}%\n(NNT {nnt_m})", ha="center", va="top",
                  fontsize=8.3, fontweight="bold", color=C_MIMIC)
        if e_ard[i] < -1.0:
            nnt_e = int(round(100.0 / abs(e_ard[i])))
            lbl_e = f"{e_ard[i]:.1f}%\n(NNT {nnt_e})"
        else:
            lbl_e = f"{e_ard[i]:.1f}%\n(NS)"
        ax_c.text(x[i] + w/2, ow_e[s]["OW_ARD_CI_lo"] - 0.55,
                  lbl_e, ha="center", va="top", fontsize=8.3, fontweight="bold", color=C_EICU)

    ax_c.text(0.03, 0.06, "S3 vs S0 OW Benefit Ratio:\n2.39× (MIMIC-IV) | 2.12× (eICU-CRD)\nAll covariate SMDs = 0.000",
              transform=ax_c.transAxes, ha="left", va="bottom", fontsize=8.8, fontweight="bold",
              color="#7F1D1D", bbox=dict(boxstyle="round,pad=0.35", facecolor="#FEF2F2", edgecolor="#FCA5A5", lw=1.0))

    ax_c.set_xticks(x)
    ax_c.set_xticklabels(["S0\nNormovolemic", "S1\nHigh-Output", "S2\nVasodilated", "S3\nCongested"],
                         fontsize=9.8, fontweight="bold")
    ax_c.set_ylim(-19.5, 2.8)
    ax_c.set_ylabel("Overlap-Weighted Absolute Risk Difference (%)")
    ax_c.set_title("Causal Overlap-Weighted Active Decongestion ARD (< −0.5 L/d)", pad=10)
    ax_c.legend(loc="lower left", bbox_to_anchor=(0.0, 0.25), frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=8.6)
    add_panel_label(ax_c, "c", x=-0.12, y=1.04)

    # ── Panel d: Multi-Threshold Decongestion Sensitivity + Furosemide Note ──
    ax_d = fig.add_subplot(gs[1, 1])
    style_ax(ax_d, grid_axis="y")

    thrs = [0.0, -0.5, -1.0, -1.5]
    thr_lbls = ["< 0.0 L/d", "< −0.5 L/d\n(Primary)", "< −1.0 L/d", "< −1.5 L/d"]
    xt = np.arange(4)

    def get_ard(db, sub):
        rows = {r["Threshold_L"]: r for r in S["decongestion_thresholds"] if r["Database"] == db and r["Subtype"] == sub}
        y = [rows[t]["ARD_pct"] for t in thrs]
        lo = [rows[t]["ARD_pct"] - rows[t]["CI_lo"] for t in thrs]
        hi = [rows[t]["CI_hi"] - rows[t]["ARD_pct"] for t in thrs]
        return y, [lo, hi]

    ym_s3, em_s3 = get_ard("MIMIC-IV", "S3")
    ym_s0, em_s0 = get_ard("MIMIC-IV", "S0")
    ye_s3, ee_s3 = get_ard("eICU-CRD", "S3")
    ye_s0, ee_s0 = get_ard("eICU-CRD", "S0")

    ax_d.axhline(0.0, color="#334155", lw=1.0, zorder=1)
    ax_d.errorbar(xt - 0.12, ym_s3, yerr=em_s3, fmt="-o", color=PAL["S3"], lw=2.3, markersize=7.5, capsize=3.2,
                  label="MIMIC-IV: S3 (Congested)", zorder=5)
    ax_d.errorbar(xt - 0.04, ym_s0, yerr=em_s0, fmt="--o", color=PAL["S0"], lw=1.8, markersize=6.5, capsize=3.0,
                  label="MIMIC-IV: S0 (Normovolemic)", zorder=4)
    ax_d.errorbar(xt + 0.04, ye_s3, yerr=ee_s3, fmt="-s", color=C_EICU, lw=2.3, markersize=7.2, capsize=3.2,
                  label="eICU-CRD: S3 (Congested)", zorder=5)
    ax_d.errorbar(xt + 0.12, ye_s0, yerr=ee_s0, fmt="--s", color="#64748B", lw=1.8, markersize=6.2, capsize=3.0,
                  label="eICU-CRD: S0 (Normovolemic)", zorder=4)

    # Landmark-72h & Furosemide neutrality callout
    ax_d.text(0.03, 0.05,
              "Immortal-Time Check (Landmark-72 h Survivors):\n"
              "• MIMIC S3 ARD −11.0% vs S0 −5.2% | eICU S3 −3.8% vs S0 −2.1%\n"
              "Unconditioned Furosemide (24–48 h): Null in S3\n"
              "• MIMIC OR 1.00 (0.88–1.14) | eICU OR 0.93 (0.75–1.15)",
              transform=ax_d.transAxes, ha="left", va="bottom", fontsize=8.4, fontweight="bold",
              color="#1E293B", bbox=dict(boxstyle="round,pad=0.35", facecolor=C_BG, edgecolor="#CBD5E1", lw=1.0))

    ax_d.set_xticks(xt)
    ax_d.set_xticklabels(thr_lbls, fontsize=9.8, fontweight="bold")
    ax_d.set_ylim(-19.5, 4.8)
    ax_d.set_ylabel("Marginal Absolute Risk Difference (%)")
    ax_d.set_title("Decongestion Threshold Sensitivity & Landmark-72 h Check", pad=10)
    ax_d.legend(loc="upper center", ncol=2, frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=8.3)
    add_panel_label(ax_d, "d", x=-0.12, y=1.04)

    save_all_formats(fig, "Fig3_DualScale_Fluid_HTE_and_NNT")


# ==============================================================================
# FIGURE 4: Bolus Responsiveness, LOFO Ablation, 10-Battery Sensitivity & Subgroups
# ==============================================================================
def make_fig4():
    fig = plt.figure(figsize=(15.4, 12.2))
    gs = gridspec.GridSpec(2, 2, figure=fig, hspace=0.34, wspace=0.32,
                           height_ratios=[0.95, 1.25], width_ratios=[1.0, 1.15])

    # ── Panel a: Clean Crystalloid Bolus Responsiveness Across 3 Definitions ─
    ax_a = fig.add_subplot(gs[0, 0])
    style_ax(ax_a, grid_axis="x")
    ax_a.axvline(1.0, color="#334155", linestyle="--", lw=1.1, zorder=1)

    defs = ["ΔMAP ≥ 5 mmHg", "ΔMAP ≥ 10% (Primary)", "ΔMAP ≥ 15%"]
    def_colors = {"ΔMAP ≥ 5 mmHg": "#475569", "ΔMAP ≥ 10% (Primary)": C_MIMIC, "ΔMAP ≥ 15%": "#0F766E"}
    def_markers = {"ΔMAP ≥ 5 mmHg": "^", "ΔMAP ≥ 10% (Primary)": "D", "ΔMAP ≥ 15%": "o"}
    sub_list = ["S1", "S2", "S3"]
    y_base = np.arange(3)[::-1]
    dy_map = {"ΔMAP ≥ 5 mmHg": 0.22, "ΔMAP ≥ 10% (Primary)": 0.0, "ΔMAP ≥ 15%": -0.22}

    for r in S["bolus_alternative_definitions"]:
        si = sub_list.index(r["Subtype"])
        yy = y_base[si] + dy_map[r["Definition"]]
        col = def_colors[r["Definition"]]
        mk = def_markers[r["Definition"]]
        ax_a.errorbar(r["OR"], yy, xerr=[[r["OR"] - r["CI_lo"]], [r["CI_hi"] - r["OR"]]],
                      fmt=mk, color=col, markersize=6.8, elinewidth=1.7, capsize=3.0, zorder=4)
        ax_a.text(r["CI_hi"] + 0.02, yy, f"{r['OR']:.2f} ({r['CI_lo']:.2f}–{r['CI_hi']:.2f})",
                  va="center", fontsize=8.4, fontweight="bold", color=col)

    ax_a.set_yticks(y_base)
    ax_a.set_yticklabels(["S1: High-Output\n(vs S0)", "S2: Vasodilated\n(vs S0)", "S3: Congested\n(vs S0)"],
                         fontsize=10.0, fontweight="bold")
    ax_a.set_xlim(0.42, 1.48)
    ax_a.set_xlabel("Pre-Bolus-MAP-Adjusted OR for Bolus Response (95% CI)")
    ax_a.set_title("Clean Crystalloid Bolus Responsiveness (N = 11,570)", pad=10)
    h_a = [Line2D([0], [0], marker=def_markers[d], color=def_colors[d], lw=1.7, markersize=7, label=d) for d in defs]
    ax_a.legend(handles=h_a, loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=8.6)
    add_panel_label(ax_a, "a", x=-0.16, y=1.05)

    # ── Panel b: Leave-One-Feature-Out (LOFO) 10-Indicator Ablation ──────────
    ax_b = fig.add_subplot(gs[0, 1])
    style_ax(ax_b, grid_axis="x")
    lofo = sorted(S["lofo_ablation"], key=lambda x: x["ARI_vs_Full10"], reverse=True)
    nice_feat = {
        "BUN_Cr_Ratio": "BUN/Cr Ratio", "CVP": "CVP", "Natriuretic_Peptide": "BNP / NT-proBNP",
        "Lactate": "Lactate", "Net_Fluid_Balance": "24-h Net Balance", "Hematocrit": "Hematocrit",
        "Creatinine": "Creatinine", "MAP": "MAP", "Urine_Output": "Urine Output", "Albumin": "Albumin"
    }
    yl = np.arange(len(lofo))[::-1]
    ax_b.axvline(2.238, color=PAL["S3"], linestyle="--", lw=1.2, alpha=0.85, label="Primary 10-Feat OR (2.24)")
    ax_b.axvline(1.0, color="#64748B", linestyle=":", lw=1.0)

    for idx, r in enumerate(lofo):
        y = yl[idx]
        ax_b.errorbar(r["S3_vs_S0_OR"], y, xerr=[[r["S3_vs_S0_OR"] - r["CI_lo"]], [r["CI_hi"] - r["S3_vs_S0_OR"]]],
                      fmt="o", color=PAL["S3"], markersize=6.5, elinewidth=1.6, capsize=2.8, zorder=4)
        # Right-aligned ARI badge
        ax_b.text(2.74, y, f"ARI {r['ARI_vs_Full10']:.2f}", va="center", ha="left",
                  fontsize=8.5, fontweight="bold", color="#1E4E79",
                  bbox=dict(boxstyle="round,pad=0.14", facecolor="#EFF6FF", edgecolor="#BFDBFE", lw=0.7))
        ax_b.text(r["CI_lo"] - 0.04, y, f"{r['S3_vs_S0_OR']:.2f}", va="center", ha="right",
                  fontsize=8.3, color="#334155")

    ax_b.set_yticks(yl)
    ax_b.set_yticklabels([f"Drop {nice_feat[r['Dropped_Feature']]}" for r in lofo], fontsize=9.3, fontweight="bold")
    ax_b.set_xlim(1.35, 3.25)
    ax_b.set_xlabel("S3 vs S0 Adjusted Mortality OR After Dropping Feature (95% CI)")
    ax_b.set_title("Leave-One-Feature-Out (LOFO) 10-Indicator Ablation", pad=10)
    ax_b.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=8.6)
    add_panel_label(ax_b, "b", x=-0.20, y=1.05)

    # ── Panel c: Comprehensive Sensitivity Forest Plot + E-Values ────────────
    ax_c = fig.add_subplot(gs[1, 0])
    style_ax(ax_c, grid_axis="x")
    ax_c.axvline(1.0, color="#475569", linestyle="--", lw=1.1, zorder=1)
    ax_c.axvline(2.238, color=PAL["S3"], linestyle=":", lw=1.0, alpha=0.7, zorder=1)

    p_map = {r["Threshold"]: r for r in S["posterior_thresholds"]}
    m_map = {r["Method"]: r for r in S["method_and_endpoint_sensitivity"]}
    sens_rows = [
        ("Primary EM-GMM (MIMIC-IV)", 2.238, 2.054, 2.439, PAL["S3"], "E=2.36"),
        ("Posterior P_max ≥ 0.70 (70%)", p_map["P_max >= 0.70"]["MIMIC_OR"], p_map["P_max >= 0.70"]["MIMIC_CI_lo"], p_map["P_max >= 0.70"]["MIMIC_CI_hi"], C_MIMIC, ""),
        ("Posterior P_max ≥ 0.90 (40%)", p_map["P_max >= 0.90"]["MIMIC_OR"], p_map["P_max >= 0.90"]["MIMIC_CI_lo"], p_map["P_max >= 0.90"]["MIMIC_CI_hi"], C_MIMIC, ""),
        ("Median-Imputed K-Means (K=4)", m_map["Median-Imputed K-Means (K=4)"]["OR"], m_map["Median-Imputed K-Means (K=4)"]["CI_lo"], m_map["Median-Imputed K-Means (K=4)"]["CI_hi"], "#2E8B78", "ARI 0.46"),
        ("High-Completeness (≥8 Feats)", m_map["High-Completeness Subcohort (>=8 Feats)"]["OR"], m_map["High-Completeness Subcohort (>=8 Feats)"]["CI_lo"], m_map["High-Completeness Subcohort (>=8 Feats)"]["CI_hi"], "#2E8B78", "N=21,051"),
        ("Alternative EM-GMM (K=3)", m_map["Alternative EM-GMM (K=3, High vs Low)"]["OR"], m_map["Alternative EM-GMM (K=3, High vs Low)"]["CI_lo"], m_map["Alternative EM-GMM (K=3, High vs Low)"]["CI_hi"], "#2E8B78", "ARI 0.59"),
        ("Alternative EM-GMM (K=5)", m_map["Alternative EM-GMM (K=5, High vs Low)"]["OR"], m_map["Alternative EM-GMM (K=5, High vs Low)"]["CI_lo"], m_map["Alternative EM-GMM (K=5, High vs Low)"]["CI_hi"], "#2E8B78", "ARI 0.65"),
        ("Hospital Mortality Endpoint", m_map["MIMIC: Hospital Mortality Endpoint"]["OR"], m_map["MIMIC: Hospital Mortality Endpoint"]["CI_lo"], m_map["MIMIC: Hospital Mortality Endpoint"]["CI_hi"], "#D68910", ""),
        ("Severe AKI (KDIGO Stage 2–3)", m_map["MIMIC: Severe AKI (KDIGO Stage 2–3)"]["OR"], m_map["MIMIC: Severe AKI (KDIGO Stage 2–3)"]["CI_lo"], m_map["MIMIC: Severe AKI (KDIGO Stage 2–3)"]["CI_hi"], "#B8332A", ""),
        ("Landmark-72 h Survivors", m_map["MIMIC: Landmark-72 h Survivors"]["OR"], m_map["MIMIC: Landmark-72 h Survivors"]["CI_lo"], m_map["MIMIC: Landmark-72 h Survivors"]["CI_hi"], "#6D28D9", "N=19,921"),
        ("Excluding Baseline CKD", m_map["MIMIC: Excluding Baseline CKD"]["OR"], m_map["MIMIC: Excluding Baseline CKD"]["CI_lo"], m_map["MIMIC: Excluding Baseline CKD"]["CI_hi"], "#6D28D9", "N=42,497"),
        ("Excluding Cardiac/CVICU", m_map["MIMIC: Excluding Cardiac/CVICU"]["OR"], m_map["MIMIC: Excluding Cardiac/CVICU"]["CI_lo"], m_map["MIMIC: Excluding Cardiac/CVICU"]["CI_hi"], "#6D28D9", "N=34,371"),
    ]
    ys = np.arange(len(sens_rows))[::-1]
    for idx, (lbl, o, lo, hi, col, tag) in enumerate(sens_rows):
        y = ys[idx]
        mk = "D" if idx == 0 else "o"
        ax_c.errorbar(o, y, xerr=[[o - lo], [hi - o]], fmt=mk, color=col,
                      markersize=6.6 if idx == 0 else 5.8, elinewidth=1.6, capsize=2.8, zorder=4)
        extra = f" [{tag}]" if tag else ""
        ax_c.text(hi * 1.04, y, f"{o:.2f} ({lo:.2f}–{hi:.2f}){extra}", va="center", fontsize=8.1, fontweight="bold", color=col)

    ax_c.set_xscale("log")
    ax_c.set_xticks([1.0, 1.5, 2.0, 3.0, 5.0, 7.0])
    ax_c.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax_c.set_xlim(0.85, 13.5)
    ax_c.set_yticks(ys)
    ax_c.set_yticklabels([r[0] for r in sens_rows], fontsize=9.1, fontweight="bold")
    ax_c.set_xlabel("Adjusted Odds Ratio, Log Scale (95% CI)")
    ax_c.set_title("Methodological, Certainty & Endpoint Sensitivity Suite", pad=10)
    add_panel_label(ax_c, "c", x=-0.28, y=1.03)

    # ── Panel d: 20-Stratum Dual-DB Clinical Subgroup Forest Plot ────────────
    ax_d = fig.add_subplot(gs[1, 1])
    style_ax(ax_d, grid_axis="x")
    ax_d.axvline(1.0, color="#475569", linestyle="--", lw=1.1, zorder=1)

    m_sg = {r["Subgroup"]: r for r in M["subgroups"] if r["Database"] == "MIMIC-IV"}
    e_sg = {r["Subgroup"]: r for r in M["subgroups"] if r["Database"] == "eICU-CRD"}
    sg_pairs = [
        ("Sepsis", "Sepsis", "Sepsis"),
        ("Non-Sepsis", "Non-Sepsis", "Non-Sepsis"),
        ("Cardiac / CVICU", "Cardiac/CVICU", "Cardiac ICU"),
        ("Non-Cardiac ICU", "Non-Cardiac ICU", "Non-Cardiac ICU"),
        ("Vasopressor Support", "Vasopressor", "Vasopressor"),
        ("No Vasopressor", "No Vasopressor", "No Vasopressor"),
        ("Invasive Ventilation", "Invasive MV", "Invasive MV"),
        ("Non-Ventilated", "Non-IMV", "Non-IMV"),
        ("Age ≥ 65 Years", "Age >= 65", "Age >= 65"),
        ("Age < 65 Years", "Age < 65", "Age < 65"),
    ]
    yg = np.arange(len(sg_pairs))[::-1]
    for idx, (lbl, mk_key, ek_key) in enumerate(sg_pairs):
        y = yg[idx]
        mr = m_sg[mk_key]
        er = e_sg[ek_key]
        ax_d.errorbar(mr["S3_vs_S0_OR"], y + 0.16, xerr=[[mr["S3_vs_S0_OR"] - mr["CI_lo"]], [mr["CI_hi"] - mr["S3_vs_S0_OR"]]],
                      fmt="D", color=C_MIMIC, markersize=5.8, elinewidth=1.5, capsize=2.5, zorder=4)
        ax_d.errorbar(er["S3_vs_S0_OR"], y - 0.16, xerr=[[er["S3_vs_S0_OR"] - er["CI_lo"]], [er["CI_hi"] - er["S3_vs_S0_OR"]]],
                      fmt="s", color=C_EICU, markersize=5.6, elinewidth=1.5, capsize=2.5, zorder=4)
        ax_d.text(max(mr["CI_hi"], er["CI_hi"]) + 0.08, y,
                  f"{mr['S3_vs_S0_OR']:.2f} | {er['S3_vs_S0_OR']:.2f}", va="center", fontsize=8.3, fontweight="bold", color="#334155")

    ax_d.set_yticks(yg)
    ax_d.set_yticklabels([p[0] for p in sg_pairs], fontsize=9.3, fontweight="bold")
    ax_d.set_xlim(0.85, 5.95)
    ax_d.set_xlabel("S3 vs S0 Adjusted Mortality Odds Ratio (95% CI)")
    ax_d.set_title("20-Stratum Dual-Database Clinical Subgroup Consistency", pad=10)
    h_d = [
        Line2D([0], [0], marker="D", color=C_MIMIC, lw=1.6, markersize=6.5, label="MIMIC-IV (left val)"),
        Line2D([0], [0], marker="s", color=C_EICU, lw=1.6, markersize=6.5, label="eICU-CRD (right val)"),
    ]
    ax_d.legend(handles=h_d, loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=8.6)
    add_panel_label(ax_d, "d", x=-0.22, y=1.03)

    save_all_formats(fig, "Fig4_Bolus_Subgroups_and_Robustness")


# ==============================================================================
# SUPPLEMENTARY FIGURE S1: Model Selection (K = 2 to 6)
# ==============================================================================
def make_figs1():
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.6))
    plt.subplots_adjust(hspace=0.35, wspace=0.28)
    ms = M["model_selection"]
    ks = [r["K"] for r in ms]

    panels = [
        (axes[0, 0], ks, [r["BIC"] / 1e5 for r in ms], r"BIC ($\times 10^5$, Lower Better)", "a", C_MIMIC),
        (axes[0, 1], ks, [r["norm_entropy"] for r in ms], "Normalized Classification Entropy", "b", "#2E8B78"),
        (axes[1, 0], ks, [r["min_cluster_pct"] for r in ms], "Smallest Cluster Prevalence (%)", "c", "#D68910"),
        (axes[1, 1], [r["K"] for r in ms if r["bootstrap_ari_5x80pct"] is not None],
         [r["bootstrap_ari_5x80pct"] for r in ms if r["bootstrap_ari_5x80pct"] is not None],
         "5×80% Bootstrap ARI (Stability)", "d", PAL["S3"]),
    ]
    for ax, xk, vals, title, pl, col in panels:
        style_ax(ax, grid_axis="both")
        ax.plot(xk, vals, "-o", color=col, lw=2.3, markersize=8.0, zorder=4)
        ax.axvline(4, color="#B8332A", linestyle="--", lw=1.2, alpha=0.75, zorder=2)
        idx4 = xk.index(4)
        ax.scatter([4], [vals[idx4]], s=170, facecolors="none", edgecolors="#B8332A", lw=2.0, zorder=5)
        yr = max(vals) - min(vals) if max(vals) > min(vals) else 0.1
        for k, v in zip(xk, vals):
            fmt = f"{v:.3f}" if v < 5 else f"{v:.1f}"
            ax.text(k, v + yr * 0.06, fmt, ha="center", va="bottom",
                    fontsize=9.2, fontweight="bold", color=col)
        ax.set_xticks(ks)
        ax.set_xlim(1.7, 6.3)
        ax.set_xlabel("Number of Subtypes (K)")
        ax.set_title(title, pad=8)
        ax.set_ylim(min(vals) - 0.15 * yr, max(vals) + 0.24 * yr)
        add_panel_label(ax, pl, x=-0.14, y=1.04)

    save_all_formats(fig, "FigS1_Model_Selection_BIC_ARI")


# ==============================================================================
# SUPPLEMENTARY FIGURE S2: 4x4 Transition Mortality Heatmaps
# ==============================================================================
def make_figs2():
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.4))
    plt.subplots_adjust(wspace=0.28)
    m_cnt, m_mrt = load_4x4_matrices("TableS3a_MIMIC_4x4_transitions.csv")
    e_cnt, e_mrt = load_4x4_matrices("TableS3b_eICU_4x4_transitions.csv")
    for ax, mat_c, mat_m, title, pl in [
        (axes[0], m_cnt, m_mrt,
         "MIMIC-IV: 28-Day Mortality (%) by Day 1 → Day 2 Cell", "a"),
        (axes[1], e_cnt, e_mrt,
         "eICU-CRD: Hospital Mortality (%) by Day 1 → Day 2 Cell", "b"),
    ]:
        im = ax.imshow(mat_m, cmap="YlOrRd", vmin=0, vmax=38, aspect="equal")
        ax.set_xticks(range(4))
        ax.set_yticks(range(4))
        ax.set_xticklabels([f"Day 2 S{k}" for k in range(4)], fontsize=10.5, fontweight="bold")
        ax.set_yticklabels([f"Day 1 S{k}" for k in range(4)], fontsize=10.5, fontweight="bold")
        for i in range(4):
            for j in range(4):
                v = mat_m[i, j]
                n = int(mat_c[i, j])
                tc = "#FFFFFF" if v > 22 else "#0F172A"
                ax.text(j, i, f"{v:.1f}%\n(n={n:,})", ha="center", va="center", fontsize=9.2, fontweight="bold", color=tc)
        ax.set_xticks(np.arange(-0.5, 4, 1), minor=True)
        ax.set_yticks(np.arange(-0.5, 4, 1), minor=True)
        ax.grid(which="minor", color="#FFFFFF", lw=2.0)
        ax.tick_params(which="minor", bottom=False, left=False)
        ax.set_title(title, pad=10)
        cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        cbar.set_label("Mortality (%)", fontsize=10, fontweight="bold")
        add_panel_label(ax, pl, x=-0.14, y=1.04)

    save_all_formats(fig, "FigS2_4x4_Transition_Mortality_Heatmaps")


# ==============================================================================
# SUPPLEMENTARY FIGURE S3: Missingness Audit & Overlap-Weighting Love Plots
# ==============================================================================
def make_figs3():
    fig = plt.figure(figsize=(14.6, 5.6))
    gs = gridspec.GridSpec(1, 3, figure=fig, wspace=0.35, width_ratios=[1.1, 1.0, 0.95])

    # Panel a: CVP-Stratified Mortality (Measured vs Unmeasured)
    ax_a = fig.add_subplot(gs[0, 0])
    style_ax(ax_a, grid_axis="y")
    cvp_rows = {r["Analysis"]: r for r in M["missingness_sensitivity"]["cvp_stratified"]}
    subs = ["S0", "S1", "S2", "S3"]
    x = np.arange(4)
    w = 0.34
    cvp_yes = [cvp_rows["MIMIC-IV_CVP_Observed"][f"{s}_mort_pct"] for s in subs]
    cvp_no  = [cvp_rows["MIMIC-IV_CVP_Unobserved"][f"{s}_mort_pct"] for s in subs]
    ax_a.bar(x - w/2, cvp_yes, width=w, color=C_MIMIC, alpha=0.88, label="CVP Measured")
    ax_a.bar(x + w/2, cvp_no, width=w, color="#94A3B8", alpha=0.88, label="CVP Unmeasured")
    for i in range(4):
        ax_a.text(x[i] - w/2, cvp_yes[i] + 0.6, f"{cvp_yes[i]:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=C_MIMIC)
        ax_a.text(x[i] + w/2, cvp_no[i] + 0.6, f"{cvp_no[i]:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#475569")
    ax_a.set_xticks(x)
    ax_a.set_xticklabels(subs, fontsize=10.5, fontweight="bold")
    ax_a.set_ylim(0, 35)
    ax_a.set_ylabel("28-Day Mortality in MIMIC-IV (%)")
    ax_a.set_title("Risk Stratification Within CVP Strata", pad=10)
    ax_a.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=9.0)
    add_panel_label(ax_a, "a", x=-0.16, y=1.05)

    # Panel b: MIMIC-IV Overlap-Weighting Love Plot (S3)
    ax_b = fig.add_subplot(gs[0, 1])
    style_ax(ax_b, grid_axis="x")
    bal_m = sorted([r for r in S["ow_covariate_balance_s3"] if r["Database"] == "MIMIC-IV"],
                   key=lambda z: z["SMD_Unweighted"])
    nice_cov = {
        "age_at_intime": "Age", "male": "Male Sex", "cvicu": "Cardiac/CVICU", "chf": "Heart Failure",
        "ckd": "Chronic Kidney Dis.", "liver": "Liver Disease", "sepsis": "Sepsis-3", "shock": "Shock",
        "vaso_any_24h": "Vasopressor (24 h)", "invasive_vent_24h": "Invasive Vent (24 h)",
        "age_num": "Age", "cardiac_icu": "Cardiac/CTICU", "sepsis_dx": "Sepsis Diagnosis",
        "apachescore": "APACHE IV Score", "vaso_d1": "Vasopressor (Day 1)", "imv_d1": "Invasive Vent (Day 1)"
    }
    yb = np.arange(len(bal_m))
    ax_b.axvline(0.10, color="#B8332A", linestyle="--", lw=1.1, label="SMD = 0.10 Threshold")
    ax_b.scatter([r["SMD_Unweighted"] for r in bal_m], yb, s=62, color="#DC2626", marker="o", label="Unweighted", zorder=4)
    ax_b.scatter([r["SMD_OverlapWeighted"] for r in bal_m], yb, s=68, color="#0F766E", marker="D", label="Overlap-Weighted", zorder=5)
    for idx, r in enumerate(bal_m):
        ax_b.plot([r["SMD_OverlapWeighted"], r["SMD_Unweighted"]], [idx, idx], color="#CBD5E1", lw=1.3, zorder=2)
    ax_b.set_yticks(yb)
    ax_b.set_yticklabels([nice_cov.get(r["Covariate"], r["Covariate"]) for r in bal_m], fontsize=9.2, fontweight="bold")
    ax_b.set_xlim(-0.02, 0.42)
    ax_b.set_xlabel("Absolute Standardized Mean Difference")
    ax_b.set_title("MIMIC-IV S3 Covariate Balance (Love Plot)", pad=10)
    ax_b.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=8.4)
    add_panel_label(ax_b, "b", x=-0.28, y=1.05)

    # Panel c: eICU-CRD Overlap-Weighting Love Plot (S3)
    ax_c = fig.add_subplot(gs[0, 2])
    style_ax(ax_c, grid_axis="x")
    bal_e = sorted([r for r in S["ow_covariate_balance_s3"] if r["Database"] == "eICU-CRD"],
                   key=lambda z: z["SMD_Unweighted"])
    yc = np.arange(len(bal_e))
    ax_c.axvline(0.10, color="#B8332A", linestyle="--", lw=1.1, label="SMD = 0.10")
    ax_c.scatter([r["SMD_Unweighted"] for r in bal_e], yc, s=62, color="#DC2626", marker="o", label="Unweighted", zorder=4)
    ax_c.scatter([r["SMD_OverlapWeighted"] for r in bal_e], yc, s=68, color="#0F766E", marker="D", label="Overlap-Weighted", zorder=5)
    for idx, r in enumerate(bal_e):
        ax_c.plot([r["SMD_OverlapWeighted"], r["SMD_Unweighted"]], [idx, idx], color="#CBD5E1", lw=1.3, zorder=2)
    ax_c.set_yticks(yc)
    ax_c.set_yticklabels([nice_cov.get(r["Covariate"], r["Covariate"]) for r in bal_e], fontsize=9.2, fontweight="bold")
    ax_c.set_xlim(-0.015, 0.14)
    ax_c.set_xlabel("Absolute Standardized Mean Difference")
    ax_c.set_title("eICU-CRD S3 Covariate Balance (Love Plot)", pad=10)
    ax_c.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor=C_GRID, fontsize=8.4)
    add_panel_label(ax_c, "c", x=-0.28, y=1.05)

    save_all_formats(fig, "FigS3_Missingness_and_OW_LovePlot")


# ==============================================================================
# SUPPLEMENTARY FIGURE S4: Cross-ICU Careunit / Unittype Transportability
# ==============================================================================
def make_figs4():
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.4))
    plt.subplots_adjust(wspace=0.32)

    for ax, db, col, title, pl in [
        (axes[0], "MIMIC-IV", C_MIMIC, "MIMIC-IV: S3 vs S0 Across 6 ICU Care Units", "a"),
        (axes[1], "eICU-CRD", C_EICU, "eICU-CRD: S3 vs S0 Across 5 Hospital ICU Types", "b"),
    ]:
        style_ax(ax, grid_axis="x")
        rows = [r for r in S["cross_icu_transportability"] if r["Database"] == db]
        y = np.arange(len(rows))[::-1]
        ax.axvline(1.0, color="#475569", linestyle="--", lw=1.1, zorder=1)
        for idx, r in enumerate(rows):
            ax.errorbar(r["OR"], y[idx], xerr=[[r["OR"] - r["CI_lo"]], [r["CI_hi"] - r["OR"]]],
                        fmt="D", color=col, markersize=7.2, elinewidth=1.8, capsize=3.2, zorder=4)
            ax.text(r["CI_hi"] * 1.05, y[idx], f"{r['OR']:.2f} ({r['CI_lo']:.2f}–{r['CI_hi']:.2f})",
                    va="center", fontsize=9.0, fontweight="bold", color=col)
        ax.set_xscale("log")
        ax.set_xticks([1.0, 1.5, 2.0, 3.0, 5.0, 8.0] if db == "MIMIC-IV" else [1.0, 1.5, 2.0, 3.0, 5.0])
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.get_xaxis().set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xlim(0.75, 18.0 if db == "MIMIC-IV" else 7.5)
        ax.set_yticks(y)
        ax.set_yticklabels([f"{r['Stratum']}\n(n={r['N']:,})" for r in rows], fontsize=9.6, fontweight="bold")
        ax.set_xlabel("Adjusted Mortality Odds Ratio, Log Scale (95% CI)")
        ax.set_title(title, pad=10)
        add_panel_label(ax, pl, x=-0.24, y=1.04)

    save_all_formats(fig, "FigS4_Cross_ICU_Transportability")


# ==============================================================================
# WIDESCREEN GRAPHICAL ABSTRACT (With Embedded Real Data Mini-Charts)
# ==============================================================================
def make_graphical_abstract():
    fig = plt.figure(figsize=(14.4, 7.2))
    fig.patch.set_facecolor("#FFFFFF")

    # Top editorial banner
    ax_top = fig.add_axes([0.02, 0.85, 0.96, 0.12])
    ax_top.axis("off")
    ax_top.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.01,rounding_size=0.04",
                                    facecolor="#1E3A5F", edgecolor="none"))
    ax_top.text(0.5, 0.62, "Dynamic Volume Subtyping & Fluid Treatment Heterogeneity in 145,667 Critically Ill Adults",
                ha="center", va="center", fontsize=16.5, fontweight="bold", color="#FFFFFF")
    ax_top.text(0.5, 0.24, "Missing-Tolerant Marginalized EM-GMM Derivation (MIMIC-IV, N = 50,255) & Zero-Refit Multicenter Validation (eICU-CRD, 206 Hospitals, N = 95,412)",
                ha="center", va="center", fontsize=10.8, color="#DBEAFE")

    # 3 Column Background Cards
    card_specs = [
        (0.02, 0.11, 0.30, 0.71, "#EFF6FF", "#93C5FD", "1. Four Reproducible Subtypes"),
        (0.35, 0.11, 0.30, 0.71, "#FFFBEB", "#FCD34D", "2. Day 1 → Day 2 Trajectories"),
        (0.68, 0.11, 0.30, 0.71, "#FEF2F2", "#FCA5A5", "3. Causal Fluid HTE & Bolus"),
    ]
    for x0, y0, w0, h0, fc, ec, title in card_specs:
        ax_bg = fig.add_axes([x0, y0, w0, h0])
        ax_bg.axis("off")
        ax_bg.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.01,rounding_size=0.03",
                                       facecolor=fc, edgecolor=ec, lw=1.4))
        ax_bg.text(0.5, 0.94, title, ha="center", va="top", fontsize=12.5, fontweight="bold", color="#0F172A")

    # Mini-Plot 1: Polar Radar inside Card 1
    ax1 = fig.add_axes([0.055, 0.35, 0.23, 0.36], polar=True)
    ax1.set_facecolor("#FFFFFF")
    doms = ["CVP", "BNP", "Cr", "Lactate", "−Hct/Alb", "+Bal/−UO"]
    angs = np.linspace(0, 2 * np.pi, 6, endpoint=False).tolist() + [0]
    for k in range(4):
        s = f"S{k}"
        cz = M["external_validation_agreement"]["mimic_centroids_z"][s]
        vs = [cz["CVP"], cz["Natriuretic_Peptide"], cz["Creatinine"], cz["Lactate"],
              -0.5*(cz["Hematocrit"]+cz["Albumin"]), 0.5*(cz["Net_Fluid_Balance"]-cz["Urine_Output"])]
        vs += vs[:1]
        ax1.plot(angs, vs, lw=2.0, color=PAL[s])
        ax1.fill(angs, vs, color=PAL[s], alpha=0.10)
    ax1.set_theta_offset(np.pi / 2)
    ax1.set_theta_direction(-1)
    ax1.set_xticks(angs[:-1])
    ax1.set_xticklabels(doms, fontsize=8.4, fontweight="bold")
    ax1.tick_params(axis="x", pad=5)
    ax1.set_yticks([0, 1])
    ax1.set_yticklabels(["", ""], fontsize=7)
    ax1.set_ylim(-1.1, 1.35)

    ax1_txt = fig.add_axes([0.035, 0.13, 0.27, 0.18])
    ax1_txt.axis("off")
    ax1_txt.text(0.5, 0.88, "eICU Cosine Similarity: 0.934–0.988", ha="center", va="top", fontsize=9.8, fontweight="bold", color="#1E3A5F")
    ax1_txt.text(0.5, 0.50, "• S3 (Congested, 23%): CXR Edema 41%, AKI 59%\n• S3 vs S0 Mortality: MIMIC OR 2.24 | eICU OR 1.83\n• LOFO Ablation (Drop CVP/BNP): OR 2.27 (Invariant)",
                 ha="center", va="top", fontsize=8.8, color="#1E293B", linespacing=1.42)

    # Mini-Plot 2: Trajectory OR Bars inside Card 2
    ax2 = fig.add_axes([0.39, 0.37, 0.23, 0.33])
    style_ax(ax2, grid_axis="y")
    ax2.set_facecolor("#FFFFFF")
    t_lbls = ["Never\nS3", "Early\nResolv.", "New\nOnset", "Persist.\nS3"]
    m_ors = [1.00, 1.19, 2.55, 2.63]
    e_ors = [1.00, 1.04, 1.65, 1.64]
    xt = np.arange(4)
    ax2.bar(xt - 0.18, m_ors, width=0.34, color=C_MIMIC, label="MIMIC-IV")
    ax2.bar(xt + 0.18, e_ors, width=0.34, color=C_EICU, label="eICU-CRD")
    ax2.axhline(1.0, color="#64748B", ls="--", lw=0.9)
    ax2.set_xticks(xt)
    ax2.set_xticklabels(t_lbls, fontsize=8.6, fontweight="bold")
    ax2.set_ylabel("Adj. Mortality OR", fontsize=9.0, fontweight="bold")
    ax2.set_ylim(0, 3.1)
    ax2.legend(loc="upper left", fontsize=8.0, frameon=False)

    ax2_txt = fig.add_axes([0.365, 0.13, 0.27, 0.18])
    ax2_txt.axis("off")
    ax2_txt.text(0.5, 0.88, "Early-Resolved S3 Normalizes Risk", ha="center", va="top", fontsize=9.8, fontweight="bold", color="#92400E")
    ax2_txt.text(0.5, 0.50, "• Early-Resolved eICU OR 1.04 (P = 0.42)\n• Persistent vs Early-Resolved: OR 2.21 | 1.57\n• Day-2 Continuous NRI: +0.317 | +0.244",
                 ha="center", va="top", fontsize=8.8, color="#1E293B", linespacing=1.42)

    # Mini-Plot 3: Overlap-Weighted Active Decongestion ARD inside Card 3
    ax3 = fig.add_axes([0.72, 0.37, 0.23, 0.33])
    style_ax(ax3, grid_axis="y")
    ax3.set_facecolor("#FFFFFF")
    ow_m = [-5.53, -6.42, -8.51, -13.22]
    ow_e = [-1.81, -0.28, -1.85, -3.83]
    ax3.bar(xt - 0.18, ow_m, width=0.34, color=C_MIMIC, label="MIMIC OW")
    ax3.bar(xt + 0.18, ow_e, width=0.34, color=C_EICU, label="eICU OW")
    ax3.axhline(0.0, color="#334155", lw=0.9)
    ax3.set_xticks(xt)
    ax3.set_xticklabels(["S0", "S1", "S2", "S3"], fontsize=9.2, fontweight="bold")
    ax3.set_ylabel("OW ARD (%)", fontsize=9.0, fontweight="bold")
    ax3.set_ylim(-15.5, 1.5)
    ax3.text(3 - 0.18, -13.6, "NNT 8", ha="center", va="top", fontsize=8.2, fontweight="bold", color=PAL["S3"])
    ax3.legend(loc="lower left", fontsize=8.0, frameon=False)

    ax3_txt = fig.add_axes([0.695, 0.13, 0.27, 0.18])
    ax3_txt.axis("off")
    ax3_txt.text(0.5, 0.88, "2.1–2.4× Larger Causal Decongestion Gain", ha="center", va="top", fontsize=9.8, fontweight="bold", color="#991B1B")
    ax3_txt.text(0.5, 0.50, "• S3 OW ARD: −13.2% (NNT 8) | −3.8% (NNT 26)\n• Blunted Bolus Response: S2 OR 0.63, S3 OR 0.72\n• Unconditioned Furosemide Neutral (OR 1.00/0.93)",
                 ha="center", va="top", fontsize=8.8, color="#1E293B", linespacing=1.42)

    # Bottom Take-Home Strip
    ax_bot = fig.add_axes([0.02, 0.02, 0.96, 0.07])
    ax_bot.axis("off")
    ax_bot.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.01,rounding_size=0.04",
                                    facecolor="#F1F5F9", edgecolor="#CBD5E1", lw=1.0))
    ax_bot.text(0.5, 0.5,
                "Clinical Take-Home: Missing-tolerant dynamic subtyping identifies Congested-Cardiorenal (S3) patients who fail crystalloid boluses yet derive >2× greater causal survival benefit from achieved active decongestion.",
                ha="center", va="center", fontsize=10.2, fontweight="bold", color="#0F172A")

    save_all_formats(fig, "Graphical_Abstract_CriticalCare")


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    make_figs1()
    make_figs2()
    make_figs3()
    make_figs4()
    make_graphical_abstract()
    print("\nALL 9 TOP-JOURNAL FIGURES & GRAPHICAL ABSTRACT GENERATED SUCCESSFULLY!")
