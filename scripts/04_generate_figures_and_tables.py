import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

OUT_DIR = Path('/Volumes/万剑华硬盘/液体管理/output/Dynamic_Volume_Subtypes_CC_v1')
FIG_DIR = OUT_DIR / 'figures'
TAB_DIR = OUT_DIR / 'tables'
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Critical Care Publication Typography & Palette
plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['Times New Roman', 'DejaVu Serif', 'Times'],
    'font.size': 11,
    'axes.titlesize': 13,
    'axes.titleweight': 'bold',
    'axes.labelsize': 12,
    'axes.labelweight': 'bold',
    'xtick.labelsize': 10.5,
    'ytick.labelsize': 10.5,
    'legend.fontsize': 10,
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

    # ---------------- FIGURE 1: Physiological Fingerprint & External Validation ----------------
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 6.2), gridspec_kw={'width_ratios': [1.45, 1.0]})
    ax = axes[0]
    feats = ['CVP', 'Natriuretic_Peptide', 'MAP', 'Lactate', 'Creatinine', 'BUN_Cr_Ratio', 'Hematocrit', 'Albumin', 'Urine_Output', 'Net_Fluid_Balance']
    f_disp = ['CVP', 'NT-proBNP\n/ BNP', 'MAP', 'Lactate', 'Creatinine', 'BUN/Cr', 'Hematocrit', 'Albumin', 'Urine\nOutput', '24-h Net\nBalance']
    x = np.arange(len(feats))
    mimic_z = m['external_validation_agreement']['mimic_centroids_z']
    eicu_z = m['external_validation_agreement']['eicu_proj_centroids_z']
    cos = m['external_validation_agreement']['centroid_cosine_sim_s0_s3']

    ax.axhline(0, color='#888888', lw=1.0, ls=':')
    for k in range(4):
        ym = [mimic_z[f'S{k}'][f] for f in feats]
        ye = [eicu_z[f'S{k}'][f] for f in feats]
        ax.plot(x, ym, color=PAL[k], lw=2.5, marker='o', ms=6.5, label=f"{SLABELS[k]} (r={cos[k]:.3f})")
        ax.plot(x, ye, color=PAL[k], lw=1.8, ls='--', marker='s', ms=5.0, alpha=0.75)

    ax.set_xticks(x)
    ax.set_xticklabels(f_disp, rotation=22, ha='right')
    ax.set_ylabel('Standardized Centroid Value (Z-score)')
    ax.set_title('A. Harmonized Physiological Profiles (Solid: MIMIC-IV; Dashed: eICU-CRD)')
    ax.set_ylim(-1.25, 1.65)
    ax.grid(axis='y', alpha=0.25)
    ax.legend(loc='upper left', frameon=True, framealpha=0.92, ncol=1, fontsize=9.5)

    # Panel B: Outcomes & External Validators across S0-S3
    ax2 = axes[1]
    idx = np.arange(4)
    w = 0.26
    b1 = ax2.bar(idx - w, t1['Death_28d_pct'], width=w, color='#1B4F72', label='MIMIC-IV 28-d Mortality (%)')
    b2 = ax2.bar(idx, t2['Hosp_Death_pct'], width=w, color='#2E86AB', label='eICU-CRD Hosp. Mortality (%)')
    b3 = ax2.bar(idx + w, t1['CXR_Edema_pct'], width=w, color='#E67E22', alpha=0.88, label='MIMIC-IV CXR Pulm. Edema (%)')
    for bars in [b1, b2, b3]:
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2, h + 0.8, f'{h:.1f}', ha='center', va='bottom', fontsize=8.5, fontweight='bold')
    ax2.set_xticks(idx)
    ax2.set_xticklabels(SHORT_LABELS)
    ax2.set_ylabel('Prevalence / Event Rate (%)')
    ax2.set_ylim(0, 50)
    ax2.set_title('B. Mortality & External Radiographic Congestion')
    ax2.grid(axis='y', alpha=0.25)
    ax2.legend(loc='upper left', frameon=True, framealpha=0.92, fontsize=9.5)
    fig.tight_layout(w_pad=2.5)
    save_fig(fig, 'Fig1_Subtype_Profiles_DualDB')

    # ---------------- FIGURE 2: Dynamic Day 1 -> Day 2 Trajectories & Transition Heatmaps ----------------
    fig, axes = plt.subplots(2, 2, figsize=(15.0, 10.5))
    # Top row: 4x4 Transition Mortality Heatmaps (MIMIC vs eICU)
    for col_i, (df4, title_str, cmap_vmax) in enumerate([
        (m4x4, 'A. MIMIC-IV Day 1 → Day 2 Transition 28-d Mortality (%)', 46),
        (e4x4, 'B. eICU-CRD Day 1 → Day 2 Transition Hosp. Mortality (%)', 30),
    ]):
        ax = axes[0, col_i]
        mat = df4.pivot(index='subtype_d1', columns='subtype_d2', values='Rate_pct').to_numpy()
        nmat = df4.pivot(index='subtype_d1', columns='subtype_d2', values='N').to_numpy()
        im = ax.imshow(mat, cmap='YlOrRd', vmin=0, vmax=cmap_vmax, aspect='auto')
        for r in range(4):
            for c in range(4):
                val = mat[r, c]; cnt = int(nmat[r, c])
                txt_col = 'white' if val > 0.58 * cmap_vmax else '#111111'
                ax.text(c, r, f'{val:.1f}%\n(n={cnt:,})', ha='center', va='center', color=txt_col, fontsize=9.5, fontweight='bold')
        ax.set_xticks(range(4)); ax.set_xticklabels(['Day 2: S0', 'Day 2: S1', 'Day 2: S2', 'Day 2: S3'])
        ax.set_yticks(range(4)); ax.set_yticklabels(['Day 1: S0', 'Day 1: S1', 'Day 1: S2', 'Day 1: S3'])
        ax.set_title(title_str)
        cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        cbar.set_label('Mortality (%)', fontsize=10)

    # Bottom row: Adjusted OR Forest Plots for 4 Dynamic Trajectory Phenotypes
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
            ax.text(hi + 0.08, y_pos[i], lbl_txt, va='center', ha='left', fontsize=10, fontweight='bold', color='#111111')
        ax.set_yticks(y_pos)
        ax.set_yticklabels(traj_names_clean)
        ax.invert_yaxis()
        ax.set_xlabel('Adjusted Odds Ratio (95% CI)')
        ax.set_xlim(0.75, 4.55 if col_i == 0 else 3.30)
        ax.set_title(title_str)
        ax.grid(axis='x', alpha=0.25)
        ax.text(0.98, 0.94, f"Persistent vs Early-Resolved S3:\nOR = {pvr['or']:.2f} ({pvr['ci_lo']:.2f}–{pvr['ci_hi']:.2f}), P < 0.0001",
                transform=ax.transAxes, ha='right', va='top', fontsize=9.5,
                bbox=dict(boxstyle='round,pad=0.4', facecolor='#FDF2E9', edgecolor='#C0392B', lw=1.0))

    fig.tight_layout(h_pad=2.8, w_pad=2.5)
    save_fig(fig, 'Fig2_Dynamic_Transitions_DualDB')

    # ---------------- FIGURE 3: Dual-Scale Fluid HTE (Positive Balance & Negative Balance ARD) ----------------
    fig, axes = plt.subplots(1, 2, figsize=(15.0, 5.8))
    # Panel A: Positive Net Balance (+1 L/day) Marginal ARD (%) across S0-S3
    ax = axes[0]
    m_pos = t4[(t4['Database'] == 'MIMIC-IV') & (t4['Exposure'] == 'Net_Balance_+1L_day')].reset_index(drop=True)
    e_pos = t4[(t4['Database'] == 'eICU-CRD') & (t4['Exposure'] == 'Net_Balance_+1L_24_48h')].reset_index(drop=True)
    x = np.arange(4); w = 0.34
    ax.axhline(0, color='#444444', lw=1.0)
    b1 = ax.bar(x - w/2, m_pos['ARD_pct'], width=w, color='#C0392B', alpha=0.88,
                yerr=[m_pos['ARD_pct'] - m_pos['ARD_CI_lo'], m_pos['ARD_CI_hi'] - m_pos['ARD_pct']], capsize=4, label='MIMIC-IV (+1 L/day, 24–72 h → 28-d Death)')
    b2 = ax.bar(x + w/2, e_pos['ARD_pct'], width=w, color='#E67E22', alpha=0.88,
                yerr=[e_pos['ARD_pct'] - e_pos['ARD_CI_lo'], e_pos['ARD_CI_hi'] - e_pos['ARD_pct']], capsize=4, label='eICU-CRD (+1 L, 24–48 h → Hosp. Death)')
    for i in range(4):
        ax.text(x[i] - w/2, m_pos.loc[i, 'ARD_CI_hi'] + 0.25, f"+{m_pos.loc[i, 'ARD_pct']:.2f}%", ha='center', va='bottom', fontsize=9, fontweight='bold', color='#922B21')
        ax.text(x[i] + w/2, e_pos.loc[i, 'ARD_CI_hi'] + 0.25, f"+{e_pos.loc[i, 'ARD_pct']:.2f}%", ha='center', va='bottom', fontsize=9, fontweight='bold', color='#B9770E')
    ax.set_xticks(x); ax.set_xticklabels(SHORT_LABELS)
    ax.set_ylabel('Marginal Absolute Risk Difference (%)')
    ax.set_ylim(-0.5, 8.2)
    ax.set_title('A. Positive Fluid Balance (+1 L): Absolute Mortality Increase')
    ax.grid(axis='y', alpha=0.25)
    ax.legend(loc='upper right', frameon=True, fontsize=9.2)

    # Panel B: Active Decongestion / Negative Balance (< -0.5 L/day) Marginal ARD (%) across S0-S3
    ax2 = axes[1]
    m_neg = t4[(t4['Database'] == 'MIMIC-IV') & (t4['Exposure'] == 'Negative_Balance_lt_neg0.5L')].reset_index(drop=True)
    e_neg = t4[(t4['Database'] == 'eICU-CRD') & (t4['Exposure'] == 'Negative_Balance_lt_neg0.5L')].reset_index(drop=True)
    ax2.axhline(0, color='#444444', lw=1.0)
    ax2.bar(x - w/2, m_neg['ARD_pct'], width=w, color='#1B4F72', alpha=0.90,
            yerr=[m_neg['ARD_pct'] - m_neg['ARD_CI_lo'], m_neg['ARD_CI_hi'] - m_neg['ARD_pct']], capsize=4, label='MIMIC-IV (< −0.5 L/day, 24–72 h → 28-d Death)')
    ax2.bar(x + w/2, e_neg['ARD_pct'], width=w, color='#2E86AB', alpha=0.90,
            yerr=[e_neg['ARD_pct'] - e_neg['ARD_CI_lo'], e_neg['ARD_CI_hi'] - e_neg['ARD_pct']], capsize=4, label='eICU-CRD (< −0.5 L, 24–48 h → Hosp. Death)')
    for i in range(4):
        ax2.text(x[i] - w/2, m_neg.loc[i, 'ARD_CI_lo'] - 0.35, f"{m_neg.loc[i, 'ARD_pct']:.2f}%", ha='center', va='top', fontsize=9, fontweight='bold', color='#1B4F72')
        ax2.text(x[i] + w/2, e_neg.loc[i, 'ARD_CI_lo'] - 0.35, f"{e_neg.loc[i, 'ARD_pct']:.2f}%", ha='center', va='top', fontsize=9, fontweight='bold', color='#1F618D')
    ax2.set_xticks(x); ax2.set_xticklabels(SHORT_LABELS)
    ax2.set_ylabel('Marginal Absolute Risk Difference (%)')
    ax2.set_ylim(-16.8, 1.5)
    ax2.set_title('B. Active Decongestion (< −0.5 L/day): 2.1×–2.2× Larger Benefit in S3')
    ax2.grid(axis='y', alpha=0.25)
    ax2.legend(loc='lower left', frameon=True, fontsize=9.2)
    fig.tight_layout(w_pad=2.5)
    save_fig(fig, 'Fig3_Fluid_HTE_OR_and_ARD_DualDB')

    # ---------------- FIGURE 4: Clean Bolus Responsiveness & Dual-DB Clinical Subgroups ----------------
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 6.8), gridspec_kw={'width_ratios': [1.0, 1.35]})
    ax = axes[0]
    y_b = np.arange(4)
    ax.axvline(1.0, color='#666666', ls='--', lw=1.2)
    for i in range(4):
        r = s6.iloc[i]
        ax.errorbar(r['Adj_OR_resp10'], y_b[i], xerr=[[r['Adj_OR_resp10'] - r['CI_lo']], [r['CI_hi'] - r['Adj_OR_resp10']]],
                    fmt='o', color=PAL[i], ms=9, lw=2.4, capsize=5)
        txt = f"Ref (Crude {r['Resp_dMAP_ge10pct']:.1f}%, MAP {r['Pre_MAP_med']:.0f})" if i == 0 else f"OR {r['Adj_OR_resp10']:.2f} ({r['CI_lo']:.2f}–{r['CI_hi']:.2f})"
        ax.text(r['CI_hi'] + 0.03, y_b[i], txt, va='center', ha='left', fontsize=9.5, fontweight='bold')
    ax.set_yticks(y_b); ax.set_yticklabels(SHORT_LABELS)
    ax.invert_yaxis()
    ax.set_xlim(0.45, 1.62)
    ax.set_xlabel('Pre-Bolus-MAP-Adjusted OR for ΔMAP ≥ 10%')
    ax.set_title('A. Clean Crystalloid Bolus Response (MIMIC-IV, N = 11,570)')
    ax.grid(axis='x', alpha=0.25)

    # Panel B: Dual-DB Subgroup Forest Plot (S3 vs S0 Mortality OR)
    ax2 = axes[1]
    sub_pairs = ['Sepsis', 'Non-Sepsis', 'Non-Cardiac ICU', 'Vasopressor', 'No Vasopressor', 'Invasive MV', 'Non-IMV', 'Age >= 65', 'Age < 65']
    y_s = np.arange(len(sub_pairs))
    ax2.axvline(1.0, color='#666666', ls='--', lw=1.2)
    for i, sp in enumerate(sub_pairs):
        rm = s7[(s7['Database'] == 'MIMIC-IV') & (s7['Subgroup'] == sp)]
        re_ = s7[(s7['Database'] == 'eICU-CRD') & (s7['Subgroup'] == sp)]
        if not rm.empty:
            r = rm.iloc[0]
            ax2.errorbar(r['S3_vs_S0_OR'], y_s[i] - 0.14, xerr=[[r['S3_vs_S0_OR'] - r['CI_lo']], [r['CI_hi'] - r['S3_vs_S0_OR']]],
                         fmt='o', color='#C0392B', ms=7, lw=2.0, capsize=3.5, label='MIMIC-IV (28-d Death)' if i == 0 else None)
        if not re_.empty:
            r = re_.iloc[0]
            ax2.errorbar(r['S3_vs_S0_OR'], y_s[i] + 0.14, xerr=[[r['S3_vs_S0_OR'] - r['CI_lo']], [r['CI_hi'] - r['S3_vs_S0_OR']]],
                         fmt='s', color='#1B4F72', ms=6.5, lw=2.0, capsize=3.5, label='eICU-CRD (Hosp. Death)' if i == 0 else None)
    ax2.set_yticks(y_s); ax2.set_yticklabels(sub_pairs)
    ax2.invert_yaxis()
    ax2.set_xlabel('Adjusted Odds Ratio for S3 vs S0 (95% CI)')
    ax2.set_xlim(0.85, 3.80)
    ax2.set_title('B. Subgroup Consistency of S3 vs S0 Mortality Risk (Dual-DB)')
    ax2.grid(axis='x', alpha=0.25)
    ax2.legend(loc='upper right', frameon=True, framealpha=0.95, fontsize=9.5)
    fig.tight_layout(w_pad=2.5)
    save_fig(fig, 'Fig4_Bolus_Response_and_Subgroups')

    # ---------------- FIGURE 5: Model Selection & Missingness Robustness ----------------
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.5))
    ax = axes[0]
    ax.plot(s1['K'], s1['BIC'] / 1000.0, color='#1B4F72', lw=2.5, marker='o', ms=8, label='BIC (×10³)')
    ax.set_xlabel('Number of Subtypes (K)')
    ax.set_ylabel('BIC (×10³)', color='#1B4F72')
    ax.set_xticks(s1['K'])
    ax.grid(alpha=0.25)
    ax_r = ax.twinx()
    s1_b = s1.dropna(subset=['bootstrap_ari_5x80pct'])
    ax_r.plot(s1_b['K'], s1_b['bootstrap_ari_5x80pct'], color='#C0392B', lw=2.5, ls='--', marker='s', ms=8, label='5×80% Bootstrap ARI')
    ax_r.set_ylabel('Bootstrap Stability (ARI)', color='#C0392B')
    ax_r.set_ylim(0.50, 0.85)
    ax_r.spines['top'].set_visible(False)
    ax.set_title('A. EM-GMM Model Selection & Bootstrap Stability')
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax_r.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc='upper right', frameon=True, fontsize=9.5)

    ax2 = axes[1]
    x = np.arange(4); w = 0.20
    lbls_s2 = ['MIMIC: CVP Obs', 'MIMIC: No CVP', 'eICU: CVP Obs', 'eICU: No CVP']
    cols_s2 = ['#1B4F72', '#5DADE2', '#C0392B', '#F1948A']
    for i in range(4):
        row = s2.iloc[i]
        vals = [row['S0_mort_pct'], row['S1_mort_pct'], row['S2_mort_pct'], row['S3_mort_pct']]
        ax2.bar(x + (i - 1.5)*w, vals, width=w, color=cols_s2[i], label=f"{lbls_s2[i]} (n={int(row['N']):,})")
    ax2.set_xticks(x); ax2.set_xticklabels(SHORT_LABELS)
    ax2.set_ylabel('Mortality Rate (%)')
    ax2.set_ylim(0, 34)
    ax2.set_title('B. Missingness Audit: Mortality Gradient With vs Without CVP')
    ax2.grid(axis='y', alpha=0.25)
    ax2.legend(loc='upper left', frameon=True, fontsize=9.0)
    fig.tight_layout(w_pad=2.8)
    save_fig(fig, 'Fig5_ModelSelection_and_Missingness_Audit')

    # ---------------- Build Formatted Excel Workbook with ALL 10 Tables ----------------
    xlsx_path = OUT_DIR / 'Complete_Audit_Tables_DualDB.xlsx'
    with pd.ExcelWriter(xlsx_path, engine='openpyxl') as writer:
        t1.to_excel(writer, sheet_name='Table1_MIMIC_Subtypes', index=False)
        t2.to_excel(writer, sheet_name='Table2_eICU_Projected', index=False)
        t3a.to_excel(writer, sheet_name='Table3a_MIMIC_Traj', index=False)
        t3b.to_excel(writer, sheet_name='Table3b_eICU_Traj', index=False)
        t4.to_excel(writer, sheet_name='Table4_Fluid_HTE', index=False)
        s1.to_excel(writer, sheet_name='TableS1_ModelSelect', index=False)
        s2.to_excel(writer, sheet_name='TableS2_Missingness', index=False)
        m4x4.to_excel(writer, sheet_name='TableS3a_MIMIC_4x4', index=False)
        e4x4.to_excel(writer, sheet_name='TableS3b_eICU_4x4', index=False)
        pd.read_csv(TAB_DIR / 'TableS4_incremental_discrimination.csv').to_excel(writer, sheet_name='TableS4_Incr_AUROC', index=False)
        s6.to_excel(writer, sheet_name='TableS6_Bolus_Resp', index=False)
        s7.to_excel(writer, sheet_name='TableS7_Subgroups', index=False)
    print(f"Saved formatted Excel workbook: {xlsx_path}")


if __name__ == '__main__':
    main()
