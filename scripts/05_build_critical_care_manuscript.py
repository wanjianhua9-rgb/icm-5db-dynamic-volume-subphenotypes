import json
from pathlib import Path
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from _paths import FIGURE_DIR, MANUSCRIPT_DIR, RESULTS_DIR, TABLE_DIR

OUT_DIR = RESULTS_DIR
TAB_DIR = TABLE_DIR
FIG_DIR = FIGURE_DIR


def set_cell_shading(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)


def add_styled_table(doc, df, caption=None):
    if caption:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(caption)
        r.bold = True
        r.font.name = 'Times New Roman'
        r.font.size = Pt(10.5)
    table = doc.add_table(rows=len(df) + 1, cols=len(df.columns))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, col in enumerate(df.columns):
        cell = table.cell(0, j)
        set_cell_shading(cell, '1B4F72')
        p = cell.paragraphs[0]
        r = p.add_run(str(col))
        r.bold = True
        r.font.name = 'Times New Roman'
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(255, 255, 255)
    for i in range(len(df)):
        fill = 'F4F6F7' if i % 2 == 1 else 'FFFFFF'
        for j, col in enumerate(df.columns):
            cell = table.cell(i + 1, j)
            set_cell_shading(cell, fill)
            p = cell.paragraphs[0]
            r = p.add_run(str(df.iloc[i, j]))
            r.font.name = 'Times New Roman'
            r.font.size = Pt(9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def add_heading_tnr(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.name = 'Times New Roman'
        r.font.color.rgb = RGBColor(27, 79, 114) if level == 1 else RGBColor(44, 62, 80)
    return h


def add_body(doc, text, bold_prefix=None):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(5)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = 'Times New Roman'
        rb.font.size = Pt(11)
    r = p.add_run(text)
    r.font.name = 'Times New Roman'
    r.font.size = Pt(11)
    return p


def main():
    m = json.loads((OUT_DIR / 'master_results.json').read_text())
    t1 = pd.read_csv(TAB_DIR / 'Table1_MIMIC_subtypes.csv')
    t2 = pd.read_csv(TAB_DIR / 'Table2_eICU_projected_subtypes.csv')
    t3a = pd.read_csv(TAB_DIR / 'Table3a_MIMIC_dynamic_trajectories_death28d.csv')
    t3b = pd.read_csv(TAB_DIR / 'Table3b_eICU_dynamic_trajectories_hospdeath.csv')
    t4 = pd.read_csv(TAB_DIR / 'Table4_fluid_HTE_dualDB.csv')
    s1 = pd.read_csv(TAB_DIR / 'TableS1_model_selection.csv')
    s6 = pd.read_csv(TAB_DIR / 'TableS6_bolus_responsiveness.csv')

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)

    # Title
    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    tr = tp.add_run(
        "Missing-Tolerant Dynamic Volume Subtyping Across 145,667 Critically Ill Adults: "
        "Derivation, Multicenter External Validation, Day-2 Phenotypic Transitions, and Fluid Treatment Heterogeneity"
    )
    tr.bold = True
    tr.font.name = 'Times New Roman'
    tr.font.size = Pt(15)
    tr.font.color.rgb = RGBColor(27, 79, 114)

    add_body(doc, "Target Journal: Critical Care (BMC / Springer Nature) | Article Type: Research")

    # Structured Abstract
    add_heading_tnr(doc, "Abstract", level=1)
    add_body(
        doc,
        "Bedside volume and congestion assessment in the intensive care unit (ICU) is fragmented by severe, non-random missingness of invasive and cardiac biomarkers (such as central venous pressure [CVP] and natriuretic peptides). Whether missing-tolerant probabilistic clustering can identify reproducible, dynamic volume phenotypes across heterogeneous ICUs and clarify heterogeneity of fluid treatment effects remains unknown.",
        bold_prefix="Background: "
    )
    add_body(
        doc,
        "We derived dynamic volume phenotypes in 50,255 adult first ICU stays (length of stay >=24 h, excluding end-stage renal disease) from MIMIC-IV v3.1 using an exact marginalized diagonal Gaussian mixture model (EM-GMM) across 10 routinely available volume-assessment indicators (CVP, NT-proBNP/BNP, mean arterial pressure [MAP], lactate, creatinine, BUN/creatinine ratio, hematocrit, albumin, 24-h urine/total output, and 24-h net fluid balance) without complete-case deletion or imputation distortion. Frozen MIMIC-IV parameters were directly projected onto 95,412 adult ICU stays across 206 US hospitals in eICU-CRD v2.0. Day-2 (24–48 h) physiology was projected onto the same model to quantify dynamic transitions (MIMIC-IV N=29,956; eICU-CRD N=53,874). We evaluated clean crystalloid bolus hemodynamic responsiveness (delta-MAP >=10% without vasopressor escalation, N=11,570) and post-24 h fluid balance and decongestion heterogeneity on both multiplicative odds ratio (OR) and marginal absolute risk difference (ARD) scales.",
        bold_prefix="Methods: "
    )
    add_body(
        doc,
        "A four-subtype solution achieved optimal bootstrap stability (5x80% ARI=0.732, entropy=0.638) and projected onto eICU-CRD with near-identical centroids (cosine similarity 0.934–0.988) and prevalence: S0 Normovolemic (31.0% vs 33.7%), S1 High-Output/Decongesting (13.3% vs 10.6%), S2 Vasodilated/Hemodiluted (33.2% vs 32.6%), and S3 Congested-Cardiorenal (22.6% vs 23.0%). Mortality rose monotonically from S0 to S3 in MIMIC-IV (28-day: 7.4% to 27.5%; 7-day AKI: 21.1% to 59.1%; CXR pulmonary edema: 23.5% to 41.2%) and eICU-CRD (hospital: 4.2% to 17.9%; APACHE IV: 43 to 69), persisting identically in patients with and without CVP measurement and after missingness adjustment (S3 vs S0 OR 2.27 [2.09–2.48] in MIMIC-IV; 1.84 [1.65–2.05] in eICU-CRD). Dynamically, persistent S3 on Day 2 carried the highest mortality (34.5% MIMIC-IV; 21.6% eICU-CRD), whereas early resolution from S3 to non-S3 markedly lowered risk (18.8% and 13.8%; persistent vs early-resolved adjusted OR 2.21 [1.97–2.49] and 1.57 [1.43–1.73], both P<0.0001), improving discrimination and reclassification (category-free NRI +0.356 and +0.257). After adjusting for pre-bolus MAP, S2 (OR 0.63 [0.56–0.71]) and S3 (OR 0.72 [0.63–0.83]) exhibited significantly blunted bolus responsiveness. Positive post-24 h fluid balance increased mortality across all subtypes without qualitative OR interaction, whereas active decongestion (net balance <-0.5 L/day) yielded more than double the absolute mortality reduction in S3 compared with S0 (MIMIC-IV ARD -12.94% vs -6.28%; eICU-CRD -4.06% vs -1.84%).",
        bold_prefix="Results: "
    )
    add_body(
        doc,
        "Missing-tolerant probabilistic clustering identifies four highly reproducible, clinically actionable ICU volume phenotypes across 145,667 patients. Dynamic Day-2 persistence or emergence of the Congested-Cardiorenal phenotype strongly predicts mortality, and achieving net negative fluid balance confers more than twofold greater absolute survival benefit in congested patients despite blunted bolus responsiveness.",
        bold_prefix="Conclusions: "
    )

    # Methods
    add_heading_tnr(doc, "Methods", level=1)
    add_body(
        doc,
        "We conducted a retrospective dual-database derivation and multicenter external validation study adhering to STROBE and RECORD guidelines. The derivation cohort comprised adult (>=18 years) first ICU admissions lasting >=24 h in MIMIC-IV v3.1 (Beth Israel Deaconess Medical Center, 2008–2022), excluding chronic end-stage renal disease (N=50,255). The external validation cohort comprised adult first ICU admissions lasting >=24 h across 206 US hospitals in eICU-CRD v2.0 (2014–2015) with >=3 observed volume-assessment indicators (N=95,412; 145,667 total stays). All dynamic transition and post-24 h fluid therapy analyses were strictly landmarked at 24 h among patients alive and remaining in the ICU >=48 h (MIMIC-IV N=29,956; eICU-CRD N=53,874) to eliminate immortal time bias."
    )
    add_body(
        doc,
        "Ten harmonized physiological indicators spanning preload/congestion (CVP, natriuretic peptide [NT-proBNP in MIMIC-IV; BNP in eICU-CRD]), perfusion (MAP [combining invasive and noninvasive measurements], lactate), renal/intravascular volume status (creatinine, BUN/creatinine ratio, hematocrit, albumin), and dynamic fluid handling (24-h urine/total output in mL/kg/h and 24-h net fluid balance in mL/kg) were winsorized (1st–99th percentiles), log1p-transformed where right-skewed, and standardized. To handle realistic ICU missingness (CVP observed in 25.6% [MIMIC-IV] and 16.9% [eICU-CRD]; natriuretic peptides in 5.4% and 14.2%) without complete-case deletion or single-imputation distortion, we implemented an exact marginalized diagonal Gaussian mixture model (EM-GMM) where each patient's E-step log-likelihood is evaluated strictly over their observed feature subset O_i. Model selection across K=2 to 6 balanced BIC, normalized entropy, average posterior assignment probability, minimum cluster share, and 5x80% subsample bootstrap Adjusted Rand Index (ARI)."
    )
    add_body(
        doc,
        "Frozen MIMIC-IV EM-GMM parameters were directly projected onto eICU-CRD without refitting and validated against external indicators omitted from clustering (radiographic pulmonary edema from MIMIC-IV-Note [N=36,133], pulmonary artery diastolic pressure [PADP], PaO2/FiO2 ratio, and APACHE IV score in eICU-CRD). Day-2 (24–48 h) observed labs, vitals, and fluid balance were projected onto the identical model to classify four dynamic trajectories: Persistently Non-Congested (non-S3 to non-S3), Early-Resolved S3 (S3 to non-S3), New-Onset S3 (non-S3 to S3), and Persistent S3 (S3 to S3). Multivariable logistic regressions used Huber-White robust standard errors in MIMIC-IV and hospital-clustered Liang-Zeger standard errors across 206 hospitals in eICU-CRD. Fluid treatment heterogeneity was quantified on both multiplicative OR (ratio of ORs [ROR]) and marginal standardization (G-computation) absolute risk difference (ARD) scales."
    )

    # Results
    add_heading_tnr(doc, "Results", level=1)
    add_heading_tnr(doc, "1. Model Selection, Four Reproducible Subtypes, and External Validation", level=2)
    add_body(
        doc,
        "Across K=2 to 6 in MIMIC-IV, K=4 maximized 5x80% bootstrap stability (ARI=0.732 vs 0.686 for K=3 and 0.610 for K=5) with strong classification certainty (entropy=0.638, average maximum posterior probability=0.800) and balanced cluster shares (13.3%–33.2%). Direct projection of frozen MIMIC-IV centroids onto 95,412 eICU-CRD patients reproduced all four physiological profiles with centroid cosine similarities of 0.982 (S0), 0.988 (S1), 0.974 (S2), and 0.934 (S3), and identical posterior certainty (0.798). External variables excluded from clustering confirmed the congestion gradient: radiographic pulmonary edema rose from 23.5% (S0) to 41.2% (S3) in MIMIC-IV, while median PaO2/FiO2 fell from 187.5 to 150.0 and APACHE IV rose from 43 to 69 in eICU-CRD (Tables 1–2, Figure 1)."
    )
    add_styled_table(doc, t1[['Subtype', 'N', 'Pct', 'CVP_med_IQR', 'NTproBNP_med_IQR', 'MAP_med_IQR', 'Lactate_med_IQR', 'Creat_med_IQR', 'FB_mlkg_med_IQR', 'CXR_Edema_pct', 'AKI_7d_pct', 'Death_28d_pct']],
                     caption="Table 1. Derivation Cohort (MIMIC-IV v3.1, N = 50,255): Baseline Physiological Profiles and Outcomes Across Missing-Tolerant Volume Subtypes.")
    add_styled_table(doc, t2[['Subtype', 'N', 'Pct', 'CVP_med_IQR', 'PADP_med_IQR', 'BNP_med_IQR', 'MAP_med_IQR', 'Creat_med_IQR', 'PF_ratio_med_IQR', 'APACHE_IV_med_IQR', 'Hosp_Death_pct']],
                     caption="Table 2. External Validation Cohort (eICU-CRD v2.0, N = 95,412 across 206 Hospitals): Direct Projection of Frozen MIMIC-IV Subtypes.")

    add_heading_tnr(doc, "2. Missingness Robustness and Clinical Subgroups", level=2)
    add_body(
        doc,
        "The monotonic mortality gradient from S0 to S3 persisted identically in patients with and without CVP monitoring in both MIMIC-IV (CVP observed: 3.1% to 16.0%; CVP unobserved: 8.2% to 32.1%) and eICU-CRD (CVP observed: 4.5% to 17.8%; CVP unobserved: 4.2% to 18.0%). Adding the number of observed indicators and CVP measurement status to multivariable mortality models altered S3 vs S0 ORs by <1.6% (MIMIC-IV: 2.24 [2.05–2.44] to 2.27 [2.09–2.48]; eICU-CRD: 1.83 [1.63–2.04] to 1.84 [1.65–2.05]). Re-clustering using only the 6 universally measured core features (excluding CVP, natriuretic peptides, albumin, and lactate) yielded ARI=0.667 against the full 10-feature model. Elevated S3 mortality persisted across all 22 clinical subgroups including sepsis, non-sepsis, cardiac vs non-cardiac ICU, vasopressor, invasive ventilation, age >=65, and CKD (Figures 4B and 5)."
    )

    add_heading_tnr(doc, "3. Dynamic Day 1 to Day 2 Transitions and Incremental Prognostic Value", level=2)
    add_body(
        doc,
        "Among landmark-24 h patients surviving to Day 2, dynamic transitions dramatically re-stratified risk in both databases (Table 3, Figure 2). In MIMIC-IV (N=29,956), Persistent S3 (15.1%) experienced 34.50% 28-day mortality (adjusted OR 2.63 [2.39–2.90]), whereas Early-Resolved S3 (11.9%) fell to 18.79% (OR 1.19 [1.07–1.32]); head-to-head Persistent vs Early-Resolved S3 OR was 2.21 (1.97–2.49, P<0.0001). Conversely, New-Onset S3 on Day 2 (5.3%) surged to 25.83% mortality (OR 2.55 [2.24–2.92]). In eICU-CRD (N=53,874, hospital-clustered SEs), Early-Resolved S3 mortality (13.76%) returned essentially to baseline risk (adjusted OR 1.04 [0.94–1.15, P=0.42]), whereas Persistent S3 (21.56%, OR 1.64 [1.50–1.79]) and New-Onset S3 (17.42%, OR 1.65 [1.45–1.89]) remained highly elevated (Persistent vs Early-Resolved OR 1.57 [1.43–1.73, P<0.0001]). Adding Day-1 and Day-2 subtypes improved AUROC (MIMIC-IV: 0.7588 to 0.7734; eICU-CRD: 0.7605 to 0.7676) and category-free NRI (+0.356 and +0.257)."
    )
    add_styled_table(doc, t3a, caption="Table 3A. MIMIC-IV Dynamic Day 1 to Day 2 Trajectory Phenotypes and Adjusted 28-Day Mortality (N = 29,956).")
    add_styled_table(doc, t3b, caption="Table 3B. eICU-CRD Dynamic Day 1 to Day 2 Trajectory Phenotypes and Hospital-Clustered Adjusted Hospital Mortality (N = 53,874).")

    add_heading_tnr(doc, "4. Bolus Hemodynamic Responsiveness and Dual-Scale Fluid Treatment Heterogeneity", level=2)
    add_body(
        doc,
        "In 11,570 MIMIC-IV patients receiving a first crystalloid bolus (250–1,000 mL) without vasopressor escalation, adjusting for pre-bolus MAP revealed significantly blunted hemodynamic responsiveness (delta-MAP >=10%) in Vasodilated S2 (OR 0.63 [0.56–0.71, P<0.0001]) and Congested-Cardiorenal S3 (OR 0.72 [0.63–0.83, P<0.0001]) relative to S0 (Figure 4A). For post-24 h fluid therapy (Table 4, Figure 3), every +1 L/day positive balance increased mortality across all four subtypes in both MIMIC-IV (ORs 1.26–1.53) and eICU-CRD (ORs 1.02–1.06) without qualitative OR reversal. Crucially, achieving active decongestion (net fluid balance <-0.5 L/day) conferred comparable relative odds reductions across subtypes (MIMIC-IV OR 0.45–0.46; eICU-CRD OR 0.71–0.72; interaction ROR ~1.0), which translated into more than double the absolute mortality reduction in S3 versus S0 (MIMIC-IV ARD -12.94% vs -6.28%; eICU-CRD ARD -4.06% vs -1.84%). By contrast, loop diuretic administration alone (furosemide in 24–48 h, unconditioned on achieved negative balance) showed neutral HTE (MIMIC-IV S3 vs S0 ROR 0.95 [0.74–1.22]; eICU-CRD ROR 0.80 [0.59–1.09, P=0.155])."
    )
    add_styled_table(doc, t4[['Database', 'Exposure', 'Subtype', 'OR', 'OR_CI_lo', 'OR_CI_hi', 'ARD_pct', 'ARD_CI_lo', 'ARD_CI_hi', 'ROR_vs_S0', 'ROR_P']],
                     caption="Table 4. Dual-Scale Fluid Treatment Heterogeneity (Adjusted OR and Marginal Standardization ARD) Across Volume Subtypes in MIMIC-IV and eICU-CRD.")

    # Embed all 5 figures with concise legends
    add_heading_tnr(doc, "Figures", level=1)
    fig_caps = [
        ('Fig1_Subtype_Profiles_DualDB.png', 'Figure 1. Harmonized 10-indicator physiological profiles (MIMIC-IV derivation vs eICU-CRD direct projection) and external congestion/mortality validation.'),
        ('Fig2_Dynamic_Transitions_DualDB.png', 'Figure 2. Dynamic Day 1 to Day 2 transition mortality heatmaps and adjusted trajectory odds ratios across MIMIC-IV and eICU-CRD.'),
        ('Fig3_Fluid_HTE_OR_and_ARD_DualDB.png', 'Figure 3. Dual-scale fluid treatment heterogeneity: marginal absolute mortality impact of positive balance (+1 L/day) and active decongestion (<-0.5 L/day).'),
        ('Fig4_Bolus_Response_and_Subgroups.png', 'Figure 4. Clean crystalloid bolus hemodynamic responsiveness (pre-bolus MAP-adjusted) and dual-database clinical subgroup consistency.'),
        ('Fig5_ModelSelection_and_Missingness_Audit.png', 'Figure 5. EM-GMM model selection (K=2–6 BIC and bootstrap ARI) and missingness robustness stratified by CVP availability.'),
    ]
    for fn, cap in fig_caps:
        fp = FIG_DIR / fn
        if fp.exists():
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(str(fp), width=Inches(6.6))
            cp = doc.add_paragraph()
            cp.paragraph_format.space_after = Pt(10)
            cr = cp.add_run(cap)
            cr.italic = True
            cr.font.name = 'Times New Roman'
            cr.font.size = Pt(10)

    # Discussion & Limitations
    add_heading_tnr(doc, "Discussion", level=1)
    add_body(
        doc,
        "This 145,667-patient dual-database study demonstrates that missing-tolerant probabilistic clustering overcomes the structural missingness of bedside ICU volume monitoring to identify four reproducible physiological phenotypes across 207 hospitals. Three findings directly inform bedside fluid management: (1) Single-timepoint Day-1 phenotyping is insufficient—Day-2 phenotypic resolution of S3 reduces mortality to near-baseline levels in multicenter validation, whereas persistent or new-onset S3 identifies the highest-risk ICU patients; (2) Congested-Cardiorenal (S3) and Vasodilated (S2) patients exhibit significantly blunted hemodynamic MAP responsiveness to crystalloid boluses once starting MAP is accounted for; and (3) While positive fluid balance is universally harmful across phenotypes (no qualitative HTE on the OR scale), the clinical payoff of achieving net negative fluid balance (<-0.5 L/day) is more than twofold larger in absolute survival terms for Congested-Cardiorenal patients—and requires achieved negative balance rather than diuretic administration alone."
    )
    add_body(
        doc,
        "Limitations include the retrospective observational design, absence of bedside point-of-care ultrasound (LUS, VExUS, E/e') in structured EHR databases, potential residual confounding by indication in negative fluid balance and diuretic analyses (where ability to achieve negative balance partly reflects recovering renal and hemodynamic reserve), and unavailability of post-discharge 28-day mortality and full KDIGO AKI staging in eICU-CRD.",
        bold_prefix="Limitations: "
    )

    docx_path = MANUSCRIPT_DIR / '01_Manuscript_Dynamic_Volume_Subtypes_CriticalCare.docx'
    doc.save(docx_path)
    print(f"Saved publication-grade Word manuscript: {docx_path}")


if __name__ == '__main__':
    main()
