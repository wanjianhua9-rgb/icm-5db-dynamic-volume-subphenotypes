import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch, FancyBboxPatch

OUT_DIR = Path('/Volumes/万剑华硬盘/液体管理/output/Dynamic_Volume_Subtypes_CC_v1')
FIG_DIR = OUT_DIR / 'figures'
TAB_DIR = OUT_DIR / 'tables'
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Critical Care Publication Typography & Palette
plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['Times New Roman', 'DejaVu Serif', 'Times'],
    'font.size': 11,
    'axes.titlesize': 12.5,
    'axes.titleweight': 'bold',
    'axes.labelsize': 11.5,
    'axes.labelweight': 'bold',
    'xtick.labelsize': 10.5,
    'ytick.labelsize': 10.5,
    'legend.fontsize': 9.8,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'figure.facecolor': 'white',
    'axes.facecolor': 'white',
    'savefig.facecolor': 'white',
})

PAL = ['#1B4F72', '#2E86AB', '#E67E22', '#C0392B']  # S0 Navy, S1 Teal, S2 Amber, S3 Crimson
SLABELS = [
    'S0: Normovolemic',
    'S1: High-Output / Decongesting',
    'S2: Vasodilated / Hemodiluted',
    'S3: Congested-Cardiorenal',
]
SHORT_LABELS = ['S0\nNormovolemic', 'S1\nHigh-Output', 'S2\nVasodilated', 'S3\nCongested-\nCardiorenal']


def save_fig(fig, stem):
    fig.savefig(FIG_DIR / f'{stem}.png', dpi=300, bbox_inches='tight')
    fig.savefig(FIG_DIR / f'{stem}.pdf', dpi=300, bbox_inches='tight')
    try:
        from PIL import Image
        im = Image.open(FIG_DIR / f'{stem}.png')
        im.save(FIG_DIR / f'{stem}.tiff', compression='tiff_lzw', dpi=(300, 300))
    except Exception:
        pass
    plt.close(fig)
    print(f"Saved {stem} (.png/.pdf/.tiff)")


def draw_sankey(ax, df4, title_str, total_n):
    """Draw a publication-grade alluvial/Sankey diagram for 4x4 Day 1 -> Day 2 transitions."""
    mat = df4.pivot(index='subtype_d1', columns='subtype_d2', values='N').to_numpy(dtype=float)
    row_sums = mat.sum(axis=1)
    col_sums = mat.sum(axis=0)
    gap = 0.045 * total_n

    # Compute y-positions for left (Day 1) and right (Day 2) nodes (top = S0, bottom = S3)
    def get_boxes(sums):
        boxes = []
        y = 0.0
        for s in sums:
            boxes.append((y, y + s))
            y += s + gap
        return boxes, y - gap

    left_boxes, total_h = get_boxes(row_sums)
    right_boxes, _ = get_boxes(col_sums)

    # Track current offsets within each box
    left_cur = [b[0] for b in left_boxes]
    right_cur = [b[0] for b in right_boxes]

    x_left_edge = 0.18
    x_right_edge = 0.82
    bar_w = 0.07

    # Draw ribbons (draw S3-related ribbons last so they stand out cleanly)
    order = [(r, c) for r in range(4) for c in range(4)]
    order.sort(key=lambda rc: (1 if (rc[0] == 3 or rc[1] == 3) else 0, rc[0], rc[1]))

    # Pre-calculate exact y-spans in standard order first
    spans = {}
    for r in range(4):
        for c in range(4):
            v = mat[r, c]
            y0_l, y1_l = left_cur[r], left_cur[r] + v
            y0_r, y1_r = right_cur[c], right_cur[c] + v
            left_cur[r] = y1_l
            right_cur[c] = y1_r
            spans[(r, c)] = (y0_l, y1_l, y0_r, y1_r)

    for r, c in order:
        v = mat[r, c]
        if v <= 0:
            continue
        y0_l, y1_l, y0_r, y1_r = spans[(r, c)]
        # Color: emphasize S3 persistence (crimson), new-onset S3 (dark amber-red), early-resolved S3 (teal)
        if r == 3 and c == 3:
            col = '#C0392B'; alpha = 0.72
        elif r != 3 and c == 3:
            col = '#D35400'; alpha = 0.58
        elif r == 3 and c != 3:
            col = '#2E86AB'; alpha = 0.52
        else:
            col = PAL[r]; alpha = 0.28

        xm1 = x_left_edge + 0.28 * (x_right_edge - x_left_edge)
        xm2 = x_left_edge + 0.72 * (x_right_edge - x_left_edge)
        verts = [
            (x_left_edge, y0_l),
            (xm1, y0_l), (xm2, y0_r), (x_right_edge, y0_r),
            (x_right_edge, y1_r),
            (xm2, y1_r), (xm1, y1_l), (x_left_edge, y1_l),
            (x_left_edge, y0_l),
        ]
        codes = [
            MplPath.MOVETO,
            MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
            MplPath.LINETO,
            MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
            MplPath.CLOSEPOLY,
        ]
        patch = PathPatch(MplPath(verts, codes), facecolor=col, edgecolor='none', alpha=alpha)
        ax.add_patch(patch)

    # Draw node bars and labels
    node_names = ['S0', 'S1', 'S2', 'S3']
    for i in range(4):
        # Left node
        yl0, yl1 = left_boxes[i]
        rect_l = mpatches.Rectangle((x_left_edge - bar_w, yl0), bar_w, yl1 - yl0,
                                    facecolor=PAL[i], edgecolor='white', lw=1.2)
        ax.add_patch(rect_l)
        pct_l = 100.0 * row_sums[i] / total_n
        ax.text(x_left_edge - bar_w - 0.02, (yl0 + yl1) / 2,
                f"{node_names[i]}\n{pct_l:.1f}%", ha='right', va='center',
                fontsize=9.8, fontweight='bold', color=PAL[i])

        # Right node
        yr0, yr1 = right_boxes[i]
        rect_r = mpatches.Rectangle((x_right_edge, yr0), bar_w, yr1 - yr0,
                                    facecolor=PAL[i], edgecolor='white', lw=1.2)
        ax.add_patch(rect_r)
        pct_r = 100.0 * col_sums[i] / total_n
        ax.text(x_right_edge + bar_w + 0.02, (yr0 + yr1) / 2,
                f"{node_names[i]}\n{pct_r:.1f}%", ha='left', va='center',
                fontsize=9.8, fontweight='bold', color=PAL[i])

    # Column headers
    ax.text(x_left_edge - bar_w / 2, -0.055 * total_h, 'Day 1\n(0–24 h)', ha='center', va='bottom',
            fontsize=10.5, fontweight='bold', color='#222222')
    ax.text(x_right_edge + bar_w / 2, -0.055 * total_h, 'Day 2\n(24–48 h)', ha='center', va='bottom',
            fontsize=10.5, fontweight='bold', color='#222222')

    # Annotate key S3 flow percentages
    s3_pers_pct = 100.0 * mat[3, 3] / row_sums[3]
    s3_res_pct = 100.0 * (row_sums[3] - mat[3, 3]) / row_sums[3]
    ax.text(0.50, total_h * 1.045,
            f"Among Day-1 S3: {s3_pers_pct:.1f}% Persistent S3  |  {s3_res_pct:.1f}% Early-Resolved",
            ha='center', va='top', fontsize=9.5, fontweight='bold', color='#922B21',
            bbox=dict(boxstyle='round,pad=0.3', facecolor='#FDF2E9', edgecolor='#C0392B', lw=0.8))

    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(total_h * 1.13, -0.14 * total_h)
    ax.axis('off')
    ax.set_title(title_str, pad=10)


def main():
    m = json.loads((OUT_DIR / 'master_results.json').read_text())
    t1 = pd.read_csv(TAB_DIR / 'Table1_MIMIC_subtypes.csv')
    t2 = pd.read_csv(TAB_DIR / 'Table2_eICU_projected_subtypes.csv')
    t3a = pd.read_csv(TAB_DIR / 'Table3a_MIMIC_dynamic_trajectories_death28d.csv')
    t3b = pd.read_csv(TAB_DIR / 'Table3b_eICU_dynamic_trajectories_hospdeath.csv')
    m4x4 = pd.read_csv(TAB_DIR / 'TableS3a_MIMIC_4x4_transitions.csv')
    e4x4 = pd.read_csv(TAB_DIR / 'TableS3b_eICU_4x4_transitions.csv')
    t4 = pd.read_csv(TAB_DIR / 'Table4_fluid_HTE_dualDB.csv')
    s1 = pd.read_csv(TAB_DIR / 'TableS1_model_selection.csv')
    s2 = pd.read_csv(TAB_DIR / 'TableS2_missingness_cvp_stratified.csv')
    s6 = pd.read_csv(TAB_DIR / 'TableS6_bolus_responsiveness.csv')
    s7 = pd.read_csv(TAB_DIR / 'TableS7_subgroups_dualDB.csv')

    # =========================================================================
    # FIGURE 1: 3-Panel Composite (10-Feature Profile + 6-Axis Radar + Outcomes)
    # =========================================================================
    fig = plt.figure(figsize=(16.5, 10.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1.0], width_ratios=[1.05, 1.15], hspace=0.34, wspace=0.26)

    # Panel A (top, spanning both columns): 10-Feature Standardized Centroids
    ax_a = fig.add_subplot(gs[0, :])
    feats = ['CVP', 'Natriuretic_Peptide', 'MAP', 'Lactate', 'Creatinine', 'BUN_Cr_Ratio', 'Hematocrit', 'Albumin', 'Urine_Output', 'Net_Fluid_Balance']
    f_disp = ['CVP', 'NT-proBNP / BNP', 'MAP', 'Lactate', 'Creatinine', 'BUN / Cr', 'Hematocrit', 'Albumin', 'Urine Output', '24-h Net Balance']
    x = np.arange(len(feats))
    mimic_z = m['external_validation_agreement']['mimic_centroids_z']
    eicu_z = m['external_validation_agreement']['eicu_proj_centroids_z']
    cos = m['external_validation_agreement']['centroid_cosine_sim_s0_s3']

    ax_a.axhline(0, color='#888888', lw=1.0, ls=':')
    for k in range(4):
        ym = [mimic_z[f'S{k}'][f] for f in feats]
        ye = [eicu_z[f'S{k}'][f] for f in feats]
        ax_a.plot(x, ym, color=PAL[k], lw=2.6, marker='o', ms=7.0, label=f"{SLABELS[k]} (Cosine r = {cos[k]:.3f})")
        ax_a.plot(x, ye, color=PAL[k], lw=1.8, ls='--', marker='s', ms=5.2, alpha=0.75)

    ax_a.set_xticks(x)
    ax_a.set_xticklabels(f_disp, fontsize=10.5)
    ax_a.set_ylabel('Standardized Centroid (Z-score)')
    ax_a.set_title('A. Harmonized 10-Indicator Physiological Profiles (Solid: MIMIC-IV Derivation; Dashed: eICU-CRD Zero-Refit Projection)')
    ax_a.set_ylim(-1.25, 1.65)
    ax_a.grid(axis='y', alpha=0.25)
    ax_a.legend(loc='upper left', frameon=True, framealpha=0.95, ncol=2, fontsize=9.8)

    # Panel B (bottom-left): Polar / Radar Chart across 6 Core Physiological Axes
    ax_b = fig.add_subplot(gs[1, 0], polar=True)
    radar_feats = ['CVP', 'Natriuretic_Peptide', 'Lactate', 'Creatinine', 'Net_Fluid_Balance', 'Urine_Output']
    radar_lbls = ['Venous Pressure\n(CVP)', 'Atrial Stretch\n(NP)', 'Hypoperfusion\n(Lactate)', 'Renal Injury\n(Creatinine)', 'Fluid Overload\n(Net Balance)', 'Diuretic Output\n(Urine)']
    angles = np.linspace(0, 2 * np.pi, len(radar_feats), endpoint=False).tolist()
    angles += angles[:1]
    ax_b.set_theta_offset(np.pi / 2)
    ax_b.set_theta_direction(-1)
    for k in range(4):
        vals = [mimic_z[f'S{k}'][f] for f in radar_feats]
        vals += vals[:1]
        ax_b.plot(angles, vals, color=PAL[k], lw=2.3, label=f'S{k}')
        ax_b.fill(angles, vals, color=PAL[k], alpha=0.10 if k != 3 else 0.18)
    ax_b.set_xticks(angles[:-1])
    ax_b.set_xticklabels(radar_lbls, fontsize=9.5, fontweight='bold')
    ax_b.set_ylim(-1.2, 1.5)
    ax_b.set_yticks([-1.0, 0.0, 1.0])
    ax_b.set_yticklabels(['-1.0', '0', '+1.0'], fontsize=8.5, color='#555555')
    ax_b.set_title('B. Six-Domain Bedside Physiological Signature', pad=18)

    # Panel C (bottom-right): External Validators & Mortality across S0-S3
    ax_c = fig.add_subplot(gs[1, 1])
    idx = np.arange(4)
    w = 0.20
    b1 = ax_c.bar(idx - 1.5*w, t1['Death_28d_pct'], width=w, color='#1B4F72', label='MIMIC-IV 28-d Mortality (%)')
    b2 = ax_c.bar(idx - 0.5*w, t2['Hosp_Death_pct'], width=w, color='#2E86AB', label='eICU-CRD Hosp. Mortality (%)')
    b3 = ax_c.bar(idx + 0.5*w, t1['CXR_Edema_pct'], width=w, color='#E67E22', alpha=0.90, label='MIMIC-IV CXR Pulm. Edema (%)')
    b4 = ax_c.bar(idx + 1.5*w, t1['AKI_7d_pct'], width=w, color='#C0392B', alpha=0.88, label='MIMIC-IV 7-d KDIGO AKI (%)')
    for bars in [b1, b2, b3, b4]:
        for bar in bars:
            h = bar.get_height()
            ax_c.text(bar.get_x() + bar.get_width()/2, h + 0.9, f'{h:.1f}', ha='center', va='bottom', fontsize=8.2, fontweight='bold')
    ax_c.set_xticks(idx)
    ax_c.set_xticklabels(SHORT_LABELS)
    ax_c.set_ylabel('Prevalence / Event Rate (%)')
    ax_c.set_ylim(0, 69)
    ax_c.set_title('C. Mortality, Acute Kidney Injury & Radiographic Congestion')
    ax_c.grid(axis='y', alpha=0.25)
    ax_c.legend(loc='upper left', frameon=True, framealpha=0.95, ncol=2, fontsize=9.0)

    save_fig(fig, 'Fig1_Subtype_Profiles_and_Validation')

    # =========================================================================
    # FIGURE 2: 4-Panel Composite (Dual-DB Alluvial Sankey + Trajectory OR Forest)
    # =========================================================================
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 11.2), gridspec_kw={'height_ratios': [1.12, 1.0]})
    draw_sankey(axes[0, 0], m4x4, 'A. MIMIC-IV Day 1 → Day 2 Dynamic Transitions (N = 29,956)', int(m4x4['N'].sum()))
    draw_sankey(axes[0, 1], e4x4, 'B. eICU-CRD Day 1 → Day 2 Dynamic Transitions (N = 53,874)', int(e4x4['N'].sum()))

    traj_names_clean = ['Persistently\nNon-Congested\n(Ref)', 'Early-Resolved S3\n(S3 → non-S3)', 'New-Onset S3\n(non-S3 → S3)', 'Persistent S3\n(S3 → S3)']
    for col_i, (df_t, pvr, title_str) in enumerate([
        (t3a, m['dynamic_trajectories']['mimic_pers_vs_res_death28d'], 'C. MIMIC-IV Adjusted 28-d Mortality OR (N = 29,956)'),
        (t3b, m['dynamic_trajectories']['eicu_pers_vs_res_death'], 'D. eICU-CRD Adjusted Hosp. Mortality OR (N = 53,874)'),
    ]):
        ax = axes[1, col_i]
        y_pos = np.arange(4)
        colors_t = ['#1B4F72', '#2E86AB', '#E67E22', '#C0392B']
        ax.axvline(1.0, color='#666666', ls='--', lw=1.2)
        for i in range(4):
            row = df_t.iloc[i]
            or_v, lo, hi = row['Adj_OR'], row['CI_lo'], row['CI_hi']
            ax.errorbar(or_v, y_pos[i], xerr=[[or_v - lo], [hi - or_v]], fmt='o', color=colors_t[i], ms=9, lw=2.4, capsize=5)
            lbl_txt = f"Ref ({row['Rate_pct']:.1f}%)" if i == 0 else f"OR {or_v:.2f} ({lo:.2f}–{hi:.2f}) | {row['Rate_pct']:.1f}%"
            ax.text(hi + 0.08, y_pos[i], lbl_txt, va='center', ha='left', fontsize=9.8, fontweight='bold', color='#111111')
        ax.set_yticks(y_pos)
        ax.set_yticklabels(traj_names_clean)
        ax.invert_yaxis()
        ax.set_xlabel('Adjusted Odds Ratio (95% CI)')
        ax.set_xlim(0.75, 4.65 if col_i == 0 else 3.35)
        ax.set_title(title_str)
        ax.grid(axis='x', alpha=0.25)
        ax.text(0.98, 0.94, f"Persistent vs Early-Resolved S3:\nOR = {pvr['or']:.2f} ({pvr['ci_lo']:.2f}–{pvr['ci_hi']:.2f}), P < 0.0001",
                transform=ax.transAxes, ha='right', va='top', fontsize=9.3,
                bbox=dict(boxstyle='round,pad=0.4', facecolor='#FDF2E9', edgecolor='#C0392B', lw=1.0))

    fig.tight_layout(h_pad=2.4, w_pad=2.6)
    save_fig(fig, 'Fig2_Dynamic_Sankey_and_Trajectories')

    # =========================================================================
    # FIGURE 3: 3-Panel Dual-Scale Fluid HTE (Positive ARD + Decongestion ARD/NNT + OR Forest)
    # =========================================================================
    fig = plt.figure(figsize=(16.5, 10.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 0.95], hspace=0.35, wspace=0.24)

    # Panel A: Positive Balance (+1 L) ARD
    ax = fig.add_subplot(gs[0, 0])
    m_pos = t4[(t4['Database'] == 'MIMIC-IV') & (t4['Exposure'] == 'Net_Balance_+1L_day')].reset_index(drop=True)
    e_pos = t4[(t4['Database'] == 'eICU-CRD') & (t4['Exposure'] == 'Net_Balance_+1L_24_48h')].reset_index(drop=True)
    x = np.arange(4); w = 0.34
    ax.axhline(0, color='#444444', lw=1.0)
    ax.bar(x - w/2, m_pos['ARD_pct'], width=w, color='#C0392B', alpha=0.88,
           yerr=[m_pos['ARD_pct'] - m_pos['ARD_CI_lo'], m_pos['ARD_CI_hi'] - m_pos['ARD_pct']], capsize=4, label='MIMIC-IV (+1 L/day, 24–72 h → 28-d Death)')
    ax.bar(x + w/2, e_pos['ARD_pct'], width=w, color='#E67E22', alpha=0.88,
           yerr=[e_pos['ARD_pct'] - e_pos['ARD_CI_lo'], e_pos['ARD_CI_hi'] - e_pos['ARD_pct']], capsize=4, label='eICU-CRD (+1 L, 24–48 h → Hosp. Death)')
    for i in range(4):
        ax.text(x[i] - w/2, m_pos.loc[i, 'ARD_CI_hi'] + 0.22, f"+{m_pos.loc[i, 'ARD_pct']:.2f}%", ha='center', va='bottom', fontsize=9, fontweight='bold', color='#922B21')
        ax.text(x[i] + w/2, e_pos.loc[i, 'ARD_CI_hi'] + 0.22, f"+{e_pos.loc[i, 'ARD_pct']:.2f}%", ha='center', va='bottom', fontsize=9, fontweight='bold', color='#B9770E')
    ax.set_xticks(x); ax.set_xticklabels(SHORT_LABELS)
    ax.set_ylabel('Marginal Absolute Risk Difference (%)')
    ax.set_ylim(-0.5, 8.3)
    ax.set_title('A. Positive Fluid Balance (+1 L): Universal Absolute Harm')
    ax.grid(axis='y', alpha=0.25)
    ax.legend(loc='upper right', frameon=True, fontsize=9.0)

    # Panel B: Active Decongestion (< -0.5 L/day) ARD + Implied NNT
    ax2 = fig.add_subplot(gs[0, 1])
    m_neg = t4[(t4['Database'] == 'MIMIC-IV') & (t4['Exposure'] == 'Negative_Balance_lt_neg0.5L')].reset_index(drop=True)
    e_neg = t4[(t4['Database'] == 'eICU-CRD') & (t4['Exposure'] == 'Negative_Balance_lt_neg0.5L')].reset_index(drop=True)
    ax2.axhline(0, color='#444444', lw=1.0)
    ax2.bar(x - w/2, m_neg['ARD_pct'], width=w, color='#1B4F72', alpha=0.92,
            yerr=[m_neg['ARD_pct'] - m_neg['ARD_CI_lo'], m_neg['ARD_CI_hi'] - m_neg['ARD_pct']], capsize=4, label='MIMIC-IV (< −0.5 L/day, 24–72 h → 28-d Death)')
    ax2.bar(x + w/2, e_neg['ARD_pct'], width=w, color='#2E86AB', alpha=0.92,
            yerr=[e_neg['ARD_pct'] - e_neg['ARD_CI_lo'], e_neg['ARD_CI_hi'] - e_neg['ARD_pct']], capsize=4, label='eICU-CRD (< −0.5 L, 24–48 h → Hosp. Death)')
    for i in range(4):
        m_val = m_neg.loc[i, 'ARD_pct']
        e_val = e_neg.loc[i, 'ARD_pct']
        nnt_m = int(round(100.0 / abs(m_val)))
        ax2.text(x[i] - w/2, m_neg.loc[i, 'ARD_CI_lo'] - 0.35, f"{m_val:.2f}%\n(NNT≈{nnt_m})", ha='center', va='top', fontsize=8.5, fontweight='bold', color='#1B4F72')
        ax2.text(x[i] + w/2, e_neg.loc[i, 'ARD_CI_lo'] - 0.35, f"{e_val:.2f}%", ha='center', va='top', fontsize=8.8, fontweight='bold', color='#1F618D')
    ax2.set_xticks(x); ax2.set_xticklabels(SHORT_LABELS)
    ax2.set_ylabel('Marginal Absolute Risk Difference (%)')
    ax2.set_ylim(-18.2, 1.8)
    ax2.set_title('B. Active Decongestion (< −0.5 L/day): 2.1×–2.2× Larger Benefit in S3')
    ax2.grid(axis='y', alpha=0.25)
    ax2.legend(loc='lower left', frameon=True, fontsize=9.0)

    # Panel C (bottom, spanning both columns): Multiplicative OR Comparison (S0 vs S3 across 3 exposures)
    ax3 = fig.add_subplot(gs[1, :])
    hte = m['fluid_hte']
    rows_c = [
        ('MIMIC-IV: Positive Balance (+1 L/day)', hte['mimic_cont_death28d']['or_s0'], hte['mimic_cont_death28d']['or_s3'], 'ROR 0.85 (P<0.001)'),
        ('eICU-CRD: Positive Balance (+1 L, 24–48 h)', hte['eicu_cont_hosp_death']['or_s0'], hte['eicu_cont_hosp_death']['or_s3'], 'ROR 0.97 (P=0.026)'),
        ('MIMIC-IV: Active Decongestion (< −0.5 L/day)', hte['mimic_negbal_death28d']['or_s0'], hte['mimic_negbal_death28d']['or_s3'], 'ROR 1.02 (P=0.84) | ARD 2.1×'),
        ('eICU-CRD: Active Decongestion (< −0.5 L)', hte['eicu_negbal_hosp_death']['or_s0'], hte['eicu_negbal_hosp_death']['or_s3'], 'ROR 0.99 (P=0.91) | ARD 2.2×'),
        ('MIMIC-IV: Furosemide Exposure (24–48 h)', hte['mimic_furo_death28d']['or_s0'], hte['mimic_furo_death28d']['or_s3'], 'ROR 0.95 (P=0.69) | Neutral'),
        ('eICU-CRD: Furosemide Exposure (24–48 h)', hte['eicu_furo_hosp_death']['or_s0'], hte['eicu_furo_hosp_death']['or_s3'], 'ROR 0.80 (P=0.15) | Neutral'),
    ]
    y_c = np.arange(len(rows_c))
    ax3.axvline(1.0, color='#666666', ls='--', lw=1.2)
    for i, (lbl, o0, o3, note) in enumerate(rows_c):
        ax3.errorbar(o0['or'], y_c[i] - 0.14, xerr=[[o0['or'] - o0['ci_lo']], [o0['ci_hi'] - o0['or']]],
                     fmt='o', color='#1B4F72', ms=7.5, lw=2.2, capsize=4, label='S0: Normovolemic' if i == 0 else None)
        ax3.errorbar(o3['or'], y_c[i] + 0.14, xerr=[[o3['or'] - o3['ci_lo']], [o3['ci_hi'] - o3['or']]],
                     fmt='s', color='#C0392B', ms=7.5, lw=2.2, capsize=4, label='S3: Congested-Cardiorenal' if i == 0 else None)
        ax3.text(1.66, y_c[i], f"S0: {o0['or']:.2f} ({o0['ci_lo']:.2f}–{o0['ci_hi']:.2f})  |  S3: {o3['or']:.2f} ({o3['ci_lo']:.2f}–{o3['ci_hi']:.2f})  [{note}]",
                 va='center', ha='left', fontsize=9.2, color='#222222')
    ax3.set_yticks(y_c)
    ax3.set_yticklabels([r[0] for r in rows_c], fontsize=10.2)
    ax3.invert_yaxis()
    ax3.set_xlim(0.32, 2.78)
    ax3.set_xticks([0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6])
    ax3.set_xlabel('Adjusted Odds Ratio (95% CI) — Multiplicative Scale')
    ax3.set_title('C. Multiplicative Scale Comparison: Achieved Decongestion Drives Survival, Whereas Unconditioned Diuretic Exposure Is Neutral')
    ax3.grid(axis='x', alpha=0.25)
    ax3.legend(loc='upper right', frameon=True, framealpha=0.95, fontsize=9.8)

    save_fig(fig, 'Fig3_DualScale_Fluid_HTE_and_NNT')

    # =========================================================================
    # FIGURE 4: 3-Panel Composite (Bolus Response + Subgroups + CVP Missingness Audit)
    # =========================================================================
    fig = plt.figure(figsize=(16.5, 10.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0], width_ratios=[1.0, 1.25], hspace=0.35, wspace=0.25)

    # Panel A (top-left): Clean Bolus Responsiveness
    ax_a = fig.add_subplot(gs[0, 0])
    y_b = np.arange(4)
    ax_a.axvline(1.0, color='#666666', ls='--', lw=1.2)
    for i in range(4):
        r = s6.iloc[i]
        ax_a.errorbar(r['Adj_OR_resp10'], y_b[i], xerr=[[r['Adj_OR_resp10'] - r['CI_lo']], [r['CI_hi'] - r['Adj_OR_resp10']]],
                      fmt='o', color=PAL[i], ms=9, lw=2.4, capsize=5)
        txt = f"Ref (Crude {r['Resp_dMAP_ge10pct']:.1f}%, MAP {r['Pre_MAP_med']:.0f})" if i == 0 else f"OR {r['Adj_OR_resp10']:.2f} ({r['CI_lo']:.2f}–{r['CI_hi']:.2f})"
        ax_a.text(r['CI_hi'] + 0.03, y_b[i], txt, va='center', ha='left', fontsize=9.4, fontweight='bold')
    ax_a.set_yticks(y_b); ax_a.set_yticklabels(SHORT_LABELS)
    ax_a.invert_yaxis()
    ax_a.set_xlim(0.45, 1.65)
    ax_a.set_xlabel('Pre-Bolus-MAP-Adjusted OR for ΔMAP ≥ 10%')
    ax_a.set_title('A. Clean Crystalloid Bolus Response (MIMIC-IV, N = 11,570)')
    ax_a.grid(axis='x', alpha=0.25)

    # Panel B (bottom-left): Missingness Audit (CVP Observed vs Unobserved)
    ax_b = fig.add_subplot(gs[1, 0])
    x = np.arange(4); w = 0.20
    lbls_s2 = ['MIMIC: CVP Obs', 'MIMIC: No CVP', 'eICU: CVP Obs', 'eICU: No CVP']
    cols_s2 = ['#1B4F72', '#5DADE2', '#C0392B', '#F1948A']
    for i in range(4):
        row = s2.iloc[i]
        vals = [row['S0_mort_pct'], row['S1_mort_pct'], row['S2_mort_pct'], row['S3_mort_pct']]
        ax_b.bar(x + (i - 1.5)*w, vals, width=w, color=cols_s2[i], label=f"{lbls_s2[i]} (n={int(row['N']):,})")
    ax_b.set_xticks(x); ax_b.set_xticklabels(SHORT_LABELS)
    ax_b.set_ylabel('Mortality Rate (%)')
    ax_b.set_ylim(0, 34)
    ax_b.set_title('B. Missingness Audit: Mortality Gradient With vs Without CVP')
    ax_b.grid(axis='y', alpha=0.25)
    ax_b.legend(loc='upper left', frameon=True, fontsize=8.8)

    # Panel C (right, spanning both rows): Dual-DB Subgroup Consistency (10 subgroups)
    ax_c = fig.add_subplot(gs[:, 1])
    sub_pairs = [
        ('Sepsis', 'Sepsis'),
        ('Non-Sepsis', 'Non-Sepsis'),
        ('Cardiac/CVICU', 'Cardiac ICU'),
        ('Non-Cardiac ICU', 'Non-Cardiac ICU'),
        ('Vasopressor', 'Vasopressor'),
        ('No Vasopressor', 'No Vasopressor'),
        ('Invasive MV', 'Invasive MV'),
        ('Non-IMV', 'Non-IMV'),
        ('Age >= 65', 'Age >= 65'),
        ('Age < 65', 'Age < 65'),
    ]
    y_s = np.arange(len(sub_pairs))
    ax_c.axvline(1.0, color='#666666', ls='--', lw=1.2)
    for i, (sm, se) in enumerate(sub_pairs):
        rm = s7[(s7['Database'] == 'MIMIC-IV') & (s7['Subgroup'] == sm)]
        re_ = s7[(s7['Database'] == 'eICU-CRD') & (s7['Subgroup'] == se)]
        if not rm.empty:
            r = rm.iloc[0]
            ax_c.errorbar(r['S3_vs_S0_OR'], y_s[i] - 0.14, xerr=[[r['S3_vs_S0_OR'] - r['CI_lo']], [r['CI_hi'] - r['S3_vs_S0_OR']]],
                          fmt='o', color='#C0392B', ms=7.2, lw=2.1, capsize=3.5, label='MIMIC-IV (28-d Death)' if i == 0 else None)
        if not re_.empty:
            r = re_.iloc[0]
            ax_c.errorbar(r['S3_vs_S0_OR'], y_s[i] + 0.14, xerr=[[r['S3_vs_S0_OR'] - r['CI_lo']], [r['CI_hi'] - r['S3_vs_S0_OR']]],
                          fmt='s', color='#1B4F72', ms=6.8, lw=2.1, capsize=3.5, label='eICU-CRD (Hosp. Death)' if i == 0 else None)
    ax_c.set_yticks(y_s)
    ax_c.set_yticklabels([p[1] for p in sub_pairs], fontsize=10.5)
    ax_c.invert_yaxis()
    ax_c.set_xlabel('Adjusted Odds Ratio for S3 vs S0 (95% CI)')
    ax_c.set_xlim(0.85, 5.35)
    ax_c.set_title('C. Subgroup Consistency Across 20 Strata in Both Databases (All P < 0.0001)')
    ax_c.grid(axis='x', alpha=0.25)
    ax_c.legend(loc='lower right', frameon=True, framealpha=0.95, fontsize=9.8)

    save_fig(fig, 'Fig4_Bolus_Subgroups_and_Robustness')

    # =========================================================================
    # SUPPLEMENTARY FIGURES S1 & S2 (for Additional File 1)
    # =========================================================================
    # FigS1: Model Selection BIC + Bootstrap ARI
    fig, ax = plt.subplots(figsize=(8.0, 5.2))
    ax.plot(s1['K'], s1['BIC'] / 1000.0, color='#1B4F72', lw=2.6, marker='o', ms=8.5, label='BIC (×10³)')
    ax.set_xlabel('Number of Subtypes (K)')
    ax.set_ylabel('BIC (×10³)', color='#1B4F72')
    ax.set_xticks(s1['K'])
    ax.grid(alpha=0.25)
    ax_r = ax.twinx()
    s1_b = s1.dropna(subset=['bootstrap_ari_5x80pct'])
    ax_r.plot(s1_b['K'], s1_b['bootstrap_ari_5x80pct'], color='#C0392B', lw=2.6, ls='--', marker='s', ms=8.5, label='5×80% Bootstrap ARI')
    ax_r.set_ylabel('Bootstrap Stability (ARI)', color='#C0392B')
    ax_r.set_ylim(0.50, 0.85)
    ax_r.spines['top'].set_visible(False)
    ax.set_title('Figure S1. Exact Marginalized EM-GMM Model Selection & Bootstrap Stability')
    l1, lb1 = ax.get_legend_handles_labels(); l2, lb2 = ax_r.get_legend_handles_labels()
    ax.legend(l1 + l2, lb1 + lb2, loc='upper right', frameon=True)
    fig.tight_layout()
    save_fig(fig, 'FigS1_Model_Selection_BIC_ARI')

    # FigS2: 4x4 Transition Mortality Heatmaps (MIMIC vs eICU)
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.5))
    for col_i, (df4, title_str, cmap_vmax) in enumerate([
        (m4x4, 'A. MIMIC-IV Day 1 → Day 2 28-d Mortality (%)', 46),
        (e4x4, 'B. eICU-CRD Day 1 → Day 2 Hosp. Mortality (%)', 30),
    ]):
        ax = axes[col_i]
        mat = df4.pivot(index='subtype_d1', columns='subtype_d2', values='Rate_pct').to_numpy()
        nmat = df4.pivot(index='subtype_d1', columns='subtype_d2', values='N').to_numpy()
        im = ax.imshow(mat, cmap='YlOrRd', vmin=0, vmax=cmap_vmax, aspect='auto')
        for r in range(4):
            for c in range(4):
                val = mat[r, c]; cnt = int(nmat[r, c])
                txt_col = 'white' if val > 0.58 * cmap_vmax else '#111111'
                ax.text(c, r, f'{val:.1f}%\n(n={cnt:,})', ha='center', va='center', color=txt_col, fontsize=9.8, fontweight='bold')
        ax.set_xticks(range(4)); ax.set_xticklabels(['Day 2: S0', 'Day 2: S1', 'Day 2: S2', 'Day 2: S3'])
        ax.set_yticks(range(4)); ax.set_yticklabels(['Day 1: S0', 'Day 1: S1', 'Day 1: S2', 'Day 1: S3'])
        ax.set_title(title_str)
        cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        cbar.set_label('Mortality (%)', fontsize=10)
    fig.tight_layout(w_pad=2.5)
    save_fig(fig, 'FigS2_4x4_Transition_Mortality_Heatmaps')

    # =========================================================================
    # GRAPHICAL ABSTRACT (16:9 Publication Visual Summary)
    # =========================================================================
    fig = plt.figure(figsize=(16.0, 9.0), facecolor='#F8F9FA')
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.axis('off')

    # Top Title Banner
    banner = FancyBboxPatch((0.3, 7.65), 15.4, 1.05, boxstyle='round,pad=0.12,rounding_size=0.15',
                            facecolor='#1B4F72', edgecolor='none')
    ax.add_patch(banner)
    ax.text(8.0, 8.33, 'Missing-Tolerant Dynamic Volume Subtyping Across 145,667 Critically Ill Adults',
            ha='center', va='center', fontsize=18, fontweight='bold', color='white')
    ax.text(8.0, 7.90, 'Derivation in MIMIC-IV (N = 50,255) & Zero-Refit Multicenter Validation in eICU-CRD (206 Hospitals, N = 95,412)',
            ha='center', va='center', fontsize=11.8, color='#D6EAF8')

    # 4 Column Cards
    card_specs = [
        (0.35, 3.55, '#1B4F72', '1. Cohort & Missing-Tolerant EM-GMM'),
        (4.25, 3.55, '#2E86AB', '2. Four Reproducible Volume Subtypes'),
        (8.15, 3.55, '#E67E22', '3. Day 1 → Day 2 Dynamic Window'),
        (12.05, 3.60, '#C0392B', '4. Actionable Fluid HTE & Bolus Response'),
    ]
    for cx, cw, col, title in card_specs:
        card = FancyBboxPatch((cx, 0.95), cw, 6.35, boxstyle='round,pad=0.10,rounding_size=0.15',
                              facecolor='white', edgecolor=col, lw=1.8)
        ax.add_patch(card)
        hdr = FancyBboxPatch((cx, 6.72), cw, 0.58, boxstyle='round,pad=0.05,rounding_size=0.12',
                             facecolor=col, edgecolor='none')
        ax.add_patch(hdr)
        ax.text(cx + cw / 2, 7.01, title, ha='center', va='center', fontsize=11.2, fontweight='bold', color='white')

    # Card 1 Content
    ax.text(2.12, 6.22, 'Total N = 145,667 ICU Adults\n(LOS ≥ 24 h, Non-ESRD)', ha='center', va='center',
            fontsize=11.0, fontweight='bold', color='#1B4F72')
    c1_items = [
        '• MIMIC-IV 3.1: 50,255 (Derivation)',
        '• eICU-CRD 2.0: 95,412 (206 Hospitals)',
        '• 10 Harmonized Volume Indicators:',
        '   CVP, NT-proBNP/BNP, MAP, Lactate,',
        '   Creatinine, BUN/Cr, Hct, Albumin,',
        '   Urine Output, 24-h Net Balance',
        '• Exact Marginalized EM-GMM:',
        '   Zero imputation & zero complete-case',
        '   deletion; MNAR shift < 1.6%',
        '• Optimal K = 4 (Boot ARI = 0.732)',
        '• Zero-Refit eICU Cosine r = 0.93–0.99',
    ]
    ax.text(0.55, 5.65, '\n'.join(c1_items), ha='left', va='top', fontsize=9.8, color='#222222', linespacing=1.48)

    # Card 2 Content: 4 Subtype Mini-Boxes
    s_boxes = [
        ('S0: Normovolemic', '31% / 34%', 'MIMIC 28-d: 7.4%  |  eICU: 4.2%', 'CXR Edema 23.5% • AKI 21.1%', '#1B4F72'),
        ('S1: High-Output', '13% / 11%', 'MIMIC 28-d: 8.0%  |  eICU: 5.9%', 'Net Bal −26 to −49 mL/kg', '#2E86AB'),
        ('S2: Vasodilated', '33% / 33%', 'MIMIC 28-d: 11.1%  |  eICU: 9.3%', 'Low MAP 72–73 • Low Hct/Alb', '#E67E22'),
        ('S3: Congested-Cardiorenal', '23% / 23%', 'MIMIC 28-d: 27.5% | eICU: 17.9%', 'CVP 12 • Edema 41% • AKI 59%', '#C0392B'),
    ]
    for idx_b, (stitle, spct, smort, sfeat, scol) in enumerate(s_boxes):
        by = 5.42 - idx_b * 1.38
        bx = FancyBboxPatch((4.45, by), 3.15, 1.16, boxstyle='round,pad=0.06,rounding_size=0.10',
                            facecolor='#FDFEFE' if idx_b < 3 else '#FDEDEC', edgecolor=scol, lw=1.4)
        ax.add_patch(bx)
        ax.text(4.58, by + 0.90, f"{stitle} ({spct})", ha='left', va='center', fontsize=9.8, fontweight='bold', color=scol)
        ax.text(4.58, by + 0.55, smort, ha='left', va='center', fontsize=9.2, fontweight='bold', color='#111111')
        ax.text(4.58, by + 0.22, sfeat, ha='left', va='center', fontsize=8.8, color='#444444')

    # Card 3 Content: Dynamic Trajectories
    ax.text(9.92, 6.20, 'Landmark-24h Cohorts\nMIMIC: 29,956  |  eICU: 53,874', ha='center', va='center',
            fontsize=10.5, fontweight='bold', color='#B9770E')
    t_boxes = [
        ('Early-Resolved S3 (S3 → non-S3)', 'eICU OR 1.04 (P = 0.42) — Returns to Baseline!\nMIMIC OR 1.19 (1.07–1.32)', '#2E86AB'),
        ('New-Onset S3 (non-S3 → S3)', 'MIMIC OR 2.55 (2.24–2.92) | 25.8%\neICU OR 1.65 (1.45–1.89) | 17.4%', '#E67E22'),
        ('Persistent S3 (S3 → S3)', 'MIMIC OR 2.63 (2.39–2.90) | 34.5%\neICU OR 1.64 (1.50–1.79) | 21.6%', '#C0392B'),
    ]
    for idx_t, (ttitle, tdesc, tcol) in enumerate(t_boxes):
        by = 4.55 - idx_t * 1.48
        bx = FancyBboxPatch((8.35, by), 3.15, 1.24, boxstyle='round,pad=0.06,rounding_size=0.10',
                            facecolor='#FDFEFE', edgecolor=tcol, lw=1.4)
        ax.add_patch(bx)
        ax.text(8.48, by + 0.95, ttitle, ha='left', va='center', fontsize=9.4, fontweight='bold', color=tcol)
        ax.text(8.48, by + 0.42, tdesc, ha='left', va='center', fontsize=8.9, color='#222222', linespacing=1.35)
    ax.text(9.92, 1.24, 'Day 2 Reassessment NRI: +0.32 (MIMIC) / +0.24 (eICU)', ha='center', va='center',
            fontsize=9.2, fontweight='bold', color='#1B4F72')

    # Card 4 Content: Fluid HTE & Bolus Response
    h_boxes = [
        ('Blunted Bolus Response (N = 11,570)', 'Pre-bolus-MAP-adjusted ΔMAP ≥ 10%:\n• S2 Vasodilated: OR 0.63 (P < 0.0001)\n• S3 Congested: OR 0.72 (P < 0.0001)', '#E67E22'),
        ('Active Decongestion (< −0.5 L/day)', '2.1×–2.2× Larger Absolute Benefit in S3:\n• MIMIC ARD: −12.9% (S3) vs −6.3% (S0)\n   Implied NNT ≈ 8 vs 16\n• eICU ARD: −4.1% (S3) vs −1.8% (S0)', '#1B4F72'),
        ('Achieved Balance vs Diuretic Rx', 'Unconditioned furosemide (24–48 h):\nNeutral (OR 1.00 MIMIC; 0.93 eICU)\n→ Physiological negative balance matters!', '#C0392B'),
    ]
    for idx_h, (htitle, hdesc, hcol) in enumerate(h_boxes):
        by = 4.82 - idx_h * 1.78
        bx = FancyBboxPatch((12.25, by), 3.20, 1.56, boxstyle='round,pad=0.06,rounding_size=0.10',
                            facecolor='#FDFEFE' if idx_h != 1 else '#EBF5FB', edgecolor=hcol, lw=1.5)
        ax.add_patch(bx)
        ax.text(12.38, by + 1.28, htitle, ha='left', va='center', fontsize=9.5, fontweight='bold', color=hcol)
        ax.text(12.38, by + 0.60, hdesc, ha='left', va='center', fontsize=8.8, color='#222222', linespacing=1.32)

    # Bottom Takeaway Bar
    footer = FancyBboxPatch((0.3, 0.22), 15.4, 0.52, boxstyle='round,pad=0.06,rounding_size=0.10',
                            facecolor='#EAEDED', edgecolor='#ABB2B9', lw=1.0)
    ax.add_patch(footer)
    ax.text(8.0, 0.48, 'Clinical Implication: Routine EHR-based missing-tolerant dynamic subtyping identifies S3 congestion at 24 h and targets Day-2 active decongestion where absolute survival gain is >2-fold larger.',
            ha='center', va='center', fontsize=10.3, fontweight='bold', color='#1B4F72')

    save_fig(fig, 'Graphical_Abstract_CriticalCare')


if __name__ == '__main__':
    main()
