import json
import re
from pathlib import Path
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn

CC_DIR = Path('/Volumes/万剑华硬盘/液体管理/output/Dynamic_Volume_Subtypes_CC_v1')
FIG_DIR = CC_DIR / 'figures'
TAB_DIR = CC_DIR / 'tables'
ICM_DIR = Path('/Volumes/万剑华硬盘/液体管理/output/Dynamic_Volume_Subtypes_ICM_v1')
ICM_DIR.mkdir(parents=True, exist_ok=True)

NAVY = RGBColor(0x1B, 0x4F, 0x72)
DARK = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x4A, 0x55, 0x68)

# 30 Core Verified References in Intensive Care Medicine (Springer) Style
# Format: Author AB, Author CD et al (Year) Title. Journal Abbrev Vol:Pages. doi:...
REFERENCES_ICM_30 = [
    "1. Wiedemann HP, Wheeler AP, Bernard GR et al (2006) Comparison of two fluid-management strategies in acute lung injury. N Engl J Med 354:2564–2575. doi:10.1056/NEJMoa062200",
    "2. Payen D, de Pont AC, Sakr Y et al (2008) A positive fluid balance is associated with a worse outcome in patients with acute renal failure. Crit Care 12:R74. doi:10.1186/cc6916",
    "3. Boyd JH, Forbes J, Nakada TA, Walley KR, Russell JA (2011) Fluid resuscitation in septic shock: a positive fluid balance and elevated central venous pressure are associated with increased mortality. Crit Care Med 39:259–265. doi:10.1097/CCM.0b013e3181feeb15",
    "4. Sakr Y, Rubatto Birri PN, Kotfis K et al (2017) Higher fluid balance increases the risk of death from sepsis: results from a large international audit. Crit Care Med 45:386–394. doi:10.1097/CCM.0000000000002189",
    "5. Messmer AS, Zingg C, Müller M, Gerber JL, Schefold JC, Pfortmueller CA (2020) Fluid overload and mortality in adult critical care patients—a systematic review and meta-analysis of observational studies. Crit Care Med 48:1862–1870. doi:10.1097/CCM.0000000000004617",
    "6. Meyhoff TS, Hjortrup PB, Wetterslev J et al (2022) Restriction of intravenous fluid in ICU patients with septic shock. N Engl J Med 386:2459–2470. doi:10.1056/NEJMoa2202707",
    "7. Shapiro NI, Douglas IS, Brower RG et al (2023) Early restrictive or liberal fluid management for sepsis-induced hypotension. N Engl J Med 388:499–510. doi:10.1056/NEJMoa2212663",
    "8. Silversides JA, Major E, Ferguson AJ et al (2017) Conservative fluid management or deresuscitation for patients with sepsis or acute respiratory distress syndrome following the resuscitation phase of critical illness: a systematic review and meta-analysis. Intensive Care Med 43:155–170. doi:10.1007/s00134-016-4573-3",
    "9. Silversides JA, McMullan R, Emerson LM et al (2022) Feasibility of conservative fluid administration and deresuscitation compared with usual care in critical illness: the Role of Active Deresuscitation After Resuscitation-2 (RADAR-2) randomised clinical trial. Intensive Care Med 48:190–200. doi:10.1007/s00134-021-06596-8",
    "10. Malbrain MLNG, Van Regenmortel N, Saugel B et al (2018) Principles of fluid management and stewardship in septic shock: it is time to consider the four D's and the four phases of fluid therapy. Ann Intensive Care 8:66. doi:10.1186/s13613-018-0402-x",
    "11. Evans L, Rhodes A, Alhazzani W et al (2021) Surviving Sepsis Campaign: international guidelines for management of sepsis and septic shock 2021. Intensive Care Med 47:1181–1247. doi:10.1007/s00134-021-06506-y",
    "12. Marik PE, Cavallazzi R (2013) Does the central venous pressure predict fluid responsiveness? An updated meta-analysis and a plea for some common sense. Crit Care Med 41:1774–1781. doi:10.1097/CCM.0b013e31828a25fd",
    "13. Cecconi M, Hofer C, Teboul JL et al (2015) Fluid challenges in intensive care: the FENICE study: a global inception cohort study. Intensive Care Med 41:1529–1537. doi:10.1007/s00134-015-3850-x",
    "14. Monnet X, Marik PE, Teboul JL (2016) Prediction of fluid responsiveness: an update. Ann Intensive Care 6:111. doi:10.1186/s13613-016-0216-7",
    "15. Kattan E, Castro R, Miralles-Aguiar F, Hernández G, Rola P (2022) The emerging concept of fluid tolerance: a position paper. J Crit Care 71:154070. doi:10.1016/j.jcrc.2022.154070",
    "16. Beaubien-Souligny W, Rola P, Haycock K et al (2020) Quantifying systemic congestion with Point-Of-Care ultrasound: development of the venous excess ultrasound grading system. Ultrasound J 12:16. doi:10.1186/s13089-020-00163-w",
    "17. Andrei S, Bahr PA, Nguyen M, Bouhemad B, Guinot PG (2023) Prevalence of systemic venous congestion assessed by Venous Excess Ultrasound Grading System (VExUS) and association with acute kidney injury in a general ICU cohort: a prospective multicentric study. Crit Care 27:224. doi:10.1186/s13054-023-04524-4",
    "18. Muñoz F, Born P, Bruna M et al (2024) Coexistence of a fluid responsive state and venous congestion signals in critically ill patients: a multicenter observational proof-of-concept study. Crit Care 28:52. doi:10.1186/s13054-024-04834-1",
    "19. Mullens W, Abrahams Z, Francis GS et al (2009) Importance of venous congestion for worsening of renal function in advanced decompensated heart failure. J Am Coll Cardiol 53:589–596. doi:10.1016/j.jacc.2008.05.068",
    "20. Chen CY, Zhou Y, Wang P, Qi EY, Gu WJ (2020) Elevated central venous pressure is associated with increased mortality and acute kidney injury in critically ill patients: a meta-analysis. Crit Care 24:80. doi:10.1186/s13054-020-2770-5",
    "21. Famous KR, Delucchi K, Ware LB et al (2017) Acute respiratory distress syndrome subphenotypes respond differently to randomized fluid management strategy. Am J Respir Crit Care Med 195:331–338. doi:10.1164/rccm.201603-0645OC",
    "22. Seymour CW, Kennedy JN, Wang S et al (2019) Derivation, validation, and potential treatment implications of novel clinical phenotypes for sepsis. JAMA 321:2003–2017. doi:10.1001/jama.2019.5791",
    "23. Bhavani SV, Semler M, Qian ET et al (2022) Development and validation of novel sepsis subphenotypes using trajectories of vital signs. Intensive Care Med 48:1582–1592. doi:10.1007/s00134-022-06890-z",
    "24. Kent DM, Paulus JK, van Klaveren D et al (2020) The Predictive Approaches to Treatment effect Heterogeneity (PATH) Statement. Ann Intern Med 172:35–45. doi:10.7326/M18-3667",
    "25. Johnson AEW, Bulgarelli L, Shen L et al (2023) MIMIC-IV, a freely accessible electronic health record dataset. Sci Data 10:1. doi:10.1038/s41597-022-01899-x",
    "26. Pollard TJ, Johnson AEW, Raffa JD, Celi LA, Mark RG, Badawi O (2018) The eICU Collaborative Research Database, a freely available multi-center database for critical care research. Sci Data 5:180178. doi:10.1038/sdata.2018.178",
    "27. Dempster AP, Laird NM, Rubin DB (1977) Maximum likelihood from incomplete data via the EM algorithm. J R Stat Soc Series B Methodol 39:1–22. doi:10.1111/j.2517-6161.1977.tb01600.x",
    "28. Collins GS, Moons KGM, Dhiman P et al (2024) TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. BMJ 385:e078378. doi:10.1136/bmj-2023-078378",
    "29. Li F, Morgan KL, Zaslavsky AM (2018) Balancing covariates via propensity score weighting. J Am Stat Assoc 113:390–400. doi:10.1080/01621459.2016.1260466",
    "30. VanderWeele TJ, Ding P (2017) Sensitivity analysis in observational research: introducing the E-value. Ann Intern Med 167:268–274. doi:10.7326/M16-2607",
]


def set_doc_defaults_en(doc):
    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
    normal = doc.styles['Normal']
    normal.font.name = 'Times New Roman'
    normal.font.size = Pt(11)
    normal.font.color.rgb = DARK
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(5)


def set_run_font_zh(run, size_pt=10.5, bold=False, italic=False, color=DARK):
    run.font.name = 'Times New Roman'
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = parse_xml(f'<w:rFonts {nsdecls("w")}/>')
        rPr.append(rFonts)
    rFonts.set(qn('w:eastAsia'), 'Songti SC')
    rFonts.set(qn('w:ascii'), 'Times New Roman')
    rFonts.set(qn('w:hAnsi'), 'Times New Roman')


def set_doc_defaults_zh(doc):
    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
    normal = doc.styles['Normal']
    normal.font.name = 'Times New Roman'
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = DARK
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(5)


def add_heading_en(doc, text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = 'Times New Roman'
    r.font.bold = True
    r.font.size = Pt(14 if level == 1 else (12 if level == 2 else 11))
    r.font.color.rgb = NAVY if level <= 2 else DARK
    return p


def add_body_en(doc, text, bold_prefix=None, space_after=5, italic=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = 'Times New Roman'
        rb.font.bold = True
        rb.font.size = Pt(11)
        rb.font.color.rgb = DARK
    r = p.add_run(text)
    r.font.name = 'Times New Roman'
    r.font.size = Pt(11)
    r.font.italic = italic
    r.font.color.rgb = DARK
    return p


def add_heading_zh(doc, text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font_zh(r, size_pt=(14 if level == 1 else (12 if level == 2 else 11)), bold=True, color=(NAVY if level <= 2 else DARK))
    return p


def add_body_zh(doc, text, bold_prefix=None, space_after=5, italic=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        set_run_font_zh(rb, size_pt=10.5, bold=True, italic=False, color=DARK)
    r = p.add_run(text)
    set_run_font_zh(r, size_pt=10.5, bold=False, italic=italic, color=DARK)
    return p


def style_three_line_table(table, headers, rows, font_size=8.0, zh=False):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="12" w:space="0" w:color="1B4F72"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="1B4F72"/>'
        '<w:insideH w:val="none"/>'
        '<w:insideV w:val="none"/>'
        '<w:left w:val="none"/>'
        '<w:right w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)

    hdr_cells = table.rows[0].cells
    trPr = table.rows[0]._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for j, h in enumerate(headers):
        cell = hdr_cells[j]
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="EBF5FB"/>'))
        tcPr.append(parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="1B4F72"/>'
            '</w:tcBorders>'
        ))
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(str(h))
        if zh:
            set_run_font_zh(r, size_pt=font_size, bold=True, color=NAVY)
        else:
            r.font.name = 'Times New Roman'
            r.font.bold = True
            r.font.size = Pt(font_size)
            r.font.color.rgb = NAVY

    for i, row_vals in enumerate(rows):
        row = table.add_row()
        trPr_r = row._tr.get_or_add_trPr()
        trPr_r.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        bg = 'F8F9F9' if i % 2 == 1 else 'FFFFFF'
        for j, val in enumerate(row_vals):
            cell = row.cells[j]
            tcPr = cell._tc.get_or_add_tcPr()
            tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{bg}"/>'))
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(1.5)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(val))
            s_val = str(val)
            is_b = (j == 0 and (
                'S3' in s_val or s_val.startswith('Persistent') or s_val.startswith('Panel ') or
                s_val.startswith('Head-to-Head') or s_val.startswith('Overlap-Weighted') or
                s_val.startswith('持续') or s_val.startswith('部分') or s_val.startswith('头对头') or s_val.startswith('重叠加权')
            ))
            if zh:
                set_run_font_zh(r, size_pt=font_size, bold=is_b, color=DARK)
            else:
                r.font.name = 'Times New Roman'
                r.font.size = Pt(font_size)
                r.font.bold = is_b
                r.font.color.rgb = DARK


def count_words(text):
    return len(re.findall(r'\S+', text))


# ==============================================================================
# 1. ENGLISH ICM ORIGINAL PAPER (Strict ICM Compliance)
# ==============================================================================
def build_icm_english_manuscript(m, s):
    # Prepare Abstract (ICM: Purpose, Methods, Results, Conclusion; 150-250 words)
    abs_parts = [
        ("Purpose: ", "Non-stratified ICU fluid trials have been neutral, partly because selective monitoring of central venous pressure (CVP) and natriuretic peptides impedes bedside phenotyping. We derived and validated missing-tolerant dynamic volume subtypes and assessed Day-2 transitions, bolus responsiveness, and causal fluid heterogeneity."),
        ("Methods: ", "We studied 145,667 adult first ICU stays (>=24 h, non-ESRD) in MIMIC-IV v3.1 (N=50,255) and eICU-CRD v2.0 (206 hospitals, N=95,412). An exact marginalized diagonal Gaussian mixture model across 10 indicators clustered patients without imputation and projected zero-refit onto eICU-CRD and Day-2 features (landmark-24 h N=29,956; N=53,874). We evaluated bolus responsiveness (N=11,570) and fluid heterogeneity via odds ratios (OR) and overlap-weighted (OW) absolute risk differences (ARD)."),
        ("Results: ", "Four subtypes were optimal (bootstrap ARI 0.732): S0 Normovolemic (31.0%), S1 High-Output/Decongesting (13.3%), S2 Vasodilated/Hemodiluted (33.2%), and S3 Congested-Cardiorenal (22.6%), replicating zero-refit in eICU-CRD (cosine similarity 0.934–0.988). S3 showed the highest pulmonary edema (41.2%), severe AKI (OR 5.79), RRT (OR 13.36), and mortality (MIMIC-IV 28-day: 27.5% vs 7.4%, OR 2.24 [2.05–2.44]; eICU-CRD hospital: 17.9% vs 4.2%, OR 1.83 [1.63–2.04]). Persistent versus Early-Resolved S3 at Day 2 increased mortality (OR 2.21 and 1.57; P<0.0001). Bolus response was blunted in S2 (OR 0.63) and S3 (OR 0.72). Active decongestion (<−0.5 L/day) yielded 2.1- to 2.4-fold larger causal OW benefit in S3 (SMD=0.000; MIMIC-IV ARD −13.22% [NNT 8] vs −5.53% [NNT 18]; eICU-CRD −3.83% vs −1.81%)."),
        ("Conclusion: ", "Missing-tolerant dynamic volume subtyping identifies reproducible phenotypes without invasive monitoring; Day-2 persistence governs mortality, and S3 derives over twofold greater causal survival benefit from active decongestion."),
    ]
    abs_word_count_with_labels = sum(count_words(p + t) for p, t in abs_parts)
    abs_word_count_body = sum(count_words(t) for _, t in abs_parts)

    take_home = (
        "Across 145,667 ICU admissions, an exact marginalized mixture model identifies four reproducible dynamic volume subtypes from routine EHR data without universal invasive monitoring. "
        "Day-2 persistence of the congested-cardiorenal subtype (S3) governs mortality, and active decongestion (<−0.5 L/day) yields over twofold greater causal survival benefit in S3, enabling EHR-native enrichment for deresuscitation trials."
    )
    take_home_words = count_words(take_home)

    tweet_140 = "Dynamic volume subtyping in 145,667 ICU stays: Day-2 S3 congestion drives mortality & gains >2x causal survival benefit from decongestion."

    # Main Text Sections (ICM: Introduction, Methods, Results, Discussion, Conclusion; strictly <= 3,000 words)
    intro_paras = [
        "Intravenous fluid administration is among the most frequent interventions in intensive care medicine, yet its therapeutic margin is narrow. Observational cohorts across two decades have consistently linked cumulative positive fluid balance to acute kidney injury (AKI), prolonged mechanical ventilation, and excess mortality [1–5]. Despite this consistent epidemiological association, multicenter randomized controlled trials (RCTs) comparing uniform non-stratified restrictive versus standard or liberal fluid protocols in septic shock—including CLASSIC and CLOVERS—demonstrated no overall mortality reduction [6, 7], while conservative fluid management in acute lung injury (FACTT) improved ventilator-free days without reducing 60-day mortality [1]. Similarly, systematic reviews and the RADAR-2 pilot trial confirmed that active deresuscitation lowers cumulative fluid balance but underscored the unresolved challenge of identifying which critically ill patients derive meaningful survival benefit from active fluid removal [8–11].",
        "A primary explanation for neutral unstratified fluid trials is profound physiological heterogeneity. Traditional hemodynamic frameworks focused on fluid responsiveness—whether stroke volume increases following preload expansion—showing that static central venous pressure (CVP) poorly predicts responsiveness [12–14]. More recently, the paradigm of fluid tolerance and systemic venous congestion has emphasized that organ dysfunction develops when elevated venous filling pressures impair renal and splanchnic perfusion, even when preload responsiveness persists [15–20]. Point-of-care Doppler frameworks such as the Venous Excess Ultrasound (VExUS) grading system quantify systemic venous congestion at the bedside [16–18], yet structured ultrasound parameters are rarely captured in routine electronic health records (EHRs), constraining population-wide phenotyping and predictive trial enrichment.",
        "Unsupervised subphenotyping has revealed reproducible clinical subphenotypes with heterogeneous treatment effects (HTE) in acute respiratory distress syndrome (ARDS) and sepsis [21–23], including differential mortality responses to randomized fluid strategy in FACTT [21]. However, applying conventional clustering algorithms to routine ICU volume variables encounters two major methodological barriers: (1) selective, non-random monitoring of specialized congestion markers (CVP is recorded in only 17%–26% of ICU stays and natriuretic peptides in 5%–14%), whereby complete-case deletion excludes over three-quarters of critically ill patients and imputation distorts unobserved extremes; and (2) static single-timepoint clustering neglects physiological evolution from resuscitation (Day 1) to stabilization and evacuation (Day 2) [10, 23]. Furthermore, evaluating HTE exclusively on the multiplicative odds ratio (OR) scale can obscure clinically decisive differences in absolute risk reduction among high-risk congested patients, as highlighted by the Predictive Approaches to Treatment effect Heterogeneity (PATH) Statement [24].",
        "To address these barriers, we developed and externally validated a missing-tolerant dynamic volume subtyping framework using an exact marginalized expectation-maximization Gaussian mixture model (EM-GMM) across 145,667 critically ill adults in MIMIC-IV and the multicenter eICU Collaborative Research Database (eICU-CRD). We tested four prespecified hypotheses: (1) missing-tolerant subtyping identifies reproducible volume phenotypes across institutions without model refitting or distortion from informative missingness; (2) Day 1 to Day 2 phenotype transitions add substantial incremental prognostic value beyond baseline severity; (3) subtypes exhibit distinct hemodynamic responsiveness to clean crystalloid boluses; and (4) active decongestion yields a substantially greater causal absolute survival benefit in the congested-cardiorenal subtype."
    ]

    methods_sections = [
        ("Study design, data sources, and eligibility", [
            "We conducted a retrospective dual-database cohort study reported in accordance with the TRIPOD+AI statement [28] and STROBE guidelines. Derivation was performed in MIMIC-IV v3.1 (Beth Israel Deaconess Medical Center, Boston, MA, USA) [25], and external validation in the multicenter eICU-CRD v2.0 (208 US hospitals) [26]. Both databases are fully deidentified and exempt from institutional review board informed consent; analyses complied with PhysioNet credentialed data use agreements.",
            "We included adult patients (age >= 18 years) during their first ICU admission with ICU length of stay (LOS) >= 24 h. Patients with end-stage renal disease (ESRD) or chronic maintenance dialysis prior to admission were excluded, as were eICU-CRD stays with fewer than three observed Day-1 volume indicators (final derivation N = 50,255; external validation N = 95,412 across 206 hospitals; total N = 145,667). For dynamic Day 1 to Day 2 transition and post-24 h fluid HTE analyses, we defined a landmark-24 h cohort restricted to patients alive in the ICU for >= 48 h with >= 2 observed Day-2 indicators (MIMIC-IV N = 29,956; eICU-CRD N = 53,874)."
        ]),
        ("Variable harmonization and exact marginalized EM-GMM", [
            "Ten routinely collected indicators spanning five pathophysiological domains were extracted separately for Day 1 (0–24 h) and Day 2 (24–48 h): central filling pressure (median CVP, mmHg), atrial stretch (NT-proBNP in MIMIC-IV; BNP in eICU-CRD, aligned via database-specific log1p z-standardization), systemic perfusion pressure (median MAP, mmHg), tissue hypoperfusion (maximum lactate, mmol/L), renal filtration and congestion (maximum serum creatinine, mg/dL; BUN/creatinine ratio), hemodilution and capillary leak (minimum hematocrit, %; minimum serum albumin, g/dL), and renal output and volume load (24-h urine/total output, mL/kg/h; 24-h net fluid balance, mL/kg). Right-skewed biomarkers were log1p-transformed, winsorized at the 0.5th and 99.5th percentiles, and z-standardized using MIMIC-IV Day-1 parameters; eICU-CRD and Day-2 features were transformed strictly using fixed derivation parameters and projected zero-refit.",
            "To cluster patients directly under heterogeneous clinical missingness without complete-case deletion or imputation, we implemented an exact marginalized diagonal EM-GMM [27] (mathematical formulation in Electronic Supplementary Material [ESM] Supplementary Methods). In the E-step, component log-likelihoods for each patient are evaluated strictly over observed indicators by analytically integrating out unobserved dimensions under diagonal covariance. In the M-step, feature-specific means and variances are updated solely across patients observing that feature, weighted by posterior responsibilities. Candidate models (K = 2 to 6) were fit in MIMIC-IV with multiple random initializations and selected jointly by Bayesian Information Criterion (BIC) elbow, normalized entropy, mean maximum posterior probability, minimum cluster prevalence (>= 10%), and 5x80% subsample bootstrap adjusted Rand index (ARI). Fixed MIMIC-IV parameters were projected zero-refit onto eICU-CRD, assessing structural transportability via mean posterior probability and 10-dimensional centroid cosine similarity."
        ]),
        ("Endpoints, dynamic trajectories, fluid HTE, and sensitivity suite", [
            "Primary endpoints were 28-day mortality in MIMIC-IV and in-hospital mortality in eICU-CRD. Independent external validators excluded from clustering comprised Day-1 radiographic pulmonary edema (structured radiology report parsing in MIMIC-IV, N = 36,133), 7-day KDIGO AKI (overall and severe Stage 2–3), 7-day renal replacement therapy (RRT), pulmonary artery diastolic pressure (PADP), PaO2/FiO2 ratio, APACHE IV score, and prolonged ICU LOS >= 7 days.",
            "In landmark-24 h cohorts, patients were classified into four Day 1 -> Day 2 trajectory phenotypes: Persistently Non-Congested (non-S3 -> non-S3, reference), Early-Resolved S3 (S3 -> non-S3), New-Onset S3 (non-S3 -> S3), and Persistent S3 (S3 -> S3). Multivariable logistic regression models adjusted for age, sex, ICU type, sepsis, and baseline severity/comorbidities (APACHE IV in eICU-CRD; heart failure, chronic kidney disease [CKD], vasopressors, and invasive mechanical ventilation in MIMIC-IV), using hospital-clustered robust standard errors in eICU-CRD. Incremental prognostic performance was quantified by AUROC, Brier score, and category-free net reclassification improvement (NRI).",
            "Following PATH recommendations [24], fluid HTE was evaluated via subtype-by-exposure interactions across three post-24 h exposures: (1) continuous net fluid balance (+1 L/day over 24–72 h in MIMIC-IV; +1 L over 24–48 h in eICU-CRD, plus restricted cubic spline curves from −2.5 to +4.0 L/day); (2) active decongestion (< −0.5 L/day); and (3) unconditioned loop diuretic exposure (furosemide during 24–48 h). We reported multiplicative ORs (and ratios of ORs [ROR] vs S0), marginal standardization absolute risk differences (ARDs) with implied numbers needed to treat (NNT = 100 / |ARD|), and causal propensity-score overlap-weighted (OW) ARDs [29]. Clean crystalloid bolus responsiveness in MIMIC-IV was assessed across first isotonic crystalloid boluses (250–1000 mL) administered without concurrent vasopressor initiation or escalation within +/- 1 h (N = 11,570), modeling delta MAP >= 10% within 1 h post-bolus adjusted for pre-bolus MAP and baseline covariates.",
            "Ten prespecified sensitivity batteries stress-tested robustness (ESM Fig. E3–E4, Tables E9–E16): (1) posterior certainty thresholds (P_max >= 0.70, 0.80, 0.90); (2) alternative algorithms (median-imputed k-means, >= 8 observed features, K = 3 and K = 5); (3) alternative organ endpoints and exclusions (hospital mortality, severe Stage 2–3 AKI, 7-day RRT, LOS >= 7 days, excluding CKD, excluding cardiac/CVICU); (4) 10-indicator leave-one-feature-out (LOFO) ablation; (5) four negative-balance cutoffs (< 0.0 to < −1.5 L/day); (6) within-subtype propensity-score OW targeting exact covariate balance (standardized mean difference [SMD] = 0.000) [29]; (7) Landmark-72 h survivor conditioning excluding immortal-time bias; (8) cross-ICU transportability across 11 ICU unit types; (9) VanderWeele and Ding E-values [30]; and (10) alternative bolus response definitions (delta MAP >= 5 mmHg, >= 10%, >= 15%)."
        ]),
    ]

    results_sections = [
        ("Cohort characteristics, optimal model, and zero-refit external validation", [
            "We analyzed 145,667 critically ill adults: 50,255 in MIMIC-IV and 95,412 across 206 US hospitals in eICU-CRD. Core parameters had 85%–99% coverage in both cohorts (MAP 99.5%/98.5%, creatinine 99.7%/97.5%, hematocrit 98.7%/97.5%, urine output 93.6%/85.8%, 24-h net balance 93.5%/84.7%), whereas specialized congestion markers were selectively measured (CVP 25.6% vs 16.9%; NT-proBNP/BNP 5.4% vs 14.2%; albumin 35.7% vs 68.4%; lactate 65.8% vs 38.5%). Across K = 2 to 6 in MIMIC-IV (ESM Fig. E1, Table E2), K = 4 was optimal (BIC 959,881.1; normalized entropy 0.638; mean maximum posterior probability 0.800; minimum cluster size 13.3%), achieving the highest 5x80% bootstrap stability (ARI = 0.732 vs 0.686 for K = 3 and 0.610 for K = 5).",
            "The four subtypes separated cleanly in PCA latent space (PC1 23.0%, PC2 17.1%; Fig. 1A) and replicated zero-refit in eICU-CRD with high structural agreement (mean posterior probability 0.798; centroid cosine similarities 0.982 [S0], 0.988 [S1], 0.974 [S2], and 0.934 [S3]; Table 1 and Fig. 1B–D): S0 Normovolemic/Compensated (31.0% MIMIC-IV, 33.7% eICU-CRD; MAP 85–88 mmHg, creatinine 0.9 mg/dL, lowest mortality 7.4% and 4.2%); S1 High-Output/Decongesting (13.3% and 10.6%; vigorous output, negative 24-h balance −26.3 and −49.4 mL/kg, CVP 8–9 mmHg, mortality 8.0% and 5.9%); S2 Vasodilated/Hemodiluted (33.2% and 32.6%; MAP 72–73 mmHg, vasopressors 45.3%, hematocrit 30.2%–31.2%, albumin 2.8–3.0 g/dL, mortality 11.1% and 9.3%); and S3 Congested-Cardiorenal/Hypoperfused (22.6% and 23.0%; highest CVP 12.0 mmHg, NT-proBNP 7,057 pg/mL, BNP 1,080 pg/mL, lactate 2.5–2.7 mmol/L, creatinine 1.7–2.4 mg/dL, positive 24-h balance +26.1 and +29.3 mL/kg). On independent external validators, S3 exhibited the highest radiographic pulmonary edema (41.2% vs 23.5% in S0), 7-day KDIGO AKI (59.1% vs 21.1%; severe Stage 2–3 AKI OR 5.79 [5.15–6.52]), 7-day RRT (8.5% vs 0.2%; OR 13.36 [9.31–19.18]), lowest PaO2/FiO2 (150.0 vs 187.5 mmHg), highest APACHE IV (69 vs 43), and highest mortality (MIMIC-IV 28-day: 27.5%, adjusted OR 2.24 [95% CI 2.05–2.44]; eICU-CRD hospital: 17.9%, hospital-clustered OR 1.83 [1.63–2.04]; Table 1, Fig. 1D)."
        ]),
        ("Dynamic Day 1 to Day 2 transitions and incremental prognostic utility", [
            "In landmark-24 h cohorts (MIMIC-IV N = 29,956; eICU-CRD N = 53,874), subtype assignments shifted substantially between Day 1 and Day 2 (Fig. 2A–B; 4x4 transition matrices in ESM Fig. E2, Table E4). Among Day-1 S3 patients, 44.2% (3,577/8,090) in MIMIC-IV and 38.0% (5,495/14,453) in eICU-CRD resolved to a non-S3 subtype by Day 2, whereas 55.8% and 62.0% persisted.",
            "Trajectories strongly differentiated survival (Fig. 2C–D, ESM Table E1). Relative to Persistently Non-Congested patients (MIMIC-IV 10.7%; eICU-CRD 8.6%), Early-Resolved S3 had only modestly higher mortality in MIMIC-IV (18.8%, OR 1.19 [1.07–1.32], P = 0.0015) and returned to baseline risk in eICU-CRD (13.8%, OR 1.04 [0.94–1.15], P = 0.42). By contrast, New-Onset S3 (MIMIC-IV 25.8%, OR 2.55 [2.24–2.92]; eICU-CRD 17.4%, OR 1.65 [1.45–1.89]) and Persistent S3 (MIMIC-IV 34.5%, OR 2.63 [2.39–2.90]; eICU-CRD 21.6%, OR 1.64 [1.50–1.79]) carried substantially elevated mortality (all P < 0.0001). Head-to-head, Persistent versus Early-Resolved S3 increased mortality odds by 2.21-fold in MIMIC-IV (95% CI 1.97–2.49, E-value 2.34) and 1.57-fold in eICU-CRD (1.43–1.73, E-value 1.82; both P < 0.0001). Incorporating Day-1 and Day-2 subtypes progressively improved discrimination and reclassification over baseline models (MIMIC-IV AUROC 0.7588 -> 0.7636 -> 0.7734, Day-2 NRI +0.317; eICU-CRD AUROC 0.7605 -> 0.7641 -> 0.7676, Day-2 NRI +0.244; Fig. 2D)."
        ]),
        ("Dual-scale fluid HTE, causal overlap weighting, and bolus responsiveness", [
            "Continuous fluid balance showed steep, monotonic mortality curves across all subtypes (Fig. 3A–B): MIMIC-IV S3 adjusted 28-day mortality rose from 16.68% at −2.5 L/day to 25.85% at 0.0 L/day and 43.06% at +4.0 L/day (S0: 4.84% to 10.28% to 34.28%), while eICU-CRD S3 hospital mortality declined from 18.57% at 0.0 L/day to 13.76% at −2.5 L/day. Incremental positive balance (+1 L/day) increased mortality universally (ESM Table E1).",
            "For active decongestion (< −0.5 L/day), multiplicative ORs were similar in S0 and S3 (MIMIC-IV 0.452 vs 0.461, ROR 1.020, P = 0.843; eICU-CRD 0.723 vs 0.714, ROR 0.987, P = 0.907), yet marginal standardization revealed a 2.06- to 2.21-fold larger absolute survival benefit in S3 (MIMIC-IV ARD −12.94% [NNT 8] vs −6.28% [NNT 16]; eICU-CRD −4.06% vs −1.84%). Within-subtype propensity-score overlap weighting achieved exact covariate balance across all 10 MIMIC-IV and 7 eICU-CRD confounders (all post-weighting SMD = 0.000; ESM Fig. E3B–C, Table E13) and confirmed a 2.39-fold larger causal absolute benefit in MIMIC-IV S3 (OW ARD −13.22% [−15.24% to −11.20%], OW OR 0.488 [0.434–0.548], NNT 8 vs S0 −5.53% [−6.76% to −4.30%], NNT 18; E-value 2.31) and 2.12-fold larger benefit in eICU-CRD S3 (OW ARD −3.83% [−6.06% to −1.60%], NNT 26 vs S0 −1.81% [−3.09% to −0.54%], NNT 55; E-value 1.65; Fig. 3C). Excess S3 benefit persisted across four negative-balance cutoffs (< 0.0 to < −1.5 L/day; Fig. 3D) and Landmark-72 h survivors (MIMIC-IV S3 ARD −11.04% vs S0 −5.21%; eICU-CRD −3.82% vs −2.12%). Unconditioned furosemide exposure (24–48 h) remained neutral (MIMIC-IV S3 OR 1.000 [0.875–1.143]; eICU-CRD S3 OR 0.932 [0.753–1.154]).",
            "Across 11,570 clean isotonic crystalloid boluses without concurrent vasopressor escalation in MIMIC-IV, pre-bolus-MAP-adjusted responsiveness was consistently blunted in S2 and S3 across all three definitions (Fig. 4A, ESM Table E16): delta MAP >= 10% (S2 OR 0.630 [0.560–0.708]; S3 OR 0.723 [0.633–0.827]), >= 5 mmHg (S2 0.648; S3 0.745), and >= 15% (S2 0.569; S3 0.689; all P < 0.0001)."
        ]),
        ("Comprehensive 10-battery sensitivity and transportability audit", [
            "All ten sensitivity batteries corroborated the primary findings (Fig. 4B–D, ESM Fig. E3–E4, Tables E3 and E9–E15): (1) steep S3-versus-S0 mortality gradients persisted among patients without CVP monitoring (MIMIC-IV 27.5% vs 8.2%; eICU-CRD 15.3% vs 3.9%), with <1.6% OR shift after adjusting for observed-feature count and CVP availability (MIMIC-IV 2.238 -> 2.274; eICU-CRD 1.825 -> 1.839); (2) in 10-indicator LOFO ablation, dropping CVP (OR 2.275) or NT-proBNP (OR 2.274) left S3 risk invariant, with all single-feature drops tightly bounded between OR 1.964 and 2.430 (Fig. 4B); (3) tightening posterior probability thresholds strengthened S3 risk monotonically in MIMIC-IV (All 2.238 -> P_max >= 0.70: 2.460 -> >= 0.80: 2.481 -> >= 0.90: 2.664; eICU-CRD 1.825 -> 1.916); (4) median-imputed k-means (OR 2.293), >= 8 features (3.337), K = 3 (2.259), K = 5 (2.571), hospital mortality (2.111), Landmark-72 h survivors (1.677), excluding CKD (2.429), and excluding cardiac/CVICU (1.978) all confirmed excess S3 mortality (Fig. 4C); (5) cross-ICU transportability confirmed significant S3 risk across 10 of 11 ICU unit types (MIMIC-IV OR 1.49–6.22; eICU-CRD OR 1.81–2.38; Neuro ICU 1.15 [0.90–1.46]; ESM Fig. E4); and (6) S3 predicted higher mortality across all 20 clinical subgroups (all P < 0.0001; Fig. 4D). E-values ranged from 1.65 to 2.36 (lower CI bounds 1.45–2.22)."
        ]),
    ]

    disc_paras = [
        "Across 145,667 critically ill adults in 207 ICUs, an exact marginalized EM-GMM resolves four reproducible, missing-tolerant volume subtypes from routine EHR data without universal invasive monitoring or complete-case deletion. Three findings carry direct clinical and trial-design implications.",
        "First, this framework connects bedside venous congestion assessment (e.g., VExUS) [16–18] with scalable EHR phenotyping. Because structured Doppler metrics are rarely captured in routine EHRs, analytically marginalizing unobserved variables across five domains [27] identifies S3 Congested-Cardiorenal patients with >93% centroid cosine similarity across 206 external hospitals—including among the >75% of patients lacking CVP catheters. Crucially, S3 converged with independent cardiorenal congestion validators (radiographic edema 41.2%, severe Stage 2–3 AKI OR 5.79, 7-day RRT OR 13.36, elevated PADP, impaired oxygenation) [19, 20] and remained invariant in LOFO ablation.",
        "Second, landmark-24 h modeling shows that Day-1 phenotypes are modifiable and Day-2 reassessment is the decisive prognostic checkpoint. Nearly 38%–44% of Day-1 S3 patients resolved by 48 h, with adjusted mortality returning to baseline in eICU-CRD (OR 1.04) and falling sharply in MIMIC-IV (OR 1.19), whereas persistent or new-onset S3 carried markedly higher mortality. These findings parallel dynamic sepsis trajectory phenotyping [23] and quantitatively anchor the four-phase ROSE stewardship model [10] at the 24–48 h de-escalation window.",
        "Third, dual-scale and overlap-weighted HTE analyses clarify the divergence between observational fluid-overload studies and neutral unstratified RCTs [1, 6–9, 21, 24, 29]. Although multiplicative ORs for active decongestion (< −0.5 L/day) appeared similar across subtypes (ROR ~1.0), S3 carries threefold to fourfold higher baseline mortality, yielding a 2.1- to 2.4-fold larger causal absolute survival benefit under exact covariate balance (SMD = 0.000; MIMIC-IV NNT 8 vs 18; eICU-CRD NNT 26 vs 55) that persisted across Landmark-72 h and four-cutoff checks. Conversely, unconditioned furosemide was neutral, indicating that diuretic prescription without achieving negative fluid balance does not improve survival. Coupled with blunted crystalloid bolus responsiveness in S2 and S3 across three thresholds, uniform non-stratified restriction dilutes benefit: S2 vasodilated patients reflect vasoplegia requiring earlier vasopressors, whereas S3 congested patients represent the primary enrichment target for protocolized deresuscitation—including stepped diuretics or ultrafiltration when loop monotherapy fails [9, 19].",
        "Limitations include residual unmeasured confounding inherent to observational designs despite exact OW (SMD = 0.000), Landmark-72 h conditioning, E-values of 1.65–2.36 [30], and 206-hospital replication; assay and endpoint differences between MIMIC-IV (NT-proBNP, 28-day mortality) and eICU-CRD (BNP, hospital mortality); and absence of bedside echocardiography or VExUS Doppler measurements, which should be paired prospectively with EHR-derived S3 probabilities."
    ]

    concl_paras = [
        "Across 145,667 critically ill adults, missing-tolerant exact marginalized EM-GMM identifies four reproducible dynamic volume subtypes without complete-case deletion. Day-2 persistence governs mortality, bolus responsiveness is blunted in S2 and S3, and active decongestion (< −0.5 L/day) confers over twofold greater causal absolute survival benefit in S3, providing an immediately deployable EHR-native enrichment framework for individualized fluid stewardship and future deresuscitation trials."
    ]

    # Count main-text words (Introduction + Methods + Results + Discussion + Conclusion)
    main_text_blocks = list(intro_paras)
    for _, plist in methods_sections:
        main_text_blocks.extend(plist)
    for _, plist in results_sections:
        main_text_blocks.extend(plist)
    main_text_blocks.extend(disc_paras)
    main_text_blocks.extend(concl_paras)
    main_word_count = sum(count_words(p) for p in main_text_blocks)

    doc = Document()
    set_doc_defaults_en(doc)

    # ---------------- TITLE PAGE (ICM Separate Title Page) ----------------
    p_cat = doc.add_paragraph()
    r_cat = p_cat.add_run('ORIGINAL ARTICLE  |  Intensive Care Medicine')
    r_cat.font.name = 'Times New Roman'; r_cat.font.bold = True; r_cat.font.size = Pt(10); r_cat.font.color.rgb = NAVY

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(8)
    rt = p_title.add_run('Dynamic volume subphenotypes and heterogeneity of response to active decongestion in critically ill patients: a multicenter validation study')
    rt.font.name = 'Times New Roman'; rt.font.bold = True; rt.font.size = Pt(15.5); rt.font.color.rgb = NAVY

    add_body_en(doc, 'Dynamic volume subphenotypes and decongestion HTE', bold_prefix='Short Running Title: ')
    add_body_en(doc, '[Author List to be Completed by Corresponding Author]', bold_prefix='Authors: ')
    add_body_en(doc, '[Department of Critical Care Medicine / Institutional Affiliations to be Completed]', bold_prefix='Affiliations: ')
    add_body_en(doc, '[Name, Full Postal Address, Email, ORCID to be Completed]', bold_prefix='Corresponding Author: ')
    add_body_en(doc, f'Abstract: {abs_word_count_with_labels} words (strictly <= 250); Main text: {main_word_count:,} words (strictly <= 3,000); Main display items: 5 (1 Table, 4 Multi-Panel Figures; strictly <= 5); References: 30; Electronic Supplementary Material: Supplementary Methods, 4 Figures (Fig. E1–E4), 16 Tables (Table E1–E16).', bold_prefix='Manuscript Metrics: ')
    add_body_en(doc, 'Fluid management; Venous congestion; Dynamic subphenotypes; Treatment effect heterogeneity; Overlap weighting.', bold_prefix='Keywords (5): ')

    add_heading_en(doc, 'Take-home message', level=2)
    add_body_en(doc, take_home, space_after=6)

    add_heading_en(doc, '140-Character Tweet', level=2)
    add_body_en(doc, f"{tweet_140} ({len(tweet_140)} characters)", space_after=6, italic=True)

    doc.add_page_break()

    # ---------------- STRUCTURED ABSTRACT (ICM: Purpose, Methods, Results, Conclusion) ----------------
    add_heading_en(doc, 'Abstract', level=1)
    for prefix, text in abs_parts:
        add_body_en(doc, text, bold_prefix=prefix)

    # ---------------- INTRODUCTION ----------------
    add_heading_en(doc, 'Introduction', level=1)
    for p in intro_paras:
        add_body_en(doc, p)

    # ---------------- METHODS ----------------
    add_heading_en(doc, 'Methods', level=1)
    for subh, plist in methods_sections:
        add_heading_en(doc, subh, level=2)
        for p in plist:
            add_body_en(doc, p)

    # ---------------- RESULTS ----------------
    add_heading_en(doc, 'Results', level=1)
    for subh, plist in results_sections:
        add_heading_en(doc, subh, level=2)
        for p in plist:
            add_body_en(doc, p)

    # ---------------- DISCUSSION ----------------
    add_heading_en(doc, 'Discussion', level=1)
    for p in disc_paras:
        add_body_en(doc, p)

    # ---------------- CONCLUSION ----------------
    add_heading_en(doc, 'Conclusion', level=1)
    for p in concl_paras:
        add_body_en(doc, p)

    # ---------------- DECLARATIONS (ICM Format) ----------------
    add_heading_en(doc, 'Declarations', level=1)
    add_body_en(doc, 'Both MIMIC-IV v3.1 and eICU-CRD v2.0 are publicly available, deidentified critical care databases hosted on PhysioNet; institutional review board approval and informed consent were waived by the host institutions. Analyses complied with PhysioNet credentialed data use agreements.', bold_prefix='Ethics approval and consent to participate: ')
    add_body_en(doc, 'The authors declare no conflicts of interest.', bold_prefix='Conflicts of interest: ')
    add_body_en(doc, '[Funding sources to be completed by the authors].', bold_prefix='Funding: ')
    add_body_en(doc, 'MIMIC-IV v3.1 and eICU-CRD v2.0 are accessible via PhysioNet. Reproducible analysis code, model parameters, and aggregate tables are provided in the companion open-source repository.', bold_prefix='Availability of data and code: ')
    add_body_en(doc, '[Author contributions to be completed by the authors].', bold_prefix='Author contributions: ')

    # ---------------- REFERENCES (30 Core ICM Format) ----------------
    doc.add_page_break()
    add_heading_en(doc, 'References', level=1)
    for ref in REFERENCES_ICM_30:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2.5)
        p.paragraph_format.left_indent = Inches(0.28)
        p.paragraph_format.first_line_indent = Inches(-0.28)
        r = p.add_run(ref)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(9.5)
        r.font.color.rgb = DARK

    # ---------------- MAIN TABLE 1 (1 of 5 Main Display Items) ----------------
    doc.add_page_break()
    add_heading_en(doc, 'Table 1 Baseline physiological profiles, independent external validators, and clinical outcomes across the four dynamic volume subtypes in MIMIC-IV derivation (N = 50,255) and eICU-CRD zero-refit external validation (N = 95,412)', level=2)
    t1_headers = ['Cohort & Subtype', 'N (%)', 'CVP (mmHg)', 'NP (pg/mL)*', 'MAP (mmHg)', 'Lactate (mmol/L)', 'Creatinine (mg/dL)', '24-h Net Bal (mL/kg)', 'External Validator†', 'Mortality (%)‡']
    t1_rows = []
    for r in m['table1_mimic']:
        t1_rows.append([
            f"MIMIC {r['Subtype']}", f"{r['N']:,} ({r['Pct']:.1f}%)", r['CVP_med_IQR'].split(' ')[0],
            r['NTproBNP_med_IQR'].split(' ')[0], r['MAP_med_IQR'].split(' ')[0], r['Lactate_med_IQR'].split(' ')[0],
            r['Creat_med_IQR'].split(' ')[0], r['FB_mlkg_med_IQR'].split(' ')[0],
            f"Edema {r['CXR_Edema_pct']:.1f}% / AKI {r['AKI_7d_pct']:.1f}%", f"{r['Death_28d_pct']:.1f}%"
        ])
    for r in m['table2_eicu']:
        t1_rows.append([
            f"eICU {r['Subtype']}", f"{r['N']:,} ({r['Pct']:.1f}%)", r['CVP_med_IQR'].split(' ')[0],
            r['BNP_med_IQR'].split(' ')[0], r['MAP_med_IQR'].split(' ')[0], r['Lactate_med_IQR'].split(' ')[0],
            r['Creat_med_IQR'].split(' ')[0], r['FB_mlkg_med_IQR'].split(' ')[0],
            f"APACHE {r['APACHE_IV_med_IQR'].split(' ')[0]} / P/F {r['PF_ratio_med_IQR'].split(' ')[0]}", f"{r['Hosp_Death_pct']:.1f}%"
        ])
    tbl1 = doc.add_table(rows=1, cols=len(t1_headers))
    style_three_line_table(tbl1, t1_headers, t1_rows, font_size=8.0, zh=False)
    add_body_en(doc, 'Values are medians (full IQRs in Electronic Supplementary Material). *NP: NT-proBNP in MIMIC-IV; BNP in eICU-CRD. †External validators excluded from clustering: Day-1 radiographic pulmonary edema and 7-day KDIGO AKI in MIMIC-IV; APACHE IV score and PaO2/FiO2 ratio in eICU-CRD. ‡28-day mortality in MIMIC-IV; hospital mortality in eICU-CRD.', space_after=8, italic=True)

    # ---------------- MAIN FIGURES 1-4 (Items 2-5 of 5 Main Display Items) ----------------
    fig_specs = [
        ('Fig1_Subtype_Profiles_and_Validation.png',
         'Fig. 1 Latent phenotypic manifold, harmonized 10-indicator signatures, six-domain radar profiles, and external clinical validation of the four dynamic volume subtypes.',
         'a Two-dimensional PCA latent manifold (PC1 23.0%, PC2 17.1% variance explained) of MIMIC-IV derivation patients (N = 8,000 stratified sample) with 1.5-SD ellipses and centroids. b Standardized 10-indicator Z-score heatmap across S0–S3 in MIMIC-IV (N = 50,255) paired with zero-refit eICU-CRD external centroid cosine similarities (0.934–0.988 across 206 hospitals, N = 95,412). c Six-domain polar radar signature contrasting S3 Congested-Cardiorenal (crimson) against S0–S2. d Cleveland lollipop plot of independent external clinical validators excluded from clustering.'),
        ('Fig2_Dynamic_Sankey_and_Trajectories.png',
         'Fig. 2 Dynamic Day 1 to Day 2 subtype transitions, adjusted trajectory mortality, and incremental prognostic value in landmark-24 h cohorts.',
         'a, b Dual-database Day 1 (0–24 h) to Day 2 (24–48 h) alluvial diagrams in MIMIC-IV (N = 29,956) and eICU-CRD (N = 53,874), showing that 44.2% and 38.0% of Day-1 S3 patients resolve by Day 2. c Multivariable adjusted mortality odds ratios (95% CI) for trajectory phenotypes versus Persistently Non-Congested patients, with head-to-head Persistent versus Early-Resolved S3 comparisons (OR 2.21 and 1.57; P < 0.0001). d Stepwise incremental AUROC and Day-2 category-free NRI (+0.317 in MIMIC-IV; +0.244 in eICU-CRD).'),
        ('Fig3_DualScale_Fluid_HTE_and_NNT.png',
         'Fig. 3 Nonlinear fluid balance dose-response curves, causal overlap-weighted active decongestion benefit, and multi-threshold / Landmark-72 h sensitivity.',
         'a, b Adjusted nonlinear fluid balance dose-response curves (95% CI bands) from −2.5 to +4.0 L/day across S0–S3 in MIMIC-IV and eICU-CRD. c Causal propensity-score overlap-weighted absolute risk differences (OW ARD, exact covariate balance SMD = 0.000) and implied NNT for active decongestion (< −0.5 L/day), confirming a 2.39-fold larger benefit in MIMIC-IV S3 (NNT 8 vs 18) and 2.12-fold larger benefit in eICU-CRD S3 (NNT 26 vs 55). d Multi-threshold sensitivity across four negative-balance cutoffs (< 0.0 to < −1.5 L/day), Landmark-72 h immortal-time verification, and unconditioned furosemide neutrality.'),
        ('Fig4_Bolus_Subgroups_and_Robustness.png',
         'Fig. 4 Clean crystalloid bolus responsiveness across three definitions, 10-indicator LOFO ablation, 12-battery methodological sensitivity, and dual-database clinical subgroups.',
         'a Pre-bolus-MAP-adjusted odds ratios for clean crystalloid bolus responsiveness (N = 11,570) across three delta-MAP thresholds (>= 5 mmHg, >= 10%, >= 15%). b Leave-one-feature-out (LOFO) 10-indicator ablation confirming tightly bounded S3 mortality ORs (1.96–2.43) and ARI stability even upon omitting CVP or NT-proBNP. c Twelve-row methodological, alternative-endpoint, and exclusion sensitivity forest plot in MIMIC-IV. d Consistency of S3 versus S0 adjusted mortality across 20 clinical subgroups in MIMIC-IV and eICU-CRD (all P < 0.0001).'),
    ]
    for fname, ftitle, fcap in fig_specs:
        doc.add_page_break()
        add_heading_en(doc, ftitle, level=2)
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(FIG_DIR / fname), width=Inches(6.7))
        add_body_en(doc, fcap, space_after=6, italic=True)

    out_en = ICM_DIR / '01_Manuscript_Dynamic_Volume_Subtypes_ICM.docx'
    doc.save(out_en)
    return {
        'path': str(out_en),
        'abstract_words_with_labels': abs_word_count_with_labels,
        'abstract_words_body': abs_word_count_body,
        'main_text_words': main_word_count,
        'take_home_words': take_home_words,
        'tweet_chars': len(tweet_140),
        'refs': len(REFERENCES_ICM_30),
        'display_items': 5,
    }


# ==============================================================================
# 2. CHINESE ICM ORIGINAL PAPER (1:1 Formal Academic Translation, ZERO Colloquialisms)
# ==============================================================================
def build_icm_chinese_manuscript(m, s, metrics):
    doc = Document()
    set_doc_defaults_zh(doc)

    # ---------------- 标题页 ----------------
    p_cat = doc.add_paragraph()
    r_cat = p_cat.add_run('原创论著（ORIGINAL ARTICLE）  |  Intensive Care Medicine 格式中文版')
    set_run_font_zh(r_cat, size_pt=10, bold=True, color=NAVY)

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(8)
    rt = p_title.add_run('危重症患者动态容量亚表型与主动去充血治疗效应异质性：一项多中心验证研究')
    set_run_font_zh(rt, size_pt=15.5, bold=True, color=NAVY)

    add_body_zh(doc, '危重症动态容量亚表型与去充血异质性', bold_prefix='简短标题：')
    add_body_zh(doc, '[作者列表待通讯作者补充]', bold_prefix='作者：')
    add_body_zh(doc, '[重症医学科 / 所属机构待补充]', bold_prefix='单位：')
    add_body_zh(doc, '[姓名、通讯地址、电子邮箱、ORCID 待补充]', bold_prefix='通讯作者：')
    add_body_zh(doc, f"对应英文版字数与规范核验：摘要 {metrics['abstract_words_with_labels']} 词（严格 ≤ 250 词）；正文 {metrics['main_text_words']:,} 词（严格 ≤ 3,000 词）；正文展示项 5 项（1 张主表 + 4 幅多面板主图，严格 ≤ 5 项）；参考文献 30 篇；电子补充材料（ESM：补充方法、附图 E1–E4、附表 E1–E16）。", bold_prefix='ICM 规范指标：')
    add_body_zh(doc, '液体管理；静脉淤血；动态亚表型；治疗效应异质性；倾向评分重叠加权。', bold_prefix='关键词（5 个）：')

    add_heading_zh(doc, '核心启示（Take-home message）', level=2)
    add_body_zh(doc, '基于 145,667 例危重症成人患者构建并多中心外部验证的精确边缘化混合模型，可在无需普遍有创监测的前提下直接利用常规电子病历数据识别四种可复现的动态容量亚型。淤血-心肾亚型（S3）在第 48 小时的持续状态主导死亡风险，且实现主动去充血（< −0.5 L/day）在 S3 中带来超过两倍的因果绝对生存获益，为未来去复苏临床试验提供了可直接落地的表型富集框架。', space_after=6)

    add_heading_zh(doc, '140 字符简讯（Tweet）', level=2)
    add_body_zh(doc, '覆盖 145,667 例 ICU 患者的缺失容忍容量亚型研究：第 2 天持续淤血主导死亡结局，S3 亚型自主动去充血获得的因果绝对生存获益达两倍以上。', space_after=6, italic=True)

    doc.add_page_break()

    # ---------------- 结构化摘要（严格对应 ICM 四段式：目的、方法、结果、结论） ----------------
    add_heading_zh(doc, '摘要', level=1)
    add_body_zh(doc, '危重症领域非分层液体策略随机对照试验多呈中性结果，其部分原因在于中心静脉压（CVP）与利钠肽的选择性监测阻碍了床旁容量表型分型。本研究旨在构建并外部验证缺失容忍动态容量亚型，评估第 2 天表型演变、晶体推注反应性及因果液体治疗异质性。', bold_prefix='目的（Purpose）：')
    add_body_zh(doc, '纳入 MIMIC-IV v3.1（构建队列，N = 50,255）及 eICU-CRD v2.0（美国 206 家医院外部验证队列，N = 95,412）共计 145,667 例首次入 ICU 成人患者（住院时间 ≥ 24 h，排除终末期肾病）。基于 10 项标准化容量指标，采用精确边缘化对角期望最大化高斯混合模型在无需数据填补的条件下完成聚类，并将固定参数零重拟合外推至 eICU-CRD 以及 Landmark-24 h 队列（N = 29,956；N = 53,874）的第 2 天（24–48 h）特征。系统评估增量预后价值、清洁晶体推注反应性（N = 11,570），以及基于比值比（OR）、边缘标准化与倾向评分重叠加权（OW）绝对风险差（ARD）的双尺度液体治疗异质性。', bold_prefix='方法（Methods）：')
    add_body_zh(doc, '4 亚型模型表现最优（自助法 ARI 0.732）：S0 正常容量/代偿型（31.0%）、S1 高排/去淤血型（13.3%）、S2 血管舒张/血液稀释型（33.2%）及 S3 淤血-心肾型（22.6%），在 eICU-CRD 零重拟合验证中高度复现（质心余弦相似度 0.934–0.988）。S3 具有最高的肺水肿发生率（41.2%）、重度 AKI 风险（OR 5.79）、7 天 RRT 风险（OR 13.36）与死亡率（MIMIC-IV 28 天：27.5% vs 7.4%，OR 2.24 [2.05–2.44]；eICU-CRD 院内：17.9% vs 4.2%，OR 1.83 [1.63–2.04]）。至第 2 天，38.0%–44.2% 的 S3 患者发生缓解；与早期缓解型 S3 相比，持续型 S3 死亡风险显著升高（OR 2.21 与 1.57；均 P < 0.0001）。S2（OR 0.63）与 S3（OR 0.72）的晶体推注反应性显著钝化。实现主动去充血（< −0.5 L/day）在 S3 中产生 2.1–2.4 倍更大的因果 OW 绝对生存获益（协变量精确平衡 SMD = 0.000；MIMIC-IV ARD −13.22% [NNT 8] vs −5.53% [NNT 18]；eICU-CRD −3.83% vs −1.81%）。', bold_prefix='结果（Results）：')
    add_body_zh(doc, '缺失容忍动态容量亚型分型无需普遍有创监测即可稳定识别可复现表型；第 2 天表型持续状态主导死亡风险，且 S3 亚型自主动去充血获得的因果绝对生存获益达两倍以上。', bold_prefix='结论（Conclusion）：')

    # ---------------- 引言 ----------------
    add_heading_zh(doc, '引言', level=1)
    add_body_zh(doc, '静脉液体治疗是重症医学领域应用最为广泛的干预措施之一，但其治疗窗相对狭窄。近二十年的观察性队列研究一致表明，累积正液体平衡与急性肾损伤（AKI）、机械通气时间延长及超额死亡密切相关[1–5]。然而，尽管该流行病学关联高度一致，比较感染性休克中统一非分层限制性与标准或开放性液体方案的多中心随机对照试验（RCT）——包括 CLASSIC 与 CLOVERS 试验——均未显示总体死亡率降低[6, 7]；急性肺损伤保守液体管理试验（FACTT）虽增加了无呼吸机天数，但未降低 60 天死亡率[1]。同样，系统评价与 RADAR-2 先导试验证实主动去复苏能够降低累积液体平衡，但也凸显了临床尚未解决的核心问题，即如何精准识别能够从主动液体清除中获得实质性生存获益的危重症人群[8–11]。')
    add_body_zh(doc, '非分层液体临床试验呈中性结果的主要原因在于危重症群体存在显著的生理异质性。传统血流动力学理论侧重于液体反应性——即增加前负荷后每搏输出量是否随之提升——并证实静态中心静脉压（CVP）对液体反应性的预测效能有限[12–14]。近年来，液体耐受与全身静脉淤血理念进一步指出，即使患者仍保留前负荷反应性，静脉充盈压升高依然会损害肾脏与内脏灌注并诱发器官功能障碍[15–20]。床旁多普勒超声评分体系如静脉过负荷超声评分（VExUS）可在床旁定量评估全身静脉淤血[16–18]，但结构化超声参数在常规电子病历（EHR）中记录率极低，限制了其在人群尺度表型分型与试验预测性富集中的推广应用。')
    add_body_zh(doc, '无监督亚表型分型已在急性呼吸窘迫综合征（ARDS）与脓毒症中识别出具有治疗效应异质性（HTE）的可复现临床亚表型[21–23]，包括 FACTT 试验中对随机液体管理策略的差异化死亡反应[21]。然而，将传统聚类算法应用于常规 ICU 容量指标面临两项主要方法学障碍：（1）专科淤血标志物存在显著的选择性非随机缺失（CVP 仅在 17%–26% 的 ICU 住院中记录，利钠肽仅在 5%–14% 中记录），致使完全病例剔除法排除了四分之三以上的危重症患者，而常规数据填补易扭曲未观测区间的极值分布；（2）静态单时间点聚类忽略了患者自复苏期（第 1 天）向稳定与清除期（第 2 天）的动态生理演进[10, 23]。此外，正如《预测性治疗效应异质性方法声明》（PATH Statement）[24]所指出，仅在乘性比值比（OR）尺度评估 HTE 可能掩盖高危淤血患者在绝对风险降低方面的临床决定性差异。')
    add_body_zh(doc, '为克服上述方法学局限，本研究基于 MIMIC-IV 与多中心 eICU 协作研究数据库（eICU-CRD）共计 145,667 例危重症成人患者，构建并外部验证了基于精确边缘化期望最大化高斯混合模型（EM-GMM）的缺失容忍动态容量亚型框架，并检验四项预设假设：（1）缺失容忍分型可在不重新拟合模型且不受信息性缺失干扰的条件下跨机构复现容量表型；（2）第 1 天至第 2 天表型演变较基线病情严重度提供显著增量预后价值；（3）不同亚型对清洁晶体液推注呈现差异化血流动力学反应性；（4）主动去充血在淤血-心肾亚型中产生显著更大的因果绝对生存获益。')

    # ---------------- 方法 ----------------
    add_heading_zh(doc, '方法', level=1)
    add_heading_zh(doc, '研究设计、数据来源与纳入标准', level=2)
    add_body_zh(doc, '本研究为回顾性双数据库队列研究，严格依据 TRIPOD+AI 声明[28]及 STROBE 规范撰写报告。模型构建基于美国贝斯以色列女执事医疗中心的 MIMIC-IV v3.1 数据库[25]，外部验证基于覆盖美国 208 家医院的多中心 eICU-CRD v2.0 数据库[26]。两项数据库均已完成去标识化处理并获宿主机构伦理审查及患者知情同意豁免，全部研究分析均符合 PhysioNet 认证数据使用协议。')
    add_body_zh(doc, '纳入标准为首次入 ICU 的成人患者（年龄 ≥ 18 岁）且 ICU 住院时间 ≥ 24 h。排除入 ICU 前已确诊终末期肾病（ESRD）或长期维持性透析者，并排除 eICU-CRD 中第 1 天观测容量指标不足 3 项的记录（最终构建队列 N = 50,255；外部验证队列涵盖 206 家医院，N = 95,412；总计 N = 145,667）。针对第 1 天至第 2 天动态演变及 24 h 后液体 HTE 分析，界定 Landmark-24 h 队列为入 ICU 后存活且在院 ≥ 48 h 且具备 ≥ 2 项第 2 天观测指标的患者（MIMIC-IV N = 29,956；eICU-CRD N = 53,874）。')

    add_heading_zh(doc, '变量标准化与精确边缘化 EM-GMM', level=2)
    add_body_zh(doc, '分别提取第 1 天（0–24 h）与第 2 天（24–48 h）覆盖五大病理生理维度的 10 项常规临床指标：中心静脉充盈压（中位 CVP，mmHg）、心房牵张标志物（MIMIC-IV 为 NT-proBNP，eICU-CRD 为 BNP，经数据库特异性 log1p Z 标准化对齐）、全身灌注压（中位 MAP，mmHg）、组织低灌注（最高乳酸，mmol/L）、肾脏滤过与淤血（最高血肌酐，mg/dL；BUN/肌酐比值）、血液稀释与毛细血管渗漏（最低血细胞比容，%；最低血清白蛋白，g/dL）以及肾脏排泄与容量负荷（24 h 尿量/总出量，mL/kg/h；24 h 净液体平衡，mL/kg）。右偏态标志物经 log1p 变换并在第 0.5 与 99.5 百分位缩尾，随后依据 MIMIC-IV 第 1 天参数进行 Z 标准化；eICU-CRD 与第 2 天特征严格沿用固定构建集缩放参数实施零重拟合投影。')
    add_body_zh(doc, '为在临床异质性缺失条件下直接完成聚类而不进行完全病例剔除或填补，本研究构建了精确边缘化对角 EM-GMM[27]（数学推导详见电子补充材料 [ESM] 补充方法）。在 E 步中，针对每位患者在对角协方差假设下解析积分消去未观测维度，仅于已观测指标子集上计算各组分对数边缘似然；在 M 步中，各特征的组分均值与方差仅基于观测到该特征的患者按后验归属概率加权更新。在 MIMIC-IV 中采用多次随机初始化拟合 K = 2 至 6 候选模型，综合贝叶斯信息准则（BIC）拐点、标准化分类熵、平均最大后验概率、最小亚型占比（≥ 10%）及 5×80% 子抽样自助法调整兰德指数（ARI）选定最优 K。将固定 MIMIC-IV 参数零重拟合外推至 eICU-CRD，并以平均最大后验概率及 10 维质心余弦相似度评价外部结构可迁移性。')

    add_heading_zh(doc, '临床结局、动态轨迹、液体 HTE 与敏感性分析体系', level=2)
    add_body_zh(doc, '主要结局为 MIMIC-IV 28 天死亡率与 eICU-CRD 院内死亡率。独立于聚类之外的外部验证指标包括：MIMIC-IV 经结构化放射报告解析提取的第 1 天胸片肺水肿（N = 36,133）、7 天 KDIGO AKI（总体及 2–3 期重度 AKI）、7 天肾脏替代治疗（RRT）、肺动脉舒张压（PADP）、PaO2/FiO2 氧合指数、APACHE IV 评分以及 ICU 住院 ≥ 7 天。')
    add_body_zh(doc, '在 Landmark-24 h 队列中，将患者划分为四种第 1 天至第 2 天轨迹表型：持续非淤血型（non-S3 → non-S3，参照组）、早期缓解型 S3（S3 → non-S3）、新发 S3 型（non-S3 → S3）与持续 S3 型（S3 → S3）。多因素 Logistic 回归校正年龄、性别、ICU 类型、脓毒症及基线病情严重度/合并症（eICU-CRD 校正 APACHE IV；MIMIC-IV 校正心力衰竭、慢性肾脏病 [CKD]、升压药与有创机械通气），eICU-CRD 采用医院聚类稳健标准误。通过 AUROC、Brier 评分与无分类净重分类改善指数（NRI）评价增量预后效能。')
    add_body_zh(doc, '依据 PATH 推荐规范[24]，通过“亚型 × 暴露”交互项评估三种 24 h 后液体暴露的 HTE：（1）连续净液体平衡（MIMIC-IV 24–72 h 每增加 +1 L/day；eICU-CRD 24–48 h 每增加 +1 L，并构建 −2.5 至 +4.0 L/day 限制性立方样条曲线）；（2）主动去充血（< −0.5 L/day）；（3）未以负平衡为条件的袢利尿剂暴露（24–48 h 呋塞米）。同时报告乘性 OR（及相对 S0 的比值比之比 ROR）、边缘标准化绝对风险差（ARD）与推算需治数（NNT = 100 / |ARD|），以及因果倾向评分重叠加权（OW）ARD[29]。在 MIMIC-IV 中筛选无前后 ±1 h 升压药启动或加量的首次清洁等渗晶体推注（250–1000 mL，N = 11,570），校正推注前 MAP 与基线协变量后评估推注后 1 h 内 ΔMAP ≥ 10% 的反应概率。')
    add_body_zh(doc, '本研究预设并执行了 10 项敏感性分析以全面检验稳健性（ESM 附图 E3–E4、附表 E9–E16）：（1）后验归属置信度阈值分层（P_max ≥ 0.70、0.80、0.90）；（2）替代聚类算法与模型设定（中位数填补 k-means、≥ 8 项观测指标子集、K = 3 与 K = 5）；（3）替代器官结局与人群排除（院内死亡、2–3 期重度 AKI、7 天 RRT、ICU 住院 ≥ 7 天、排除基线 CKD、排除心脏/CVICU）；（4）10 指标逐一剔除消融（LOFO）；（5）四个负平衡阈值（< 0.0 至 < −1.5 L/day）；（6）各亚型内倾向评分 OW 以实现精确协变量平衡（标准化均数差 SMD = 0.000）[29]；（7）Landmark-72 h 存活者限定以排除永生时间偏倚；（8）跨 11 类 ICU 专科单元可迁移性；（9）VanderWeele 与 Ding E-value[30]；（10）三种晶体推注反应定义（ΔMAP ≥ 5 mmHg、≥ 10%、≥ 15%）。')

    # ---------------- 结果 ----------------
    add_heading_zh(doc, '结果', level=1)
    add_heading_zh(doc, '队列特征、最优模型与零重拟合外部验证', level=2)
    add_body_zh(doc, '共分析 145,667 例危重症成人患者：MIMIC-IV 50,255 例，eICU-CRD 206 家美国医院 95,412 例。双库核心参数覆盖率达 85%–99%（MAP 99.5%/98.5%、肌酐 99.7%/97.5%、血细胞比容 98.7%/97.5%、尿量 93.6%/85.8%、24 h 净平衡 93.5%/84.7%），而专科淤血指标呈选择性采集（CVP 25.6% vs 16.9%；NT-proBNP/BNP 5.4% vs 14.2%；白蛋白 35.7% vs 68.4%；乳酸 65.8% vs 38.5%）。在 MIMIC-IV 中评估 K = 2 至 6（ESM 附图 E1、附表 E2），K = 4 为最优解（BIC 959,881.1；标准化熵 0.638；平均最大后验概率 0.800；最小亚型占比 13.3%），且 5×80% 自助法稳定性最高（ARI = 0.732，高于 K = 3 的 0.686 与 K = 5 的 0.610）。')
    add_body_zh(doc, '四种亚型在二维 PCA 潜空间中分离清晰（PC1 23.0%、PC2 17.1%；图 1a），并在 eICU-CRD 零重拟合验证中保持高度结构一致（平均后验概率 0.798；质心余弦相似度分别为 S0 0.982、S1 0.988、S2 0.974、S3 0.934；表 1、图 1b–d）：S0 正常容量/代偿型（MIMIC-IV 31.0%、eICU-CRD 33.7%；MAP 85–88 mmHg、肌酐 0.9 mg/dL，死亡率最低，分别为 7.4% 与 4.2%）；S1 高排/去淤血型（13.3% 与 10.6%；高排尿量、24 h 负平衡 −26.3 与 −49.4 mL/kg、CVP 8–9 mmHg，死亡率 8.0% 与 5.9%）；S2 血管舒张/血液稀释型（33.2% 与 32.6%；MAP 72–73 mmHg、升压药 45.3%、血细胞比容 30.2%–31.2%、白蛋白 2.8–3.0 g/dL，死亡率 11.1% 与 9.3%）；以及 S3 淤血-心肾/低灌注型（22.6% 与 23.0%；最高 CVP 12.0 mmHg、NT-proBNP 7,057 pg/mL、BNP 1,080 pg/mL、乳酸 2.5–2.7 mmol/L、肌酐 1.7–2.4 mg/dL、24 h 正平衡 +26.1 与 +29.3 mL/kg）。在独立外部验证指标上，S3 具有最高的胸片肺水肿发生率（41.2% vs S0 23.5%）、7 天 KDIGO AKI（59.1% vs 21.1%；2–3 期重度 AKI OR 5.79 [5.15–6.52]）、7 天 RRT（8.5% vs 0.2%；OR 13.36 [9.31–19.18]）、最低 PaO2/FiO2（150.0 vs 187.5 mmHg）、最高 APACHE IV（69 vs 43）以及最高死亡率（MIMIC-IV 28 天：27.5%，调整 OR 2.24 [95% CI 2.05–2.44]；eICU-CRD 院内：17.9%，医院聚类 OR 1.83 [1.63–2.04]；表 1、图 1d）。')

    add_heading_zh(doc, '第 1 天至第 2 天动态演变与增量预后价值', level=2)
    add_body_zh(doc, '在 Landmark-24 h 队列（MIMIC-IV N = 29,956；eICU-CRD N = 53,874）中，亚型归属在第 1 天与第 2 天间呈显著动态转换（图 2a–b；4×4 转移矩阵见 ESM 附图 E2、附表 E4）。在第 1 天归属 S3 的患者中，MIMIC-IV 有 44.2%（3,577/8,090）、eICU-CRD 有 38.0%（5,495/14,453）在第 2 天缓解至非 S3 亚型，而 55.8% 与 62.0% 呈持续状态。')
    add_body_zh(doc, '演变轨迹对生存结局具有显著区分能力（图 2c–d、ESM 附表 E1）。以持续非淤血型为参照（MIMIC-IV 10.7%；eICU-CRD 8.6%），早期缓解型 S3 在 MIMIC-IV 中仅呈轻度风险升高（18.8%，OR 1.19 [1.07–1.32]，P = 0.0015），在 eICU-CRD 中回归至基线水平（13.8%，OR 1.04 [0.94–1.15]，P = 0.42）。相反，新发 S3 型（MIMIC-IV 25.8%，OR 2.55 [2.24–2.92]；eICU-CRD 17.4%，OR 1.65 [1.45–1.89]）及持续 S3 型（MIMIC-IV 34.5%，OR 2.63 [2.39–2.90]；eICU-CRD 21.6%，OR 1.64 [1.50–1.79]）死亡风险显著升高（均 P < 0.0001）。在头对头比较中，持续 S3 较早期缓解型 S3 死亡比值比升高至 2.21 倍（MIMIC-IV 95% CI 1.97–2.49，E-value 2.34）与 1.57 倍（eICU-CRD 1.43–1.73，E-value 1.82；均 P < 0.0001）。依次纳入第 1 天与第 2 天亚型后，模型区分度与重分类效能稳步提升（MIMIC-IV AUROC 0.7588 → 0.7636 → 0.7734，第 2 天 NRI +0.317；eICU-CRD AUROC 0.7605 → 0.7641 → 0.7676，第 2 天 NRI +0.244；图 2d）。')

    add_heading_zh(doc, '双尺度液体 HTE、因果重叠加权与晶体推注反应性', level=2)
    add_body_zh(doc, '连续液体平衡在各亚型中均呈陡峭且单调递增的死亡风险曲线（图 3a–b）：MIMIC-IV S3 调整后 28 天死亡率由 −2.5 L/day 时的 16.68% 升至 0.0 L/day 时的 25.85% 及 +4.0 L/day 时的 43.06%（S0：4.84% → 10.28% → 34.28%）；eICU-CRD S3 院内死亡率由 0.0 L/day 时的 18.57% 降至 −2.5 L/day 时的 13.76%。增量正液体平衡（+1 L/day）在各亚型中均普遍增加死亡风险（ESM 附表 E1）。')
    add_body_zh(doc, '针对主动去充血（< −0.5 L/day），S0 与 S3 的乘性 OR 高度接近（MIMIC-IV 0.452 vs 0.461，ROR 1.020，P = 0.843；eICU-CRD 0.723 vs 0.714，ROR 0.987，P = 0.907），但边缘标准化分析显示 S3 的绝对生存获益为 S0 的 2.06–2.21 倍（MIMIC-IV ARD −12.94% [NNT 8] vs −6.28% [NNT 16]；eICU-CRD −4.06% vs −1.84%）。各亚型内倾向评分重叠加权在 MIMIC-IV 10 项与 eICU-CRD 7 项协变量上均实现精确平衡（加权后所有 SMD = 0.000；ESM 附图 E3b–c、附表 E13），并证实 MIMIC-IV S3 的因果绝对生存获益为 S0 的 2.39 倍（OW ARD −13.22% [−15.24% 至 −11.20%]，OW OR 0.488 [0.434–0.548]，NNT 8 vs S0 −5.53% [−6.76% 至 −4.30%]，NNT 18；E-value 2.31），eICU-CRD S3 为 S0 的 2.12 倍（OW ARD −3.83% [−6.06% 至 −1.60%]，NNT 26 vs S0 −1.81% [−3.09% 至 −0.54%]，NNT 55；E-value 1.65；图 3c）。S3 的超额绝对获益在四个负平衡阈值（< 0.0 至 < −1.5 L/day；图 3d）及 Landmark-72 h 存活者分析（MIMIC-IV S3 ARD −11.04% vs S0 −5.21%；eICU-CRD −3.82% vs −2.12%）中保持稳健。未以负平衡为条件的呋塞米暴露（24–48 h）在双库均呈中性（MIMIC-IV S3 OR 1.000 [0.875–1.143]；eICU-CRD S3 OR 0.932 [0.753–1.154]）。')
    add_body_zh(doc, '在 MIMIC-IV 11,570 例无同期升压药加量的清洁等渗晶体推注事件中，校正推注前 MAP 后，S2 与 S3 在全部三种反应性定义下均呈现一致的反应钝化（图 4a、ESM 附表 E16）：ΔMAP ≥ 10%（S2 OR 0.630 [0.560–0.708]；S3 OR 0.723 [0.633–0.827]）、≥ 5 mmHg（S2 0.648；S3 0.745）及 ≥ 15%（S2 0.569；S3 0.689；均 P < 0.0001）。')

    add_heading_zh(doc, '10 大维度敏感性与跨单元可迁移性审计', level=2)
    add_body_zh(doc, '全部 10 项敏感性分析均一致支持主要结论（图 4b–d、ESM 附图 E3–E4、附表 E3 及 E9–E15）：（1）在无 CVP 监测患者中仍保留陡峭的 S3 相对 S0 死亡梯度（MIMIC-IV 27.5% vs 8.2%；eICU-CRD 15.3% vs 3.9%），且校正观测指标数与 CVP 可及性后 OR 偏移 < 1.6%（MIMIC-IV 2.238 → 2.274；eICU-CRD 1.825 → 1.839）；（2）在 10 指标 LOFO 消融中，剔除 CVP（OR 2.275）或 NT-proBNP（OR 2.274）不影响 S3 风险估计，全部单特征剔除后 S3 OR 紧缩于 1.964–2.430（图 4b）；（3）提高后验概率阈值使 MIMIC-IV S3 风险单调增强（全队列 2.238 → P_max ≥ 0.70：2.460 → ≥ 0.80：2.481 → ≥ 0.90：2.664；eICU-CRD 1.825 → 1.916）；（4）中位数填补 k-means（OR 2.293）、≥ 8 项指标子集（3.337）、K = 3（2.259）、K = 5（2.571）、院内死亡（2.111）、Landmark-72 h 存活者（1.677）、排除基线 CKD（2.429）及排除心脏/CVICU（1.978）均一致验证 S3 超额死亡风险（图 4c）；（5）跨 ICU 单元可迁移性分析显示 11 类 ICU 单元中有 10 类显著复现 S3 风险升高（MIMIC-IV OR 1.49–6.22；eICU-CRD OR 1.81–2.38；神经 ICU 1.15 [0.90–1.46]；ESM 附图 E4）；（6）双库全部 20 个临床亚组中 S3 均显著预测更高死亡率（均 P < 0.0001；图 4d）。E-value 范围为 1.65–2.36（CI 下限 1.45–2.22）。')

    # ---------------- 讨论 ----------------
    add_heading_zh(doc, '讨论', level=1)
    add_body_zh(doc, '在涵盖 207 家 ICU 共计 145,667 例危重症成人患者的双数据库研究中，精确边缘化 EM-GMM 直接利用常规 EHR 数据稳定识别出四种可复现、缺失容忍的动态容量亚型，既不依赖普遍有创监测，亦避免了完全病例剔除与数据填补偏倚。三项主要发现对重症临床决策及未来临床试验设计具有直接转化意义。')
    add_body_zh(doc, '首先，本研究弥合了床旁淤血超声评估（如 VExUS）[16–18]与大规模 EHR 表型分型之间的鸿沟。尽管多普勒超声能够直观反映全身静脉淤血，但结构化超声数据在多中心 EHR 中记录稀缺。通过对五大生理维度的未观测变量实施解析边缘化[27]，本模型在 206 家外部医院以超过 93% 的质心余弦相似度复现 S3 淤血-心肾亚型，且在超过 75% 未置入中心静脉导管的患者中同样保持稳健。尤为重要的是，S3 与多项独立心肾淤血生物学验证指标（胸片肺水肿 41.2%、2–3 期重度 AKI OR 5.79、7 天 RRT OR 13.36、PADP 升高及氧合受损）高度一致[19, 20]，且在 LOFO 消融中不依赖任何单一标志物。')
    add_body_zh(doc, '其次，Landmark-24 h 动态建模证实第 1 天容量表型具有可塑性，而第 2 天再评估为决定预后的关键时间节点。38%–44% 的第 1 天 S3 患者在 48 h 内脱离淤血状态，其校正死亡风险在 eICU-CRD 中回归基线（OR 1.04）、在 MIMIC-IV 中显著下降（OR 1.19），而持续或新发 S3 的死亡风险显著升高。该结果与脓毒症生命体征动态轨迹表型研究[23]相呼应，为四阶段 ROSE 液体管理框架[10]提供了大样本定量证据，明确了 24–48 h 作为由复苏期向主动降阶梯治疗转换的关键评估窗口。')
    add_body_zh(doc, '第三，双尺度与倾向评分重叠加权 HTE 分析阐明了观察性液体过负荷研究与中性非分层液体试验之间的表面矛盾[1, 6–9, 21, 24, 29]。仅在乘性 OR 尺度上，主动去充血（< −0.5 L/day）在各亚型间看似呈同质效应（ROR ≈ 1.0）；然而由于 S3 的基线死亡率达 S0 的三至四倍，在精确协变量平衡（SMD = 0.000）条件下，同等相对风险降幅在 S3 中转化为 2.1–2.4 倍更大的因果绝对生存获益（MIMIC-IV NNT 8 vs 18；eICU-CRD NNT 26 vs 55），且在 Landmark-72 h 存活者检验与四个负平衡阈值下均保持稳定。相反，未以负平衡为条件的袢利尿剂暴露在双库均呈中性关联，提示仅处方利尿剂而未能实现生理性负液体平衡并不能改善生存结局，可能反映利尿剂抵抗与指征混杂。结合 S2 与 S3 在三种 ΔMAP 阈值下均表现为晶体推注反应钝化的结果，上述发现阐明了统一非分层限制液体策略稀释获益的病理生理机制：S2 血管舒张型因血管麻痹对前负荷扩张反应欠佳（需更早滴定血管活性药物），而 S3 淤血型位于 Frank-Starling 曲线平台期，是规范化去复苏方案（在单药袢利尿剂反应不足时结合序贯联合利尿或超滤[9, 19]）最具绝对获益潜力的目标富集人群。')
    add_body_zh(doc, '本研究存在若干局限性。首先，尽管实施了精确倾向评分重叠加权（SMD = 0.000）、Landmark-72 h 存活者限定、1.65–2.36 的 E-value 检验[30]以及 206 家医院多中心验证，基于观察性数据的负液体平衡效应估计仍可能受残余未测量混杂影响。其次，MIMIC-IV 与 eICU-CRD 在利钠肽检测项目（NT-proBNP 与 BNP）、液体记录精细度及死亡终点定义（28 天与院内）方面存在差异，这解释了绝对风险幅度的不同，但进一步印证了方向与相对效应的跨中心一致性。第三，本研究缺乏前瞻性床旁超声心动图与 VExUS 多普勒血流指标，将 EHR 原生 S3 概率与床旁 VExUS 及肺超声联合开展前瞻性验证为后续研究的重要方向。')

    # ---------------- 结论 ----------------
    add_heading_zh(doc, '结论', level=1)
    add_body_zh(doc, '在覆盖两项独立 ICU 数据库共计 145,667 例危重症成人患者中，缺失容忍精确边缘化 EM-GMM 在无需完全病例剔除或填补扭曲的条件下稳定识别出四种可复现动态容量亚型。第 2 天表型持续状态主导死亡风险，血管舒张型（S2）与淤血-心肾型（S3）均表现为晶体推注反应钝化，且实现主动去充血（< −0.5 L/day）在 S3 中带来超过两倍的因果绝对生存获益，为个体化液体管理及未来去复苏试验提供了可直接部署的 EHR 原生富集框架。')

    # ---------------- 声明 ----------------
    add_heading_zh(doc, '声明', level=1)
    add_body_zh(doc, 'MIMIC-IV v3.1 与 eICU-CRD v2.0 均为托管于 PhysioNet 的公开去标识化重症数据库，相关宿主机构已豁免伦理审批及知情同意；全部分析遵循 PhysioNet 认证数据使用协议。', bold_prefix='伦理审批与知情同意：')
    add_body_zh(doc, '所有作者声明无利益冲突。', bold_prefix='利益冲突：')
    add_body_zh(doc, '[基金资助信息待作者补充]。', bold_prefix='基金资助：')
    add_body_zh(doc, 'MIMIC-IV v3.1 与 eICU-CRD v2.0 可经 PhysioNet 认证申请获取；全部可复现分析代码、模型参数与汇总统计表已提供于配套开源仓库。', bold_prefix='数据与代码可用性：')
    add_body_zh(doc, '[作者具体贡献待作者补充]。', bold_prefix='作者贡献：')

    # ---------------- 参考文献（30 篇 ICM 格式） ----------------
    doc.add_page_break()
    add_heading_zh(doc, '参考文献（30 篇，ICM 格式）', level=1)
    for ref in REFERENCES_ICM_30:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2.5)
        p.paragraph_format.left_indent = Inches(0.28)
        p.paragraph_format.first_line_indent = Inches(-0.28)
        r = p.add_run(ref)
        set_run_font_zh(r, size_pt=9.0, color=DARK)

    # ---------------- 表 1（5 项正文展示项之一） ----------------
    doc.add_page_break()
    add_heading_zh(doc, '表 1 MIMIC-IV 构建队列（N = 50,255）与 eICU-CRD 零重拟合外部验证队列（N = 95,412）四大动态容量亚型基线生理特征、独立外部验证指标与临床结局', level=2)
    t1_headers = ['队列与亚型', '例数 (%)', 'CVP (mmHg)', '利钠肽 (pg/mL)*', 'MAP (mmHg)', '乳酸 (mmol/L)', '肌酐 (mg/dL)', '24h净平衡 (mL/kg)', '独立外部验证指标†', '死亡率 (%)‡']
    sub_zh = {
        'S0: Normovolemic/Compensated': 'S0 正常容量/代偿型',
        'S1: High-Output/Decongesting': 'S1 高排/去淤血型',
        'S2: Vasodilated/Hemodiluted': 'S2 血管舒张/稀释型',
        'S3: Congested-Cardiorenal/Hypoperfused': 'S3 淤血-心肾/低灌注型',
    }
    t1_rows = []
    for r in m['table1_mimic']:
        t1_rows.append([
            f"MIMIC {sub_zh.get(r['Subtype'], r['Subtype'])}", f"{r['N']:,} ({r['Pct']:.1f}%)", r['CVP_med_IQR'].split(' ')[0],
            r['NTproBNP_med_IQR'].split(' ')[0], r['MAP_med_IQR'].split(' ')[0], r['Lactate_med_IQR'].split(' ')[0],
            r['Creat_med_IQR'].split(' ')[0], r['FB_mlkg_med_IQR'].split(' ')[0],
            f"肺水肿 {r['CXR_Edema_pct']:.1f}% / AKI {r['AKI_7d_pct']:.1f}%", f"{r['Death_28d_pct']:.1f}%"
        ])
    for r in m['table2_eicu']:
        t1_rows.append([
            f"eICU {sub_zh.get(r['Subtype'], r['Subtype'])}", f"{r['N']:,} ({r['Pct']:.1f}%)", r['CVP_med_IQR'].split(' ')[0],
            r['BNP_med_IQR'].split(' ')[0], r['MAP_med_IQR'].split(' ')[0], r['Lactate_med_IQR'].split(' ')[0],
            r['Creat_med_IQR'].split(' ')[0], r['FB_mlkg_med_IQR'].split(' ')[0],
            f"APACHE {r['APACHE_IV_med_IQR'].split(' ')[0]} / P/F {r['PF_ratio_med_IQR'].split(' ')[0]}", f"{r['Hosp_Death_pct']:.1f}%"
        ])
    tbl1 = doc.add_table(rows=1, cols=len(t1_headers))
    style_three_line_table(tbl1, t1_headers, t1_rows, font_size=7.8, zh=True)
    add_body_zh(doc, '表中数值为中位数（完整四分位距见电子补充材料）。*利钠肽：MIMIC-IV 为 NT-proBNP，eICU-CRD 为 BNP。†独立于聚类之外的外部验证指标：MIMIC-IV 为第 1 天胸片肺水肿与 7 天 KDIGO AKI；eICU-CRD 为 APACHE IV 评分与 PaO2/FiO2 氧合指数。‡MIMIC-IV 为 28 天死亡率，eICU-CRD 为院内死亡率。', space_after=8, italic=True)

    # ---------------- 图 1–4（5 项正文展示项之二至五） ----------------
    fig_specs_zh = [
        ('Fig1_Subtype_Profiles_and_Validation.png',
         '图 1 四大动态容量亚型的潜空间流形、10 指标标准化特征谱、六维雷达图与外部临床验证。',
         'a MIMIC-IV 构建队列（N = 8,000 分层抽样）二维 PCA 潜空间分布（PC1 23.0%，PC2 17.1%）及 1.5-SD 置信椭圆与质心；b MIMIC-IV（N = 50,255）10 项指标 Z-score 热图及其在 eICU-CRD 206 家医院（N = 95,412）零重拟合投影的质心余弦相似度（0.934–0.988）；c 六维床旁极坐标雷达图，对比 S3 淤血-心肾型（深红）与 S0–S2；d 独立于聚类之外的外部临床验证指标 Cleveland 棒棒糖图。'),
        ('Fig2_Dynamic_Sankey_and_Trajectories.png',
         '图 2 Landmark-24 h 队列第 1 天至第 2 天动态表型演变、多因素调整轨迹死亡风险与增量预后价值。',
         'a、b MIMIC-IV（N = 29,956）与 eICU-CRD（N = 53,874）第 1 天（0–24 h）至第 2 天（24–48 h）亚型演变桑基图，显示 44.2% 与 38.0% 的第 1 天 S3 患者在第 2 天发生缓解；c 双库四种轨迹表型相对持续非淤血型的多因素调整死亡 OR（95% CI），并标注持续 S3 与早期缓解 S3 头对头比较（OR 2.21 与 1.57，均 P < 0.0001）；d 逐步纳入第 1 天与第 2 天亚型后的增量 AUROC 与第 2 天无分类 NRI（MIMIC-IV +0.317；eICU-CRD +0.244）。'),
        ('Fig3_DualScale_Fluid_HTE_and_NNT.png',
         '图 3 双库非线性液体平衡剂量-反应曲线、倾向评分重叠加权因果去充血获益及多阈值/Landmark-72 h 敏感性验证。',
         'a、b MIMIC-IV 与 eICU-CRD 中 S0–S3 在 −2.5 至 +4.0 L/day 液体平衡区间的调整后非线性剂量-反应曲线及 95% CI 带；c 主动去充血（< −0.5 L/day）的因果倾向评分重叠加权绝对风险差（OW ARD，精确协变量平衡 SMD = 0.000）与推算 NNT，证实 S3 获益达 S0 的 2.39 倍（MIMIC-IV NNT 8 vs 18）与 2.12 倍（eICU-CRD NNT 26 vs 55）；d 四个负平衡阈值（< 0.0 至 < −1.5 L/day）敏感性、Landmark-72 h 永生时间检验与呋塞米中性对照。'),
        ('Fig4_Bolus_Subgroups_and_Robustness.png',
         '图 4 三种定义的清洁晶体推注反应性、10 指标 LOFO 消融、12 项方法学敏感性森林图及双库临床亚组一致性。',
         'a MIMIC-IV 清洁晶体推注（N = 11,570）校正推注前 MAP 后在三种 ΔMAP 阈值（≥ 5 mmHg、≥ 10%、≥ 15%）下的反应性 OR；b 10 指标逐一剔除消融（LOFO）证实即使剔除 CVP 或 NT-proBNP，S3 死亡 OR 仍紧缩于 1.96–2.43 且 ARI 稳定；c 12 项方法学、替代器官结局与人群排除敏感性森林图；d MIMIC-IV 与 eICU-CRD 共 20 个临床亚组中 S3 相对 S0 调整死亡风险的一致性（均 P < 0.0001）。'),
    ]
    for fname, ftitle, fcap in fig_specs_zh:
        doc.add_page_break()
        add_heading_zh(doc, ftitle, level=2)
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(FIG_DIR / fname), width=Inches(6.7))
        add_body_zh(doc, fcap, space_after=6, italic=True)

    out_zh = ICM_DIR / '01_手稿中文版_动态容量亚型与液体治疗异质性_ICM.docx'
    doc.save(out_zh)
    return str(out_zh)


# ==============================================================================
# 3. ICM COVER LETTER
# ==============================================================================
def build_icm_cover_letter(metrics):
    doc = Document()
    set_doc_defaults_en(doc)
    add_body_en(doc, 'December 16, 2026', space_after=10)
    add_body_en(doc, 'Professor Samir Jaber\nEditor-in-Chief\nIntensive Care Medicine', space_after=10)
    add_body_en(doc, 'Dear Professor Jaber,', space_after=8)
    add_body_en(doc, 'We are pleased to submit our Original Article entitled "Dynamic volume subphenotypes and heterogeneity of response to active decongestion in critically ill patients: a multicenter validation study" for consideration for publication in Intensive Care Medicine.')
    add_body_en(doc, 'Recent landmark randomized trials of uniform non-stratified restrictive versus liberal fluid protocols in critical illness (CLASSIC, CLOVERS) have been neutral, while systematic reviews and the RADAR-2 trial in Intensive Care Medicine underscored the urgent need to identify which critically ill patients genuinely benefit from active deresuscitation. A critical translational barrier is that routine ICU congestion markers exhibit severe, selective missingness (central venous pressure is measured in only 17%–26% of ICU stays and natriuretic peptides in 5%–14%), causing complete-case clustering to discard over three-quarters of patients.')
    add_body_en(doc, 'Across 145,667 adult ICU admissions from MIMIC-IV v3.1 (derivation, N = 50,255) and eICU-CRD v2.0 (multicenter external validation across 206 US hospitals, N = 95,412), we introduce an exact marginalized expectation-maximization Gaussian mixture model (EM-GMM) that resolves four reproducible dynamic volume subtypes directly from routine electronic health records without imputation or universal invasive monitoring. Key findings include:')
    add_body_en(doc, '1. Zero-Refit Multicenter Reproducibility: The four subtypes replicate zero-refit across 206 external hospitals (centroid cosine similarity 0.934–0.988), remain invariant across 10-indicator leave-one-feature-out ablations (S3 OR 1.96–2.43 even upon omitting CVP or NT-proBNP), and converge with radiographic pulmonary edema (41.2%), severe KDIGO Stage 2–3 AKI (OR 5.79), and 7-day RRT (OR 13.36).', space_after=4)
    add_body_en(doc, '2. Day-2 Reassessment as the Decisive Prognostic Window: Nearly 38%–44% of Day-1 S3 Congested-Cardiorenal patients resolve by 48 h and return near baseline risk (eICU OR 1.04, P = 0.42), whereas Persistent S3 confers 1.57- to 2.21-fold higher mortality (both P < 0.0001; Day-2 incremental NRI +0.24 to +0.32).', space_after=4)
    add_body_en(doc, '3. Causal Overlap-Weighted Fluid Treatment Heterogeneity: Active decongestion (< −0.5 L/day) yields a 2.1- to 2.4-fold greater causal absolute survival benefit in S3 under exact covariate balance (all SMD = 0.000; MIMIC-IV OW ARD −13.22% [NNT 8] vs −5.53% [NNT 18]; eICU-CRD OW ARD −3.83% [NNT 26] vs −1.81% [NNT 55]), persisting across Landmark-72 h immortal-time checks and four negative-balance cutoffs, while unconditioned furosemide is neutral and crystalloid bolus responsiveness is blunted in S2 and S3 across three delta-MAP definitions.', space_after=8)
    add_body_en(doc, f"This manuscript strictly conforms to Intensive Care Medicine Original Article requirements: structured Purpose/Methods/Results/Conclusion abstract ({metrics['abstract_words_with_labels']} words, <= 250), concise main text ({metrics['main_text_words']:,} words, <= 3,000), 2-sentence Take-home message ({metrics['take_home_words']} words, <= 65), 5 keywords, 5 main display items (1 Table and 4 Multi-Panel Figures), 30 references in ICM format, and a comprehensive Electronic Supplementary Material (Supplementary Methods, Fig. E1–E4, Tables E1–E16). The work is original, has not been published previously, and is not under consideration elsewhere.")
    add_body_en(doc, 'Thank you for considering our manuscript for Intensive Care Medicine. We look forward to your editorial evaluation.')
    add_body_en(doc, 'Sincerely,\n\n[Corresponding Author Name, MD/PhD]\nOn behalf of all co-authors\n[Department of Critical Care Medicine]\n[Institution, City, Country]\n[Email Address]', space_after=4)

    out_cl = ICM_DIR / '02_Cover_Letter_ICM.docx'
    doc.save(out_cl)
    return str(out_cl)


# ==============================================================================
# 4. ICM ELECTRONIC SUPPLEMENTARY MATERIAL (ESM: Methods + Table E1 + Fig E1-E4 + Tables E2-E16)
# ==============================================================================
def build_icm_esm(m, s):
    doc = Document()
    set_doc_defaults_en(doc)
    add_heading_en(doc, 'Electronic Supplementary Material (ESM)', level=1)
    add_body_en(doc, 'Dynamic volume subphenotypes and heterogeneity of response to active decongestion in critically ill patients: a multicenter validation study (Submitted to Intensive Care Medicine)', italic=True)

    add_heading_en(doc, 'Supplementary Methods', level=2)
    add_body_en(doc, '1. Exact Marginalized Diagonal EM-GMM: Let x_i in R^D denote the D = 10 standardized physiological indicators for patient i, with observed index set O_i subseteq {1, ..., D}. Under a K-component diagonal Gaussian mixture model with mixing weights pi_k, component means mu_{k,j}, and component variances sigma^2_{k,j} (floored at 0.05 for numerical stability), the exact marginal log-likelihood integrates analytically over unobserved dimensions: log p(x_{i, O_i} | z_i = k) = -0.5 * sum_{j in O_i} [ log(2 * pi * sigma^2_{k,j}) + (x_{i,j} - mu_{k,j})^2 / sigma^2_{k,j} ]. Posterior responsibilities gamma_{i,k} are computed via log-sum-exp normalization, and M-step updates for (mu_{k,j}, sigma^2_{k,j}) use strictly patients observing feature j.')
    add_body_en(doc, '2. Propensity-Score Overlap Weighting (OW): Within each subtype, propensity scores e(X_i) = P(A_i = 1 | X_i) for achieving active decongestion (A_i = 1 if net fluid balance < -0.5 L/day) were estimated via multivariable logistic regression over baseline demographics, comorbidities, organ support, ICU type, and Day-1 severity (10 covariates in MIMIC-IV; 7 in eICU-CRD). Overlap weights w_i = 1 - e(X_i) for treated and w_i = e(X_i) for untreated patients target the equipoise population and guarantee exact covariate balance (SMD = 0.000) [Li et al., JASA 2018].')
    add_body_en(doc, '3. E-Value Confounding Sensitivity: Following VanderWeele and Ding [Ann Intern Med 2017], E-values were calculated on the square-root risk-ratio approximation for common outcomes (RR ~ sqrt(OR)) as E = RR* + sqrt(RR* * (RR* - 1)).')

    # Table E1 (Relocated former Main Table 2 so Main Manuscript stays strictly <= 5 display items)
    doc.add_page_break()
    add_heading_en(doc, 'Table E1 Dynamic Day 1 to Day 2 trajectory phenotypes, incremental prognostic value, and dual-scale / overlap-weighted fluid treatment heterogeneity in landmark-24 h cohorts', level=2)
    t2_headers = ['Analysis / Exposure Stratum', 'MIMIC-IV (N = 29,956)\nAdj. OR (95% CI)', 'MIMIC-IV\nRate / Marginal or OW ARD', 'eICU-CRD (N = 53,874)\nAdj. OR (95% CI)', 'eICU-CRD\nRate / Marginal or OW ARD']
    md = m['dynamic_trajectories']['mimic_death28d']
    ed = m['dynamic_trajectories']['eicu_hosp_death']
    mpvr = m['dynamic_trajectories']['mimic_pers_vs_res_death28d']
    epvr = m['dynamic_trajectories']['eicu_pers_vs_res_death']
    im = m['dynamic_trajectories']['incremental_mimic']
    ie = m['dynamic_trajectories']['incremental_eicu']
    hte = m['fluid_hte']
    ow_m = {r['Subtype']: r for r in s['overlap_weighting_decongestion'] if r['Database'] == 'MIMIC-IV'}
    ow_e = {r['Subtype']: r for r in s['overlap_weighting_decongestion'] if r['Database'] == 'eICU-CRD'}

    def fmt_or(d):
        return f"{d['or']:.2f} ({d['ci_lo']:.2f}–{d['ci_hi']:.2f})"

    t2_rows = [
        ['Panel A: Day 1 to Day 2 Dynamic Trajectories', '', '', '', ''],
        ['Persistently Non-Congested (Ref)', '1.00 (Ref)', f"{md[0]['Rate_pct']:.2f}% (n={md[0]['N']:,})", '1.00 (Ref)', f"{ed[0]['Rate_pct']:.2f}% (n={ed[0]['N']:,})"],
        ['Early-Resolved S3 (S3 -> non-S3)', f"{md[1]['Adj_OR']:.2f} ({md[1]['CI_lo']:.2f}–{md[1]['CI_hi']:.2f})", f"{md[1]['Rate_pct']:.2f}% (n={md[1]['N']:,})", f"{ed[1]['Adj_OR']:.2f} ({ed[1]['CI_lo']:.2f}–{ed[1]['CI_hi']:.2f})", f"{ed[1]['Rate_pct']:.2f}% (n={ed[1]['N']:,})"],
        ['New-Onset S3 (non-S3 -> S3)', f"{md[2]['Adj_OR']:.2f} ({md[2]['CI_lo']:.2f}–{md[2]['CI_hi']:.2f})", f"{md[2]['Rate_pct']:.2f}% (n={md[2]['N']:,})", f"{ed[2]['Adj_OR']:.2f} ({ed[2]['CI_lo']:.2f}–{ed[2]['CI_hi']:.2f})", f"{ed[2]['Rate_pct']:.2f}% (n={ed[2]['N']:,})"],
        ['Persistent S3 (S3 -> S3)', f"{md[3]['Adj_OR']:.2f} ({md[3]['CI_lo']:.2f}–{md[3]['CI_hi']:.2f})", f"{md[3]['Rate_pct']:.2f}% (n={md[3]['N']:,})", f"{ed[3]['Adj_OR']:.2f} ({ed[3]['CI_lo']:.2f}–{ed[3]['CI_hi']:.2f})", f"{ed[3]['Rate_pct']:.2f}% (n={ed[3]['N']:,})"],
        ['Head-to-Head: Persistent vs Early-Resolved S3', fmt_or(mpvr), 'P < 0.0001 (E = 2.34)', fmt_or(epvr), 'P < 0.0001 (E = 1.82)'],
        ['Incremental AUROC (Base -> +D1 -> +D1+D2)', f"{im['M1_Baseline_AUROC']:.4f}->{im['M2_PlusD1_AUROC']:.4f}->{im['M3_PlusD1D2_AUROC']:.4f}", f"D2 NRI +{im['M3_vs_M2_NRI']:.3f}", f"{ie['M1_Baseline_AUROC']:.4f}->{ie['M2_PlusD1_AUROC']:.4f}->{ie['M3_PlusD1D2_AUROC']:.4f}", f"D2 NRI +{ie['M3_vs_M2_NRI']:.3f}"],
        ['Panel B: Dual-Scale & Overlap-Weighted Fluid HTE (S0 vs S3)', '', '', '', ''],
        ['Positive Balance (+1 L/day): S0 vs S3', f"S0 {fmt_or(hte['mimic_cont_death28d']['or_s0'])}\nS3 {fmt_or(hte['mimic_cont_death28d']['or_s3'])}", f"S0 +{hte['mimic_cont_death28d']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 +{hte['mimic_cont_death28d']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%", f"S0 {fmt_or(hte['eicu_cont_hosp_death']['or_s0'])}\nS3 {fmt_or(hte['eicu_cont_hosp_death']['or_s3'])}", f"S0 +{hte['eicu_cont_hosp_death']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 +{hte['eicu_cont_hosp_death']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%"],
        ['Active Decongestion (< −0.5 L/day): Marginal', f"S0 {fmt_or(hte['mimic_negbal_death28d']['or_s0'])}\nS3 {fmt_or(hte['mimic_negbal_death28d']['or_s3'])}", f"S0 {hte['mimic_negbal_death28d']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}% (NNT 16)\nS3 {hte['mimic_negbal_death28d']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}% (NNT 8)", f"S0 {fmt_or(hte['eicu_negbal_hosp_death']['or_s0'])}\nS3 {fmt_or(hte['eicu_negbal_hosp_death']['or_s3'])}", f"S0 {hte['eicu_negbal_hosp_death']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 {hte['eicu_negbal_hosp_death']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%"],
        ['Overlap-Weighted (< −0.5 L/day, SMD = 0.000)', f"S0 {ow_m['S0']['OW_OR']:.2f} ({ow_m['S0']['OW_OR_CI_lo']:.2f}–{ow_m['S0']['OW_OR_CI_hi']:.2f})\nS3 {ow_m['S3']['OW_OR']:.2f} ({ow_m['S3']['OW_OR_CI_lo']:.2f}–{ow_m['S3']['OW_OR_CI_hi']:.2f})", f"S0 {ow_m['S0']['OW_ARD_pct']:.2f}% (NNT 18)\nS3 {ow_m['S3']['OW_ARD_pct']:.2f}% (NNT 8, 2.39x)", f"S0 {ow_e['S0']['OW_OR']:.2f} ({ow_e['S0']['OW_OR_CI_lo']:.2f}–{ow_e['S0']['OW_OR_CI_hi']:.2f})\nS3 {ow_e['S3']['OW_OR']:.2f} ({ow_e['S3']['OW_OR_CI_lo']:.2f}–{ow_e['S3']['OW_OR_CI_hi']:.2f})", f"S0 {ow_e['S0']['OW_ARD_pct']:.2f}% (NNT 55)\nS3 {ow_e['S3']['OW_ARD_pct']:.2f}% (NNT 26, 2.12x)"],
        ['Furosemide (24–48 h, unconditioned): S0 vs S3', f"S0 {fmt_or(hte['mimic_furo_death28d']['or_s0'])}\nS3 {fmt_or(hte['mimic_furo_death28d']['or_s3'])}", f"S0 +{hte['mimic_furo_death28d']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 +{hte['mimic_furo_death28d']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%", f"S0 {fmt_or(hte['eicu_furo_hosp_death']['or_s0'])}\nS3 {fmt_or(hte['eicu_furo_hosp_death']['or_s3'])}", f"S0 +{hte['eicu_furo_hosp_death']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 +{hte['eicu_furo_hosp_death']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%"],
    ]
    tbl_e1 = doc.add_table(rows=1, cols=len(t2_headers))
    style_three_line_table(tbl_e1, t2_headers, t2_rows, font_size=7.8, zh=False)

    for fname, ftitle in [
        ('FigS1_Model_Selection_BIC_ARI.png', 'Fig. E1 EM-GMM model selection (BIC) and 5x80% subsample bootstrap stability (ARI) in MIMIC-IV (K = 2–6).'),
        ('FigS2_4x4_Transition_Mortality_Heatmaps.png', 'Fig. E2 Full 4x4 Day 1 to Day 2 subtype transition mortality heatmaps in MIMIC-IV (N = 29,956) and eICU-CRD (N = 53,874).'),
        ('FigS3_Missingness_and_OW_LovePlot.png', 'Fig. E3 Missingness audit stratified by CVP observation status (a) and propensity-score overlap weighting covariate balance Love plots in MIMIC-IV and eICU-CRD (b, c; post-weighting SMD = 0.000).'),
        ('FigS4_Cross_ICU_Transportability.png', 'Fig. E4 Cross-ICU transportability of S3 Congested-Cardiorenal adjusted mortality risk across 11 distinct ICU unit types.'),
    ]:
        doc.add_page_break()
        add_heading_en(doc, ftitle, level=2)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(FIG_DIR / fname), width=Inches(6.5))

    supp_csvs = [
        ('TableS1_model_selection.csv', 'Table E2 Exact marginalized EM-GMM model selection criteria and bootstrap stability (K = 2–6).'),
        ('TableS2_missingness_cvp_stratified.csv', 'Table E3 Missingness sensitivity audit stratified by CVP observation status.'),
        ('TableS3a_MIMIC_4x4_transitions.csv', 'Table E4a Full 4x4 Day 1 to Day 2 transition counts and mortality in MIMIC-IV (N = 29,956).'),
        ('TableS3b_eICU_4x4_transitions.csv', 'Table E4b Full 4x4 Day 1 to Day 2 transition counts and mortality in eICU-CRD (N = 53,874).'),
        ('TableS4_incremental_discrimination.csv', 'Table E5 Incremental discrimination (AUROC), calibration (Brier), and NRI.'),
        ('Table4_fluid_HTE_dualDB.csv', 'Table E6 Complete dual-scale fluid treatment heterogeneity across all four subtypes.'),
        ('TableS6_bolus_responsiveness.csv', 'Table E7 Clean crystalloid bolus hemodynamic responsiveness (MIMIC-IV, N = 11,570).'),
        ('TableS7_subgroups_dualDB.csv', 'Table E8 Complete clinical subgroup consistency across 22 strata in MIMIC-IV and eICU-CRD.'),
        ('TableS8_sensitivity_posterior_thresholds.csv', 'Table E9 Sensitivity 1: Posterior assignment certainty thresholds (P_max >= 0.70, 0.80, 0.90).'),
        ('TableS9_sensitivity_methods_endpoints.csv', 'Table E10 Sensitivity 2–3: Alternative clustering algorithms, hard organ endpoints, and exclusions.'),
        ('TableS10_sensitivity_LOFO_ablation.csv', 'Table E11 Sensitivity 4: Leave-one-feature-out (LOFO) 10-indicator ablation.'),
        ('TableS11_sensitivity_decongestion_thresholds.csv', 'Table E12 Sensitivity 5: Multi-threshold active decongestion cutoffs (< 0.0 to < −1.5 L/day).'),
        ('TableS12_sensitivity_overlap_weighting.csv', 'Table E13 Sensitivity 6: Propensity-score overlap weighting (SMD = 0.000) for active decongestion.'),
        ('TableS13_sensitivity_cross_icu_transportability.csv', 'Table E14 Sensitivity 8: Cross-ICU transportability across 11 ICU unit types.'),
        ('TableS14_sensitivity_e_values.csv', 'Table E15 Sensitivity 9: VanderWeele and Ding E-values for primary associations.'),
        ('TableS15_sensitivity_bolus_definitions.csv', 'Table E16 Sensitivity 10: Clean crystalloid bolus responsiveness across three delta-MAP thresholds.'),
    ]
    for csv_name, title in supp_csvs:
        doc.add_page_break()
        add_heading_en(doc, title, level=2)
        df = pd.read_csv(TAB_DIR / csv_name).astype(object).fillna('—')
        for col in df.select_dtypes(include='float').columns:
            df[col] = df[col].map(lambda x: f"{x:.3f}" if abs(x) < 10 else f"{x:.2f}")
        tbl = doc.add_table(rows=1, cols=len(df.columns))
        fs = 6.8 if len(df.columns) >= 8 else 7.6
        style_three_line_table(tbl, list(df.columns), df.values.tolist(), font_size=fs, zh=False)

    out_esm = ICM_DIR / '03_ESM_IntensiveCareMedicine.docx'
    doc.save(out_esm)
    return str(out_esm)


def verify_colloquialisms(docx_path, banned_terms):
    doc = Document(docx_path)
    full_text = '\n'.join(p.text for p in doc.paragraphs)
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                full_text += '\n' + c.text
    hits = {term: full_text.count(term) for term in banned_terms if term in full_text}
    return hits


def main():
    m = json.loads((CC_DIR / 'master_results.json').read_text())
    s = json.loads((CC_DIR / 'sensitivity_results.json').read_text())

    metrics = build_icm_english_manuscript(m, s)
    zh_path = build_icm_chinese_manuscript(m, s, metrics)
    cl_path = build_icm_cover_letter(metrics)
    esm_path = build_icm_esm(m, s)

    # Strict programmatic audit
    en_banned = ['one-size-fits-all', 'all-comer', 'all-comers', 'game-changer', 'silver bullet', 'double-edged']
    zh_banned = ['一刀切', '翻倍', '架起', '破解', '大跌眼镜', '不言而喻', '抓手', '痛点']

    en_hits = verify_colloquialisms(metrics['path'], en_banned)
    zh_hits = verify_colloquialisms(zh_path, zh_banned)

    print("=== ICM SUBMISSION PACKAGE COMPLIANCE AUDIT ===")
    print(f"English Manuscript: {metrics['path']}")
    print(f"  - Abstract words (with headings): {metrics['abstract_words_with_labels']} (ICM limit: 150-250)")
    print(f"  - Abstract words (body only):     {metrics['abstract_words_body']}")
    print(f"  - Main text words:                {metrics['main_text_words']} (ICM limit: <= 3,000)")
    print(f"  - Take-home message words:        {metrics['take_home_words']} (ICM limit: 2 sentences, <= 65 words)")
    print(f"  - Tweet characters:               {metrics['tweet_chars']} (<= 140)")
    print(f"  - Main display items:             {metrics['display_items']} (ICM limit: <= 5)")
    print(f"  - References:                     {metrics['refs']} (ICM limit: <= 30-40)")
    print(f"  - English colloquialism hits:     {en_hits}")
    print(f"Chinese Manuscript: {zh_path}")
    print(f"  - Chinese colloquialism hits:     {zh_hits}")
    print(f"Cover Letter:       {cl_path}")
    print(f"ESM Supplement:     {esm_path}")

    assert 150 <= metrics['abstract_words_with_labels'] <= 250, f"Abstract out of 150-250 range: {metrics['abstract_words_with_labels']}"
    assert metrics['main_text_words'] <= 3000, f"Main text exceeds 3000 words: {metrics['main_text_words']}"
    assert metrics['take_home_words'] <= 65, f"Take-home exceeds 65 words: {metrics['take_home_words']}"
    assert metrics['tweet_chars'] <= 140, f"Tweet exceeds 140 chars: {metrics['tweet_chars']}"
    assert not en_hits, f"English colloquialisms found: {en_hits}"
    assert not zh_hits, f"Chinese colloquialisms found: {zh_hits}"
    print("ALL ICM COMPLIANCE AND ACADEMIC TONE CHECKS PASSED!")


if __name__ == '__main__':
    main()
