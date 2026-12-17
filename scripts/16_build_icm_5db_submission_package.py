#!/usr/bin/env python3
"""
Build the Complete 5-Database Transatlantic Intensive Care Medicine (ICM) Submission Package:
  1. 01_Manuscript_Dynamic_Volume_Subtypes_ICM_5DB.docx (English Original Article, <=250w abstract, <=3,000w text, 5 display items, 33 ICM refs)
  2. 01_手稿中文版_动态容量亚型与液体治疗异质性_ICM五库版.docx (1:1 Formal Academic Chinese Translation, zero colloquialisms)
  3. 02_Cover_Letter_ICM_5DB.docx (Cover Letter to Editor-in-Chief Prof. Samir Jaber)
  4. 03_ESM_IntensiveCareMedicine_5DB.docx (Complete Electronic Supplementary Material)
"""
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

CC_DIR = Path("/Volumes/万剑华硬盘/液体管理/output/选择投稿2 Dynamic_Volume_Subtypes_CC_v1")
TAB_DIR = CC_DIR / "tables"
ICM_DIR = Path("/Volumes/万剑华硬盘/液体管理/output/Dynamic_Volume_Subtypes_ICM_v2_5DB")
FIG_DIR = ICM_DIR / "figures"

NAVY = RGBColor(0x1B, 0x4F, 0x72)
DARK = RGBColor(0x22, 0x22, 0x22)

# 33 Core Verified References in Intensive Care Medicine (Springer) Style
# Includes official dataset citations for MIMIC-IV, eICU-CRD, NWICU, SICdb, and HiRID.
REFERENCES_ICM_33 = [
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
    "27. Mou Z, Godbole V, Luo Y et al (2024) Northwestern ICU (NWICU) database (version 0.1.0). PhysioNet. doi:10.13026/a43x-6g36",
    "28. Rodemund N, Wernly B, Jung C, Cozowicz C, Koköfer A (2023) The Salzburg Intensive Care database (SICdb): an openly available critical care dataset. Intensive Care Med 49:700–701. doi:10.1007/s00134-023-07046-3",
    "29. Hyland SL, Faltys M, Hüser M et al (2020) Early prediction of circulatory failure in the intensive care unit using machine learning. Nat Med 26:364–373. doi:10.1038/s41591-020-0789-4",
    "30. Dempster AP, Laird NM, Rubin DB (1977) Maximum likelihood from incomplete data via the EM algorithm. J R Stat Soc Series B Methodol 39:1–22. doi:10.1111/j.2517-6161.1977.tb01600.x",
    "31. Collins GS, Moons KGM, Dhiman P et al (2024) TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. BMJ 385:e078378. doi:10.1136/bmj-2023-078378",
    "32. Li F, Morgan KL, Zaslavsky AM (2018) Balancing covariates via propensity score weighting. J Am Stat Assoc 113:390–400. doi:10.1080/01621459.2016.1260466",
    "33. VanderWeele TJ, Ding P (2017) Sensitivity analysis in observational research: introducing the E-value. Ann Intern Med 167:268–274. doi:10.7326/M16-2607",
]


def set_doc_defaults_en(doc):
    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.font.color.rgb = DARK
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(5)


def set_run_font_zh(run, size_pt=10.5, bold=False, italic=False, color=DARK):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = parse_xml(f'<w:rFonts {nsdecls("w")}/>')
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), "Songti SC")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")


def set_doc_defaults_zh(doc):
    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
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
    r.font.name = "Times New Roman"
    r.font.bold = True
    r.font.size = Pt(14 if level == 1 else (12 if level == 2 else 11))
    r.font.color.rgb = NAVY if level <= 2 else DARK
    return p


def add_body_en(doc, text, bold_prefix=None, space_after=5, italic=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Times New Roman"
        rb.font.bold = True
        rb.font.size = Pt(11)
        rb.font.color.rgb = DARK
    r = p.add_run(text)
    r.font.name = "Times New Roman"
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


def style_three_line_table(table, headers, rows, font_size=7.6, zh=False):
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
            r.font.name = "Times New Roman"
            r.font.bold = True
            r.font.size = Pt(font_size)
            r.font.color.rgb = NAVY

    for i, row_vals in enumerate(rows):
        row = table.add_row()
        trPr_r = row._tr.get_or_add_trPr()
        trPr_r.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        bg = "F8F9F9" if i % 2 == 1 else "FFFFFF"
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
                "Pooled" in s_val or "Panel " in s_val or "汇总" in s_val or "部分" in s_val
                or "MIMIC" in s_val or "eICU" in s_val or "NWICU" in s_val or "SICdb" in s_val or "HiRID" in s_val
            ))
            if zh:
                set_run_font_zh(r, size_pt=font_size, bold=is_b, color=DARK)
            else:
                r.font.name = "Times New Roman"
                r.font.size = Pt(font_size)
                r.font.bold = is_b
                r.font.color.rgb = DARK


def count_words(text):
    return len(re.findall(r"\S+", text))


# ==============================================================================
# 1. ENGLISH ICM ORIGINAL PAPER (5-Database Transatlantic Version)
# ==============================================================================
def build_icm_english_5db(m, s, m5):
    abs_parts = [
        ("Purpose: ", "Non-stratified ICU fluid trials have been neutral, partly because selective central venous pressure and natriuretic peptide monitoring impedes phenotyping. We derived and validated missing-tolerant dynamic volume subphenotypes across North America and Europe and evaluated Day-2 transitions, bolus responsiveness, and active decongestion."),
        ("Methods: ", "We studied 194,044 adult ICU stays (>=24 h) across five databases in three countries: MIMIC-IV (derivation, N=50,255), eICU-CRD (N=95,412), NWICU (N=17,190; 7/10 indicators), SICdb (Austria, N=14,725), and HiRID (Switzerland, N=16,462). An exact marginalized Gaussian mixture model across 10 indicators was projected zero-refit onto external cohorts and Day-2 features (landmark-24 h N=111,512). Active decongestion (<−0.5 L/day) was evaluated across four fluid-balance databases via overlap-weighted (OW) absolute risk differences and random-effects pooling."),
        ("Results: ", "Four subphenotypes (S0 Normovolemic, S1 High-Output, S2 Vasodilated, S3 Congested-Cardiorenal) replicated zero-refit (cosine similarity 0.934–0.993 in complete cohorts and NWICU S0/S2/S3). S3 had the highest mortality (pooled adjusted OR 2.20 [95% CI 1.54–3.15]; P<0.0001), pulmonary edema (41.2%), and CRRT use (SICdb 16.9% vs 1.0%). Persistent versus Early-Resolved S3 doubled mortality (pooled OR 2.07 [1.70–2.50]; Day-2 NRI +0.244 to +0.431). Bolus response was blunted in S2 (OR 0.63) and S3 (OR 0.72). Active decongestion yielded 2.9-fold greater pooled OW survival benefit in S3 (−8.51% [−13.31% to −3.71%], NNT 12) than S0 (−2.92% [−5.77% to −0.08%], NNT 34; SMD=0.000)."),
        ("Conclusion: ", "Missing-tolerant dynamic volume subphenotyping generalizes zero-refit across North American and European ICUs; Day-2 persistence governs mortality, and S3 derives nearly threefold greater causal survival benefit from active decongestion."),
    ]
    abs_words_all = sum(count_words(p + t) for p, t in abs_parts)
    abs_words_body = sum(count_words(t) for _, t in abs_parts)

    take_home = (
        "Across 194,044 ICU admissions from five North American and European databases, an exact marginalized mixture model identifies four reproducible dynamic volume subphenotypes from routine EHR data without universal invasive monitoring. "
        "Day-2 persistence of the congested-cardiorenal subphenotype (S3) doubles mortality, whereas active decongestion (<−0.5 L/day) confers nearly threefold greater pooled causal survival benefit in S3, enabling EHR-native enrichment for deresuscitation trials."
    )
    take_home_words = count_words(take_home)

    tweet_140 = "Dynamic volume subphenotypes in 194,044 ICU stays (5 US/EU databases): Day-2 S3 doubles mortality & gains 2.9x OW survival benefit from decongestion."
    if len(tweet_140) > 140:
        tweet_140 = "Dynamic volume subphenotypes in 194,044 US/EU ICU stays: Day-2 S3 doubles mortality & gains 2.9x causal survival benefit from decongestion."

    intro_paras = [
        "Intravenous fluid administration is among the most frequent interventions in intensive care medicine, yet its therapeutic margin is narrow. Observational cohorts across two decades have consistently linked cumulative positive fluid balance to acute kidney injury (AKI), prolonged mechanical ventilation, and excess mortality [1–5]. Despite this consistent epidemiological association, multicenter randomized controlled trials (RCTs) comparing uniform non-stratified restrictive versus standard or liberal fluid protocols in septic shock—including CLASSIC and CLOVERS—demonstrated no overall mortality reduction [6, 7], while conservative fluid management in acute lung injury (FACTT) improved ventilator-free days without reducing 60-day mortality [1]. Similarly, systematic reviews and the RADAR-2 pilot trial confirmed that active deresuscitation lowers cumulative fluid balance but underscored the unresolved challenge of identifying which critically ill patients derive meaningful survival benefit from active fluid removal [8–11].",
        "A primary explanation for neutral unstratified fluid trials is profound physiological heterogeneity. Traditional hemodynamic frameworks focused on fluid responsiveness—whether stroke volume increases following preload expansion—showing that static central venous pressure (CVP) poorly predicts responsiveness [12–14]. More recently, the paradigm of fluid tolerance and systemic venous congestion has emphasized that organ dysfunction develops when elevated venous filling pressures impair renal and splanchnic perfusion, even when preload responsiveness persists [15–20]. Point-of-care Doppler frameworks such as the Venous Excess Ultrasound (VExUS) grading system quantify systemic venous congestion at the bedside [16–18], yet structured ultrasound parameters are rarely captured in routine electronic health records (EHRs), constraining population-wide phenotyping and predictive trial enrichment.",
        "Unsupervised subphenotyping has revealed reproducible clinical subphenotypes with heterogeneous treatment effects (HTE) in acute respiratory distress syndrome (ARDS) and sepsis [21–23], including differential mortality responses to randomized fluid strategy in FACTT [21]. However, applying conventional clustering algorithms to routine ICU volume variables encounters two major methodological barriers: (1) selective, non-random monitoring of specialized congestion markers (CVP and natriuretic peptides are frequently absent), whereby complete-case deletion excludes most critically ill patients and imputation distorts unobserved extremes; and (2) static single-timepoint clustering neglects physiological evolution from resuscitation (Day 1) to stabilization and evacuation (Day 2) [10, 23]. Furthermore, evaluating HTE exclusively on the multiplicative odds ratio (OR) scale can obscure clinically decisive differences in absolute risk reduction among high-risk congested patients, as emphasized by the Predictive Approaches to Treatment effect Heterogeneity (PATH) Statement [24].",
        "To address these barriers and establish transatlantic transportability, we derived and externally validated a missing-tolerant dynamic volume subphenotyping framework using an exact marginalized expectation-maximization Gaussian mixture model (EM-GMM) across 194,044 critically ill adults from five independent databases in the United States, Austria, and Switzerland. We tested four prespecified hypotheses: (1) missing-tolerant subphenotyping replicates zero-refit across diverse international health systems and under structural indicator absence; (2) Day 1 to Day 2 subphenotype transitions add substantial incremental prognostic value beyond baseline severity; (3) subphenotypes exhibit distinct hemodynamic responsiveness to clean crystalloid boluses; and (4) active decongestion yields a substantially greater causal absolute survival benefit in the congested-cardiorenal subphenotype across North American and European cohorts."
    ]

    methods_sections = [
        ("Study design, transatlantic data sources, and eligibility", [
            "We conducted a retrospective transatlantic multicenter cohort study reported in accordance with the TRIPOD+AI statement [31] and STROBE guidelines. Derivation was performed in MIMIC-IV v3.1 (Beth Israel Deaconess Medical Center, Boston, MA, USA; N = 50,255) [25]. Zero-refit external validation spanned four independent databases across three countries: eICU-CRD v2.0 (206 US hospitals; N = 95,412) [26], NWICU v0.1.0 (Northwestern Medicine, Chicago, IL, USA; N = 17,190) [27], SICdb v1.0.8 (Salzburg University Hospital, Austria; N = 14,725) [28], and HiRID v1.1.1 (Bern University Hospital, Switzerland; N = 16,462) [29] (combined N = 194,044). All databases are publicly available, deidentified critical care repositories exempt from institutional review board informed consent; analyses complied with PhysioNet credentialed data use agreements.",
            "Across all five databases, we included adult patients (age >= 18 years) during their first ICU admission with ICU length of stay (LOS) >= 24 h and >= 3 observed Day-1 volume indicators (excluding chronic dialysis/ESRD where coded in MIMIC-IV and eICU-CRD). For Day 1 to Day 2 transition and post-24 h fluid HTE analyses, we defined a landmark-24 h cohort restricted to patients alive in the ICU for >= 48 h with >= 2 observed Day-2 indicators (combined N = 111,512: MIMIC-IV 29,956; eICU-CRD 53,874; NWICU 9,916; SICdb 9,044; HiRID 8,722)."
        ]),
        ("Variable harmonization and exact marginalized EM-GMM", [
            "Ten routinely collected indicators spanning five pathophysiological domains were harmonized separately for Day 1 (0–24 h) and Day 2 (24–48 h): central filling pressure (median CVP, mmHg), atrial stretch (NT-proBNP in MIMIC-IV, NWICU, SICdb, HiRID; BNP in eICU-CRD), systemic perfusion pressure (median MAP, mmHg), tissue hypoperfusion (maximum lactate, mmol/L), renal filtration and congestion (maximum serum creatinine, mg/dL; BUN/creatinine ratio, converting European urea to BUN via urea [mg/dL]/2.1428 in SICdb and urea [mmol/L]*2.801 in HiRID), hemodilution and capillary leak (minimum hematocrit, %, or hemoglobin-derived hematocrit [g/L]*0.3 in HiRID; minimum serum albumin, g/dL), and renal output and volume load (24-h urine/total output, mL/kg/h; 24-h net fluid balance, mL/kg). Right-skewed biomarkers were log1p-transformed, winsorized at the 1st and 99th percentiles, and z-standardized within each cohort for assay alignment; Day-2 features were scaled strictly using Day-1 cohort parameters. Crucially, NWICU lacked CVP, urine output, and fluid balance (7/10 indicators available), providing a real-world structural missingness stress test.",
            "To cluster patients directly under heterogeneous missingness without complete-case deletion or imputation, we implemented an exact marginalized diagonal EM-GMM [30] (mathematical formulation in Electronic Supplementary Material [ESM] Supplementary Methods). In the E-step, component log-likelihoods are evaluated strictly over each patient's observed indicators by analytically integrating out unobserved dimensions. In the M-step, feature-specific means and variances update solely across patients observing that feature. Candidate models (K = 2 to 6) were fit in MIMIC-IV and selected jointly by BIC elbow, normalized entropy, mean maximum posterior probability, minimum cluster prevalence (>= 10%), and 5x80% bootstrap adjusted Rand index (ARI). Fixed MIMIC-IV parameters were projected zero-refit onto all four external databases and Day-2 cohorts, assessing structural transportability via mean posterior probability and centroid cosine similarity on available indicators."
        ]),
        ("Endpoints, dynamic trajectories, causal fluid HTE, and meta-analysis", [
            "Primary endpoints were 28-day mortality (MIMIC-IV, NWICU, SICdb), in-hospital mortality (eICU-CRD), and ICU mortality (HiRID). Independent external validators excluded from clustering comprised Day-1 radiographic pulmonary edema (MIMIC-IV, N = 36,133), 7-day KDIGO AKI and RRT (MIMIC-IV), APACHE IV and PaO2/FiO2 ratio (eICU-CRD), and SAPS-3, 168-h KDIGO AKI, continuous renal replacement therapy (CRRT), and invasive pulmonary artery diastolic pressure (PAPD) in SICdb.",
            "In landmark-24 h cohorts, patients were classified into four Day 1 -> Day 2 trajectory phenotypes: Persistently Non-Congested (non-S3 -> non-S3, reference), Early-Resolved S3 (S3 -> non-S3), New-Onset S3 (non-S3 -> S3), and Persistent S3 (S3 -> S3). Multivariable logistic regression adjusted for harmonized baseline demographics, comorbidities, severity scores, and organ support (MIMIC-IV: age, sex, ICU type, heart failure, CKD, liver disease, sepsis, shock, vasopressors, invasive ventilation; eICU-CRD: age, sex, cardiac ICU, sepsis, APACHE IV, vasopressors, invasive ventilation with hospital-clustered robust standard errors; NWICU: age, sex, sepsis, heart failure, CKD; SICdb: age, sex, sepsis, SAPS-3, Day-1 vasopressors; HiRID: age, sex, Day-1 vasopressors, Day-1 invasive ventilation). Incremental prognostic value was quantified by AUROC and Day-2 category-free net reclassification improvement (NRI).",
            "Following PATH recommendations [24], fluid HTE was evaluated across all four databases capturing post-24 h fluid balance (MIMIC-IV, eICU-CRD, SICdb, HiRID) for continuous net balance (+1 L/day and nonlinear spline curves), active decongestion (< −0.5 L/day), and unconditioned loop diuretic exposure (24–48 h furosemide). We reported multiplicative ORs, marginal absolute risk differences (ARDs), and within-subtype propensity-score overlap-weighted (OW) causal ARDs targeting exact covariate balance (post-weighting standardized mean difference [SMD] = 0.000) [32]. Cross-database estimates were synthesized using DerSimonian-Laird random-effects meta-analysis. Clean crystalloid bolus responsiveness (250–1000 mL without concurrent vasopressor escalation, N = 11,570) and a 10-battery sensitivity suite (posterior thresholds, alternative algorithms, 10-feature LOFO ablation, multi-threshold negative balance, Landmark-72 h survivors, cross-ICU transportability, and VanderWeele-Ding E-values [33]) were executed in MIMIC-IV and eICU-CRD (ESM Fig. E1–E4, Tables E3–E17)."
        ]),
    ]

    results_sections = [
        ("Transatlantic cohorts, optimal model, and zero-refit external validation", [
            "We analyzed 194,044 critically ill adults across five databases in three countries: MIMIC-IV (50,255), eICU-CRD (95,412 across 206 hospitals), NWICU (17,190), SICdb (14,725), and HiRID (16,462). Core physiological coverage exceeded 85% across databases with complete panels, whereas CVP ranged from 0.0% (NWICU) and 16.9% (eICU-CRD) to 25.6% (MIMIC-IV), 47.0% (SICdb), and 62.6% (HiRID), and natriuretic peptides from 1.2% to 15.0% (ESM Table E2). Across K = 2 to 6 in MIMIC-IV (ESM Fig. E1), K = 4 was optimal (BIC 959,881.1; entropy 0.638; mean posterior probability 0.800; highest 5x80% bootstrap ARI = 0.732 vs 0.686 for K = 3 and 0.610 for K = 5).",
            "The four derivation subphenotypes—S0 Normovolemic/Compensated (31.0%), S1 High-Output/Decongesting (13.3%), S2 Vasodilated/Hemodiluted (33.2%), and S3 Congested-Cardiorenal/Hypoperfused (22.6%)—replicated zero-refit across North America and Europe with high structural fidelity (Table 1, Fig. 1a–b). In all three complete 10-indicator external databases, mean maximum posterior probabilities reached 0.785–0.810, centroid cosine similarities across S0–S3 ranged from 0.934 to 0.988 (eICU-CRD 0.934–0.988; SICdb 0.939–0.988; HiRID 0.944–0.979), and S3 prevalence was stable at 22.9%–24.5%. Under structural absence of CVP, urine output, and fluid balance in NWICU (7/10 indicators), zero-refit projection preserved S0, S2, and S3 with cosine similarities of 0.945–0.993 (S3 prevalence 20.3%; mean posterior probability 0.712), whereas S1 contracted to 3.8% (cosine 0.661) because urine output and net balance define its primary physiological axis.",
            "Across all five databases, S3 consistently identified the highest-risk patients (Fig. 1c–d, Fig. 2c): crude mortality in S3 versus S0 was 27.5% vs 7.4% in MIMIC-IV, 17.9% vs 4.2% in eICU-CRD, 22.8% vs 5.8% in NWICU, 21.2% vs 4.2% in SICdb, and 15.6% vs 6.8% in HiRID. Multivariable adjusted S3-versus-S0 mortality ORs were statistically significant in every cohort (MIMIC-IV 2.24 [2.05–2.44]; eICU-CRD 1.83 [1.63–2.04]; NWICU 4.48 [3.89–5.16]; SICdb 2.24 [1.85–2.70]; HiRID 1.26 [1.07–1.47]), yielding a random-effects pooled OR of 2.20 (95% CI 1.54–3.15, P < 0.0001). On independent external validators (Fig. 1d), S3 showed severe multisystem congestion and renal injury across both continents: MIMIC-IV radiographic pulmonary edema (41.2% vs 23.5%), 7-day AKI (59.1% vs 21.1%; Stage 2–3 OR 5.79), and 7-day RRT (8.5% vs 0.2%; OR 13.36); eICU-CRD APACHE IV (69 vs 43) and PaO2/FiO2 (150 vs 188 mmHg); and SICdb SAPS-3 (55.0 vs 39.0), 168-h KDIGO AKI (77.8% vs 46.5%), CRRT (16.9% vs 1.0%, 17.7-fold enrichment), and invasive PAPD (20.9 vs 17.6 mmHg)."
        ]),
        ("Dynamic Day 1 to Day 2 transitions across five databases", [
            "In landmark-24 h cohorts totaling 111,512 patients across all five databases, Day-1 S3 resolved by Day 2 in 35.0%–49.7% of patients (MIMIC-IV 44.2%, eICU-CRD 38.0%, NWICU 35.0%, SICdb 49.7%, HiRID 44.2%). Across all five cohorts, Early-Resolved S3 experienced markedly lower mortality than Persistent S3 and returned near baseline risk in eICU-CRD (OR 1.04, P = 0.42) and SICdb (OR 1.19, P = 0.12; Fig. 2a, ESM Table E1).",
            "Head-to-head, Persistent versus Early-Resolved S3 significantly increased adjusted mortality in every single database (Fig. 2b): MIMIC-IV OR 2.21 (1.97–2.49), eICU-CRD OR 1.57 (1.43–1.73), NWICU OR 2.03 (1.63–2.54), SICdb OR 2.35 (1.88–2.94), and HiRID OR 2.39 (1.89–3.04; all P < 0.0001), with a random-effects pooled OR of 2.07 (95% CI 1.70–2.50, P < 0.0001). Adding Day-2 subphenotypes improved discrimination and risk reclassification in all five databases, with Day-2 category-free NRI ranging from +0.244 (eICU-CRD) and +0.291 (NWICU) to +0.317 (MIMIC-IV), +0.330 (HiRID), and +0.431 (SICdb; Fig. 2d)."
        ]),
        ("Transatlantic causal fluid HTE and bolus responsiveness", [
            "Continuous fluid balance curves rose steeply across all subphenotypes in MIMIC-IV and eICU-CRD (Fig. 3a–b); in SICdb, +1 L/day positive Day-2 balance selectively increased mortality in S3 (OR 1.17 [1.12–1.23], ARD +1.83%, P < 0.0001) without harming S0 (OR 0.97, P = 0.63; interaction ROR 1.201, P = 0.0024).",
            "Across all four fluid-balance databases, within-subtype propensity-score overlap weighting achieved exact covariate balance (all post-weighting SMD = 0.000; ESM Fig. E3, Table E1) and demonstrated substantially larger causal absolute survival benefit from active decongestion (< −0.5 L/day) in S3 than in S0 (Fig. 3c): MIMIC-IV OW ARD −13.22% (95% CI −15.24% to −11.20%, NNT 8) vs −5.53% (NNT 18); eICU-CRD −3.83% (−6.06% to −1.60%, NNT 26) vs −1.81% (NNT 55); SICdb −6.74% (−11.88% to −1.59%, NNT 15) vs +2.67% (−1.14% to +6.48%; qualitative crossover with marginal interaction ROR 0.304, P = 0.0012); and HiRID −9.89% (−12.52% to −7.25%, NNT 10) vs −5.55% (−7.73% to −3.37%, NNT 18). Random-effects meta-analysis across all four databases yielded a pooled causal OW ARD of −8.51% (95% CI −13.31% to −3.71%, P = 0.0005; implied pooled NNT 12) in S3 versus −2.92% (95% CI −5.77% to −0.08%, P = 0.044; pooled NNT 34) in S0—a 2.91-fold greater absolute survival benefit in S3. Excess S3 benefit persisted across four negative-balance cutoffs (< 0.0 to < −1.5 L/day) and Landmark-72 h survivors (Fig. 3d). Unconditioned 24–48 h furosemide was neutral in MIMIC-IV (S3 OR 1.000), eICU-CRD (0.932), and SICdb (0.986, P = 0.93), while associated with lower mortality in HiRID (0.404) where diuretic use closely tracked active negative balance.",
            "Across 11,570 clean isotonic crystalloid boluses without concurrent vasopressor escalation in MIMIC-IV, pre-bolus-MAP-adjusted responsiveness was consistently blunted in S2 and S3 across all three definitions (Fig. 4a): delta MAP >= 10% (S2 OR 0.630 [0.560–0.708]; S3 OR 0.723 [0.633–0.827]), >= 5 mmHg (0.648; 0.745), and >= 15% (0.569; 0.689; all P < 0.0001)."
        ]),
        ("Ten-battery sensitivity and transportability audit", [
            "All ten sensitivity batteries in MIMIC-IV and eICU-CRD confirmed robustness (Fig. 4b–d, ESM Fig. E3–E4, Tables E9–E16): (1) steep S3-versus-S0 mortality gradients persisted without CVP monitoring (MIMIC-IV 27.5% vs 8.2%; eICU-CRD 15.3% vs 3.9%), with <1.6% OR shift after adjusting for observed-feature count and CVP availability; (2) in 10-indicator LOFO ablation, dropping CVP (OR 2.275) or NT-proBNP (2.274) left S3 risk invariant (all single-feature drops bounded between OR 1.964 and 2.430; Fig. 4b); (3) tightening posterior certainty monotonically strengthened S3 risk (MIMIC-IV OR 2.238 -> 2.664 at P_max >= 0.90); (4) median-imputed k-means (OR 2.293), >= 8 observed features (3.337), K = 3 (2.259), K = 5 (2.571), hospital mortality (2.111), Landmark-72 h survivors (1.677), excluding CKD (2.429), and excluding cardiac/CVICU (1.978) all confirmed excess S3 mortality (Fig. 4c); and (5) S3 predicted mortality across 10 of 11 ICU unit types and all 20 clinical subgroups (all P < 0.0001; Fig. 4d), with E-values of 1.65–2.36."
        ]),
    ]

    disc_paras = [
        "Across 194,044 critically ill adults from five independent databases in the United States, Austria, and Switzerland, an exact marginalized EM-GMM resolves four reproducible, missing-tolerant dynamic volume subphenotypes directly from routine EHR data without universal invasive monitoring. Three findings carry direct implications for bedside fluid stewardship and clinical trial design.",
        "First, this framework bridges bedside venous congestion assessment (e.g., VExUS) [16–18] and scalable international EHR phenotyping. By analytically marginalizing unobserved variables across five domains [30], fixed MIMIC-IV parameters transported zero-refit across 206 US hospitals and two European university ICUs with >93% centroid cosine similarity, and even identified S3 with 0.945 cosine similarity in NWICU where CVP, urine output, and fluid balance were entirely absent. Convergent external validation across both continents—including radiographic pulmonary edema (41.2%), severe AKI (OR 5.79), 17.7-fold higher CRRT use in Austria, and elevated invasive PAPD (20.9 mmHg)—confirms that S3 captures genuine cardiorenal venous congestion [19, 20].",
        "Second, landmark-24 h analyses across 111,512 patients establish Day-2 reassessment as a universal prognostic checkpoint. Between 35% and 50% of Day-1 S3 patients resolved by 48 h, whereas Persistent S3 doubled adjusted mortality across all five databases (pooled OR 2.07; Day-2 NRI +0.244 to +0.431). These results extend dynamic sepsis trajectory phenotyping [23] to systemic volume status and quantitatively anchor the four-phase ROSE stewardship paradigm [10] at the 24–48 h de-escalation window.",
        "Third, transatlantic overlap-weighted HTE analyses clarify why non-stratified fluid RCTs have been neutral [1, 6–9, 21, 24, 32]. Across four North American and European databases under exact covariate balance (SMD = 0.000), active decongestion (< −0.5 L/day) conferred a 2.91-fold greater pooled causal absolute survival benefit in S3 (−8.51%, NNT 12) than in S0 (−2.92%, NNT 34)—ranging from additive risk amplification in MIMIC-IV, eICU-CRD, and HiRID to qualitative crossover in SICdb (benefit in S3 vs trend toward harm in S0, interaction P = 0.0012). Conversely, unconditioned furosemide was neutral in three of four databases, indicating that diuretic prescription without achieving negative balance does not improve survival. Coupled with blunted crystalloid bolus responsiveness in S2 and S3, uniform restriction dilutes benefit: S2 vasodilated patients reflect vasoplegia requiring earlier vasopressors, whereas S3 congested patients represent the prime enrichment target for protocolized deresuscitation trials [9, 19].",
        "Limitations include residual unmeasured confounding inherent to observational cohorts despite exact OW (SMD = 0.000), Landmark-72 h conditioning, E-values of 1.65–2.36 [33], and five-database replication; cross-database differences in mortality windows (28-day, hospital, ICU), baseline severity scales, and fluid charting granularity (which contributed to statistical heterogeneity I² despite consistent directional effects); and absence of bedside VExUS Doppler or echocardiography, warranting prospective validation pairing EHR-derived S3 probabilities with point-of-care ultrasound."
    ]

    concl_paras = [
        "Across 194,044 critically ill adults in five North American and European ICU databases, missing-tolerant exact marginalized EM-GMM identifies four reproducible dynamic volume subphenotypes zero-refit without complete-case deletion. Day-2 persistence doubles mortality, crystalloid bolus responsiveness is blunted in S2 and S3, and active decongestion (< −0.5 L/day) yields nearly threefold greater pooled causal absolute survival benefit in S3, providing an immediately deployable EHR-native enrichment strategy for individualized fluid stewardship and deresuscitation trials."
    ]

    main_blocks = list(intro_paras)
    for _, pl in methods_sections:
        main_blocks.extend(pl)
    for _, pl in results_sections:
        main_blocks.extend(pl)
    main_blocks.extend(disc_paras)
    main_blocks.extend(concl_paras)
    main_words = sum(count_words(p) for p in main_blocks)

    doc = Document()
    set_doc_defaults_en(doc)

    # Title Page
    p_cat = doc.add_paragraph()
    r_cat = p_cat.add_run("ORIGINAL ARTICLE  |  Intensive Care Medicine")
    r_cat.font.name = "Times New Roman"; r_cat.font.bold = True; r_cat.font.size = Pt(10); r_cat.font.color.rgb = NAVY

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(8)
    rt = p_title.add_run("Dynamic volume subphenotypes and heterogeneity of response to active decongestion in critically ill patients: a multicenter validation study")
    rt.font.name = "Times New Roman"; rt.font.bold = True; rt.font.size = Pt(15.5); rt.font.color.rgb = NAVY

    add_body_en(doc, "Dynamic volume subphenotypes and decongestion HTE", bold_prefix="Short Running Title: ")
    add_body_en(doc, "[Author List to be Completed by Corresponding Author]", bold_prefix="Authors: ")
    add_body_en(doc, "[Department of Critical Care Medicine / Institutional Affiliations to be Completed]", bold_prefix="Affiliations: ")
    add_body_en(doc, "[Name, Full Postal Address, Email, ORCID to be Completed]", bold_prefix="Corresponding Author: ")
    add_body_en(doc, f"Abstract: {abs_words_all} words (strictly <= 250); Main text: {main_words:,} words (strictly <= 3,000); Main display items: 5 (1 Table, 4 Multi-Panel Figures; strictly <= 5); References: {len(REFERENCES_ICM_33)}; Electronic Supplementary Material: Supplementary Methods, 4 Figures (Fig. E1–E4), 17 Tables (Table E1–E17).", bold_prefix="Manuscript Metrics: ")
    add_body_en(doc, "Fluid management; Venous congestion; Dynamic subphenotypes; Treatment effect heterogeneity; Overlap weighting.", bold_prefix="Keywords (5): ")

    add_heading_en(doc, "Take-home message", level=2)
    add_body_en(doc, take_home, space_after=6)

    add_heading_en(doc, "140-Character Tweet", level=2)
    add_body_en(doc, f"{tweet_140} ({len(tweet_140)} characters)", space_after=6, italic=True)

    doc.add_page_break()
    add_heading_en(doc, "Abstract", level=1)
    for prefix, text in abs_parts:
        add_body_en(doc, text, bold_prefix=prefix)

    add_heading_en(doc, "Introduction", level=1)
    for p in intro_paras:
        add_body_en(doc, p)

    add_heading_en(doc, "Methods", level=1)
    for subh, plist in methods_sections:
        add_heading_en(doc, subh, level=2)
        for p in plist:
            add_body_en(doc, p)

    add_heading_en(doc, "Results", level=1)
    for subh, plist in results_sections:
        add_heading_en(doc, subh, level=2)
        for p in plist:
            add_body_en(doc, p)

    add_heading_en(doc, "Discussion", level=1)
    for p in disc_paras:
        add_body_en(doc, p)

    add_heading_en(doc, "Conclusion", level=1)
    for p in concl_paras:
        add_body_en(doc, p)

    add_heading_en(doc, "Declarations", level=1)
    add_body_en(doc, "MIMIC-IV v3.1, eICU-CRD v2.0, NWICU v0.1.0, SICdb v1.0.8, and HiRID v1.1.1 are publicly available, deidentified critical care databases hosted on PhysioNet; institutional review board approval and informed consent were waived by the host institutions. All analyses complied with PhysioNet credentialed data use agreements.", bold_prefix="Ethics approval and consent to participate: ")
    add_body_en(doc, "The authors declare no conflicts of interest.", bold_prefix="Conflicts of interest: ")
    add_body_en(doc, "[Funding sources to be completed by the authors].", bold_prefix="Funding: ")
    add_body_en(doc, "All five databases are accessible via PhysioNet. Reproducible analysis code, fixed EM-GMM derivation parameters, and aggregate tables are provided in the companion open-source repository.", bold_prefix="Availability of data and code: ")
    add_body_en(doc, "[Author contributions to be completed by the authors].", bold_prefix="Author contributions: ")

    doc.add_page_break()
    add_heading_en(doc, "References", level=1)
    for ref in REFERENCES_ICM_33:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2.5)
        p.paragraph_format.left_indent = Inches(0.28)
        p.paragraph_format.first_line_indent = Inches(-0.28)
        r = p.add_run(ref)
        r.font.name = "Times New Roman"
        r.font.size = Pt(9.3)
        r.font.color.rgb = DARK

    # Main Table 1 (1 of 5 Main Display Items): 5-Database Transatlantic Summary
    doc.add_page_break()
    add_heading_en(doc, "Table 1 Transatlantic cohort characteristics, zero-refit structural agreement, prognostic stratification, dynamic trajectories, and overlap-weighted active decongestion across five international ICU databases (N = 194,044)", level=2)
    ow_m = {r["Subtype"]: r for r in s["overlap_weighting_decongestion"] if r["Database"] == "MIMIC-IV"}
    ow_e = {r["Subtype"]: r for r in s["overlap_weighting_decongestion"] if r["Database"] == "eICU-CRD"}
    nw, sic, hir = m5["NWICU"], m5["SICdb"], m5["HiRID"]
    pm = m5["pooled_meta"]
    t1_headers = [
        "Database (Country)", "Analytic N\n(LM-24 h N)", "Indicators\n(CVP %)", "Avg Prob /\nCosine (S0–S3)",
        "S3 Prev.\n(Mort S3 vs S0)", "S3 vs S0\nAdj. OR (95% CI)", "Persist. vs Res. S3\nOR (95% CI) | NRI",
        "OW Decongestion ARD\nS3 vs S0 (SMD=0.000)"
    ]
    t1_rows = [
        ["MIMIC-IV v3.1 (USA, Deriv.)", "50,255\n(29,956)", "10/10\n(25.6%)", "0.800 /\nReference", "22.6%\n(27.5% vs 7.4%)", "2.24 (2.05–2.44)", "2.21 (1.97–2.49)\nNRI +0.317", f"{ow_m['S3']['OW_ARD_pct']:.2f}% (NNT 8)\nvs {ow_m['S0']['OW_ARD_pct']:.2f}% (NNT 18)"],
        ["eICU-CRD v2.0 (USA, 206 Hosp.)", "95,412\n(53,874)", "10/10\n(16.9%)", "0.798 /\n0.934–0.988", "23.0%\n(17.9% vs 4.2%)", "1.83 (1.63–2.04)", "1.57 (1.43–1.73)\nNRI +0.244", f"{ow_e['S3']['OW_ARD_pct']:.2f}% (NNT 26)\nvs {ow_e['S0']['OW_ARD_pct']:.2f}% (NNT 55)"],
        ["NWICU v0.1.0 (USA)", f"{nw['analytic_n']:,}\n({nw['landmark_24h_n']:,})", "7/10*\n(0.0%)", f"{nw['avg_max_post_prob']:.3f} /\n0.945–0.993*", f"20.3%\n({nw['subtypes'][3]['Mort_pct']:.1f}% vs {nw['subtypes'][0]['Mort_pct']:.1f}%)", f"{nw['s3_vs_s0_adj_or']['or']:.2f} ({nw['s3_vs_s0_adj_or']['ci_lo']:.2f}–{nw['s3_vs_s0_adj_or']['ci_hi']:.2f})", f"{nw['persistent_vs_early_resolved_s3_or']['or']:.2f} ({nw['persistent_vs_early_resolved_s3_or']['ci_lo']:.2f}–{nw['persistent_vs_early_resolved_s3_or']['ci_hi']:.2f})\nNRI +{nw['incremental']['D2_vs_D1_NRI']:.3f}", "Not applicable\n(no fluid balance)"],
        ["SICdb v1.0.8 (Austria)", f"{sic['analytic_n']:,}\n({sic['landmark_24h_n']:,})", "10/10\n(47.0%)", f"{sic['avg_max_post_prob']:.3f} /\n0.939–0.988", f"24.1%\n({sic['subtypes'][3]['Mort_pct']:.1f}% vs {sic['subtypes'][0]['Mort_pct']:.1f}%)", f"{sic['s3_vs_s0_adj_or']['or']:.2f} ({sic['s3_vs_s0_adj_or']['ci_lo']:.2f}–{sic['s3_vs_s0_adj_or']['ci_hi']:.2f})", f"{sic['persistent_vs_early_resolved_s3_or']['or']:.2f} ({sic['persistent_vs_early_resolved_s3_or']['ci_lo']:.2f}–{sic['persistent_vs_early_resolved_s3_or']['ci_hi']:.2f})\nNRI +{sic['incremental']['D2_vs_D1_NRI']:.3f}", f"{sic['fluid_hte']['ow_active_decongestion']['S3']['ow_ard_pct']:.2f}% (NNT 15)\nvs +{sic['fluid_hte']['ow_active_decongestion']['S0']['ow_ard_pct']:.2f}%"],
        ["HiRID v1.1.1 (Switzerland)", f"{hir['analytic_n']:,}\n({hir['landmark_24h_n']:,})", "10/10\n(62.6%)", f"{hir['avg_max_post_prob']:.3f} /\n0.944–0.979", f"24.5%\n({hir['subtypes'][3]['Mort_pct']:.1f}% vs {hir['subtypes'][0]['Mort_pct']:.1f}%)", f"{hir['s3_vs_s0_adj_or']['or']:.2f} ({hir['s3_vs_s0_adj_or']['ci_lo']:.2f}–{hir['s3_vs_s0_adj_or']['ci_hi']:.2f})", f"{hir['persistent_vs_early_resolved_s3_or']['or']:.2f} ({hir['persistent_vs_early_resolved_s3_or']['ci_lo']:.2f}–{hir['persistent_vs_early_resolved_s3_or']['ci_hi']:.2f})\nNRI +{hir['incremental']['D2_vs_D1_NRI']:.3f}", f"{hir['fluid_hte']['ow_active_decongestion']['S3']['ow_ard_pct']:.2f}% (NNT 10)\nvs {hir['fluid_hte']['ow_active_decongestion']['S0']['ow_ard_pct']:.2f}% (NNT 18)"],
        ["Pooled Random-Effects (Total)", "194,044\n(111,512)", "5 DBs,\n3 Countries", "Zero-Refit\nTransported", "S3: 20.3%–24.5%", f"{pm['s3_vs_s0_adj_or_5db']['pooled_or']:.2f} ({pm['s3_vs_s0_adj_or_5db']['ci_lo']:.2f}–{pm['s3_vs_s0_adj_or_5db']['ci_hi']:.2f})\nP < 0.0001", f"{pm['persistent_vs_early_resolved_s3_or_5db']['pooled_or']:.2f} ({pm['persistent_vs_early_resolved_s3_or_5db']['ci_lo']:.2f}–{pm['persistent_vs_early_resolved_s3_or_5db']['ci_hi']:.2f})\nP < 0.0001", f"{pm['ow_decongestion_ard_s3_4db']['pooled_est']:.2f}% (NNT 12)\nvs {pm['ow_decongestion_ard_s0_4db']['pooled_est']:.2f}% (NNT 34; 2.9x)"],
    ]
    tbl1 = doc.add_table(rows=1, cols=len(t1_headers))
    style_three_line_table(tbl1, t1_headers, t1_rows, font_size=7.4, zh=False)
    add_body_en(doc, "Primary mortality endpoints: 28-day mortality in MIMIC-IV, NWICU, and SICdb; in-hospital mortality in eICU-CRD; ICU mortality in HiRID. *NWICU lacked CVP, urine output, and net fluid balance (7/10 indicators available); cosine similarities shown are for S0, S2, and S3 (S1 cosine 0.661). LM-24 h: Landmark-24 h cohort (ICU LOS >= 48 h); NRI: Day-2 category-free net reclassification improvement; OW ARD: propensity-score overlap-weighted absolute risk difference for active decongestion (< −0.5 L/day), achieving exact covariate balance (post-weighting SMD = 0.000) in all four fluid-balance databases.", space_after=8, italic=True)

    # Main Figures 1-4 (Items 2-5 of 5 Main Display Items)
    fig_specs = [
        ("Fig1_5DB_Transatlantic_Profiles_and_Validation.png",
         "Fig. 1 Transatlantic zero-refit validation of the four dynamic volume subphenotypes across five North American and European ICU databases (N = 194,044).",
         "a Standardized 10-indicator Z-score derivation centroids in MIMIC-IV (N = 50,255) paired with the zero-refit external centroid cosine similarity matrix across eICU-CRD (USA), NWICU (USA, 7/10 indicators), SICdb (Austria), and HiRID (Switzerland). b Subtype prevalence and mean maximum posterior probabilities across all five databases. c Crude mortality gradients from S0 to S3 across all five international cohorts. d Independent external organ and congestion validators excluded from clustering across the United States and Europe (including MIMIC-IV radiographic pulmonary edema, 7-day AKI/RRT, eICU-CRD APACHE IV, and SICdb 168-h KDIGO AKI, SAPS-3, CRRT, and invasive PAPD)."),
        ("Fig2_5DB_Dynamic_Trajectories_and_Meta.png",
         "Fig. 2 Dynamic Day 1 to Day 2 trajectory phenotypes, five-database random-effects meta-analyses, and incremental prognostic reclassification (landmark-24 h N = 111,512).",
         "a Crude mortality across the four Day 1 to Day 2 trajectory phenotypes in all five databases. b Random-effects forest plot of head-to-head Persistent versus Early-Resolved S3 multivariable adjusted mortality odds ratios across all five databases (pooled OR 2.07 [95% CI 1.70–2.50], P < 0.0001). c Random-effects forest plot of Day-1 S3 versus S0 adjusted mortality odds ratios across all five databases (pooled OR 2.20 [1.54–3.15], P < 0.0001). d Incremental Day-2 category-free NRI (+0.244 to +0.431) and total AUROC gain across all five cohorts."),
        ("Fig3_4DB_Causal_Decongestion_HTE_and_Meta.png",
         "Fig. 3 Nonlinear fluid balance dose-response curves, transatlantic causal overlap-weighted active decongestion meta-analysis (four databases), and sensitivity checks.",
         "a, b Adjusted nonlinear fluid balance dose-response curves (−2.5 to +4.0 L/day, 95% CI bands) across S0–S3 in MIMIC-IV and eICU-CRD. c Four-database causal propensity-score overlap-weighted active decongestion (< −0.5 L/day, all post-weighting SMD = 0.000) contrasting S3 versus S0 across MIMIC-IV, eICU-CRD, SICdb (Austria), and HiRID (Switzerland), with DerSimonian-Laird random-effects pooled estimates (S3 −8.51% [NNT 12] vs S0 −2.92% [NNT 34], 2.91-fold greater benefit). d Multi-threshold negative-balance cutoffs (< 0.0 to < −1.5 L/day) and Landmark-72 h immortal-time verification."),
        ("Fig4_Bolus_Subgroups_and_Robustness.png",
         "Fig. 4 Clean crystalloid bolus responsiveness across three definitions, 10-indicator LOFO ablation, 12-battery methodological sensitivity, and clinical subgroup consistency.",
         "a Pre-bolus-MAP-adjusted odds ratios for clean crystalloid bolus responsiveness (N = 11,570 in MIMIC-IV) across three delta-MAP thresholds (>= 5 mmHg, >= 10%, >= 15%). b Leave-one-feature-out (LOFO) 10-indicator ablation confirming tightly bounded S3 mortality ORs (1.96–2.43) even upon omitting CVP or NT-proBNP. c Twelve-row methodological, alternative-endpoint, and exclusion sensitivity forest plot in MIMIC-IV. d Consistency of S3 versus S0 adjusted mortality across 20 clinical subgroups in MIMIC-IV and eICU-CRD (all P < 0.0001)."),
    ]
    for fname, ftitle, fcap in fig_specs:
        doc.add_page_break()
        add_heading_en(doc, ftitle, level=2)
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(FIG_DIR / fname), width=Inches(6.7))
        add_body_en(doc, fcap, space_after=6, italic=True)

    out_en = ICM_DIR / "01_Manuscript_Dynamic_Volume_Subtypes_ICM_5DB.docx"
    doc.save(out_en)
    return {
        "path": str(out_en),
        "abstract_words_with_labels": abs_words_all,
        "abstract_words_body": abs_words_body,
        "main_text_words": main_words,
        "take_home_words": take_home_words,
        "tweet_chars": len(tweet_140),
        "refs": len(REFERENCES_ICM_33),
        "display_items": 5,
    }


# ==============================================================================
# 2. CHINESE ICM ORIGINAL PAPER (5-Database Transatlantic Version, ZERO Colloquialisms)
# ==============================================================================
def build_icm_chinese_5db(m, s, m5, metrics):
    ow_m = {r["Subtype"]: r for r in s["overlap_weighting_decongestion"] if r["Database"] == "MIMIC-IV"}
    ow_e = {r["Subtype"]: r for r in s["overlap_weighting_decongestion"] if r["Database"] == "eICU-CRD"}
    nw, sic, hir = m5["NWICU"], m5["SICdb"], m5["HiRID"]
    pm = m5["pooled_meta"]

    doc = Document()
    set_doc_defaults_zh(doc)

    p_cat = doc.add_paragraph()
    r_cat = p_cat.add_run("原创论著（ORIGINAL ARTICLE）  |  Intensive Care Medicine 五库跨大西洋验证版中文手稿")
    set_run_font_zh(r_cat, size_pt=10, bold=True, color=NAVY)

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(8)
    rt = p_title.add_run("危重症患者动态容量亚表型与主动去充血治疗效应异质性：一项多中心验证研究")
    set_run_font_zh(rt, size_pt=15.5, bold=True, color=NAVY)

    add_body_zh(doc, "危重症动态容量亚表型与去充血异质性", bold_prefix="简短标题：")
    add_body_zh(doc, "[作者列表待通讯作者补充]", bold_prefix="作者：")
    add_body_zh(doc, "[重症医学科 / 所属机构待补充]", bold_prefix="单位：")
    add_body_zh(doc, "[姓名、通讯地址、电子邮箱、ORCID 待补充]", bold_prefix="通讯作者：")
    add_body_zh(doc, f"对应英文版 ICM 规范核验：摘要 {metrics['abstract_words_with_labels']} 词（严格 ≤ 250 词）；正文 {metrics['main_text_words']:,} 词（严格 ≤ 3,000 词）；正文展示项 5 项（1 张五库主表 + 4 幅五库多面板主图，严格 ≤ 5 项）；参考文献 {metrics['refs']} 篇（ICM 格式）；电子补充材料（ESM：补充方法、附图 E1–E4、附表 E1–E17）。", bold_prefix="ICM 规范指标：")
    add_body_zh(doc, "液体管理；静脉淤血；动态亚表型；治疗效应异质性；倾向评分重叠加权。", bold_prefix="关键词（5 个）：")

    add_heading_zh(doc, "核心启示（Take-home message）", level=2)
    add_body_zh(doc, "基于横跨欧美 3 国 5 大重症数据库共计 194,044 例 ICU 成人患者构建并验证的精确边缘化混合模型，可在无需普遍有创监测的前提下直接利用常规电子病历数据识别四种可复现动态容量亚表型。淤血-心肾亚表型（S3）在第 2 天的持续状态使死亡风险升高至两倍以上，而实现主动去充血（< −0.5 L/day）在 S3 中产生近三倍更大的汇总因果绝对生存获益，为未来去复苏试验提供了可直接落地的电子病历原生富集策略。", space_after=6)

    add_heading_zh(doc, "140 字符简讯（Tweet）", level=2)
    add_body_zh(doc, "欧美 5 大重症数据库 194,044 例患者动态容量亚表型验证：第 2 天持续 S3 使死亡风险升至两倍以上，主动去充血在 S3 带来近三倍因果绝对生存获益。", space_after=6, italic=True)

    doc.add_page_break()
    add_heading_zh(doc, "摘要", level=1)
    add_body_zh(doc, "危重症领域非分层液体临床试验多呈中性结果，其部分原因在于中心静脉压（CVP）与利钠肽的选择性监测限制了床旁表型识别。本研究旨在北美与欧洲五大重症数据库中构建并跨地域验证缺失容忍动态容量亚表型，系统评估第 2 天表型演变、晶体推注反应性及主动去充血的因果治疗效应异质性。", bold_prefix="目的（Purpose）：")
    add_body_zh(doc, "纳入来自美国、奥地利与瑞士 5 个独立重症数据库的 194,044 例首次入 ICU 成人患者（住院时间 ≥ 24 h）：MIMIC-IV v3.1（构建队列，N = 50,255）、eICU-CRD v2.0（美国 206 家医院，N = 95,412）、NWICU v0.1.0（美国，N = 17,190；可用 7/10 项指标）、SICdb v1.0.8（奥地利，N = 14,725）与 HiRID v1.1.1（瑞士，N = 16,462）。基于 10 项标准化容量指标拟合精确边缘化高斯混合模型，并将固定参数零重拟合外推至全部 4 个外部队列及第 2 天特征（Landmark-24 h 队列总计 N = 111,512）。在 4 个含液体平衡记录的数据库中采用重叠加权（OW）绝对风险差（ARD）与随机效应模型汇总主动去充血（< −0.5 L/day）效应。", bold_prefix="方法（Methods）：")
    add_body_zh(doc, "四种亚表型（S0 正常容量型、S1 高排/去淤血型、S2 血管舒张型、S3 淤血-心肾型）在欧美队列中零重拟合高度复现（完整队列及 NWICU S0/S2/S3 质心余弦相似度 0.934–0.993）。S3 具有最高死亡风险（5 库随机效应汇总调整 OR 2.20 [95% CI 1.54–3.15]，P < 0.0001）、肺水肿发生率（41.2%）与 CRRT 需求（SICdb 16.9% vs 1.0%）。第 2 天持续 S3 较早期缓解 S3 使死亡风险升至两倍以上（5 库汇总 OR 2.07 [1.70–2.50]；第 2 天无分类 NRI +0.244 至 +0.431）。S2（OR 0.63）与 S3（OR 0.72）的晶体推注反应性显著钝化。在精确协变量平衡（所有 SMD = 0.000）下，主动去充血在 S3 中带来 2.9 倍更大的汇总因果 OW 生存获益（−8.51% [−13.31% 至 −3.71%]，NNT 12 vs S0 −2.92% [−5.77% 至 −0.08%]，NNT 34）。", bold_prefix="结果（Results）：")
    add_body_zh(doc, "缺失容忍动态容量亚表型分型可在北美与欧洲 ICU 间实现零重拟合跨地域泛化；第 2 天表型持续状态主导死亡风险，且 S3 亚表型自主去充血获得的因果绝对生存获益接近正常容量亚表型的三倍。", bold_prefix="结论（Conclusion）：")

    add_heading_zh(doc, "引言", level=1)
    add_body_zh(doc, "静脉液体治疗是重症医学领域应用最为广泛的干预措施之一，但其治疗窗相对狭窄。近二十年的观察性队列研究一致表明，累积正液体平衡与急性肾损伤（AKI）、机械通气时间延长及超额死亡密切相关[1–5]。然而，比较感染性休克中统一非分层限制性与标准或开放性液体方案的多中心随机对照试验（RCT）——包括 CLASSIC 与 CLOVERS 试验——均未显示总体死亡率降低[6, 7]；急性肺损伤保守液体管理试验（FACTT）虽增加了无呼吸机天数，但未降低 60 天死亡率[1]。系统评价与 RADAR-2 先导试验同样证实主动去复苏能够降低累积液体平衡，但也凸显了临床尚未解决的核心问题，即如何精准识别能够从主动液体清除中获得实质性生存获益的危重症人群[8–11]。")
    add_body_zh(doc, "非分层液体临床试验呈中性结果的主要原因在于危重症群体存在显著的生理异质性。传统血流动力学框架侧重于液体反应性——即增加前负荷后每搏输出量是否随之提升——并证实静态中心静脉压（CVP）对液体反应性的预测效能有限[12–14]。近年来，液体耐受与全身静脉淤血理念进一步指出，即使患者仍保留前负荷反应性，静脉充盈压升高依然会损害肾脏与内脏灌注并诱发器官功能障碍[15–20]。床旁多普勒超声评分体系如静脉过负荷超声评分（VExUS）可在床旁定量评估全身静脉淤血[16–18]，但结构化超声参数在常规电子病历（EHR）中记录率极低，限制了其在人群尺度表型分型与试验预测性富集中的推广应用。")
    add_body_zh(doc, "无监督亚表型分型已在急性呼吸窘迫综合征（ARDS）与脓毒症中识别出具有治疗效应异质性（HTE）的可复现临床亚表型[21–23]，包括 FACTT 试验中对随机液体管理策略的差异化死亡反应[21]。然而，将传统聚类算法应用于常规 ICU 容量指标面临两项主要方法学障碍：（1）专科淤血标志物存在显著的选择性非随机缺失（CVP 与利钠肽经常缺测），致使完全病例剔除法排除了绝大多数危重症患者，而常规数据填补易扭曲未观测区间的极值分布；（2）静态单时间点聚类忽略了患者自复苏期（第 1 天）向稳定与清除期（第 2 天）的动态生理演进[10, 23]。此外，正如《预测性治疗效应异质性方法声明》（PATH Statement）[24]所指出，仅在乘性比值比（OR）尺度评估 HTE 可能掩盖高危淤血患者在绝对风险降低方面的临床决定性差异。")
    add_body_zh(doc, "为克服上述局限并建立跨大西洋可迁移性证据，本研究基于美国、奥地利与瑞士 5 个独立重症数据库共计 194,044 例危重症成人患者，构建并外部验证了基于精确边缘化期望最大化高斯混合模型（EM-GMM）的缺失容忍动态容量亚表型框架，重点检验四项预设假设：（1）缺失容忍分型可在不同国家医疗体系及结构性指标缺失条件下实现零重拟合复现；（2）第 1 天至第 2 天亚表型演变较基线病情严重度提供显著增量预后价值；（3）不同亚表型对清洁晶体液推注呈现差异化血流动力学反应性；（4）主动去充血在北美与欧洲队列的淤血-心肾亚表型中均产生显著更大的因果绝对生存获益。")

    add_heading_zh(doc, "方法", level=1)
    add_heading_zh(doc, "研究设计、跨大西洋数据来源与纳入标准", level=2)
    add_body_zh(doc, "本研究为回顾性跨大西洋多中心队列研究，严格遵循 TRIPOD+AI 声明[31]及 STROBE 规范撰写。模型构建基于美国贝斯以色列女执事医疗中心的 MIMIC-IV v3.1 数据库（N = 50,255）[25]；零重拟合外部验证覆盖 3 个国家的 4 个独立数据库：eICU-CRD v2.0（美国 206 家医院，N = 95,412）[26]、NWICU v0.1.0（美国西北大学医学中心，N = 17,190）[27]、SICdb v1.0.8（奥地利萨尔茨堡大学医院，N = 14,725）[28]以及 HiRID v1.1.1（瑞士伯尔尼大学医院，N = 16,462）[29]，总计纳入 194,044 例患者。全部数据库均为托管于 PhysioNet 的公开去标识化重症数据资源，获宿主机构伦理审查及患者知情同意豁免，全部分析均符合 PhysioNet 认证数据使用协议。")
    add_body_zh(doc, "在全部 5 个数据库中统一纳入首次入 ICU 的成人患者（年龄 ≥ 18 岁）、ICU 住院时间 ≥ 24 h 且第 1 天具备 ≥ 3 项观测容量指标者（在 MIMIC-IV 与 eICU-CRD 中同步排除入科前终末期肾病及维持性透析者）。针对第 1 天至第 2 天动态演变及 24 h 后液体 HTE 分析，界定 Landmark-24 h 队列为入 ICU 后存活且在院 ≥ 48 h 且具备 ≥ 2 项第 2 天观测指标的患者（总计 N = 111,512：MIMIC-IV 29,956 例、eICU-CRD 53,874 例、NWICU 9,916 例、SICdb 9,044 例、HiRID 8,722 例）。")

    add_heading_zh(doc, "变量标准化与精确边缘化 EM-GMM", level=2)
    add_body_zh(doc, "分别提取第 1 天（0–24 h）与第 2 天（24–48 h）覆盖五大病理生理维度的 10 项常规临床指标：中心静脉充盈压（中位 CVP，mmHg）、心房牵张标志物（MIMIC-IV、NWICU、SICdb 与 HiRID 为 NT-proBNP；eICU-CRD 为 BNP）、全身灌注压（中位 MAP，mmHg）、组织低灌注（最高乳酸，mmol/L）、肾脏滤过与淤血（最高血肌酐，mg/dL；BUN/肌酐比值，欧洲数据库按标准换算系数将尿素转为 BUN：SICdb 尿素 [mg/dL]/2.1428，HiRID 尿素 [mmol/L]×2.801）、血液稀释与毛细血管渗漏（最低血细胞比容，% 或 HiRID 中以血红蛋白 [g/L]×0.3 换算；最低血清白蛋白，g/dL）以及肾脏排泄与容量负荷（24 h 尿量/总出量，mL/kg/h；24 h 净液体平衡，mL/kg）。右偏态标志物经 log1p 变换并在第 1 与 99 百分位缩尾，按队列内 Z 标准化实现检测平台对齐；第 2 天特征严格沿用第 1 天队列参数缩放。值得指出的是，NWICU 结构性缺失 CVP、尿量与净液体平衡（可用 7/10 项指标），恰好提供了真实世界结构性缺失压力测试场景。")
    add_body_zh(doc, "为在临床异质性缺失条件下直接完成聚类而不进行完全病例剔除或填补，本研究构建了精确边缘化对角 EM-GMM[30]（数学推导详见电子补充材料 [ESM] 补充方法）。在 E 步中，针对每位患者解析积分消去未观测维度，仅于已观测指标子集上计算各组分对数边缘似然；在 M 步中，各特征的组分均值与方差仅基于观测到该特征的患者按后验归属概率加权更新。在 MIMIC-IV 中拟合 K = 2 至 6 候选模型，综合 BIC 拐点、标准化熵、平均最大后验概率、最小亚型占比（≥ 10%）及 5×80% 自助法调整兰德指数（ARI）选定最优 K。随后将固定 MIMIC-IV 参数零重拟合外推至全部 4 个外部数据库及第 2 天队列，并以平均后验概率及可用指标上的质心余弦相似度评价外部结构可迁移性。")

    add_heading_zh(doc, "临床结局、动态轨迹、因果液体 HTE 与随机效应荟萃分析", level=2)
    add_body_zh(doc, "主要死亡结局为 28 天死亡率（MIMIC-IV、NWICU、SICdb）、院内死亡率（eICU-CRD）及 ICU 死亡率（HiRID）。独立于聚类之外的跨洲外部验证指标包括：MIMIC-IV 第 1 天胸片肺水肿（N = 36,133）、7 天 KDIGO AKI 与 RRT；eICU-CRD APACHE IV 与 PaO2/FiO2；以及 SICdb SAPS-3 评分、168 h KDIGO AKI、连续性肾脏替代治疗（CRRT）与有创肺动脉舒张压（PAPD）。")
    add_body_zh(doc, "在 Landmark-24 h 队列中将患者划分为四种第 1 天至第 2 天轨迹表型：持续非淤血型（参照组）、早期缓解型 S3、新发 S3 型与持续 S3 型。多因素 Logistic 回归依据各库可用基线信息校正人口学特征、合并症、病情严重度评分与器官支持（MIMIC-IV 校正年龄、性别、ICU 类型、心衰、CKD、肝病、脓毒症、休克、升压药与有创机械通气；eICU-CRD 校正年龄、性别、心脏 ICU、脓毒症、APACHE IV、升压药与有创机械通气并采用医院聚类稳健标准误；NWICU 校正年龄、性别、脓毒症、心衰与 CKD；SICdb 校正年龄、性别、脓毒症、SAPS-3 与第 1 天升压药；HiRID 校正年龄、性别、第 1 天升压药与第 1 天有创机械通气）。通过 AUROC 与第 2 天无分类净重分类改善指数（NRI）评价增量预后效能。")
    add_body_zh(doc, "依据 PATH 规范[24]，在全部 4 个具备 24 h 后液体平衡记录的数据库（MIMIC-IV、eICU-CRD、SICdb、HiRID）中评估连续净液体平衡（+1 L/day 及非线性样条曲线）、主动去充血（< −0.5 L/day）与未以负平衡为条件的 24–48 h 呋塞米暴露的 HTE，同时报告乘性 OR、边缘标准化 ARD 以及在各亚型内实现精确协变量平衡（加权后标准化均数差 SMD = 0.000）的倾向评分重叠加权（OW）因果 ARD[32]。采用 DerSimonian-Laird 随机效应模型对跨数据库效应估计进行荟萃汇总。并在 MIMIC-IV 与 eICU-CRD 中进一步完成清洁等渗晶体推注反应性（N = 11,570）及 10 项敏感性分析体系（后验阈值、替代算法、10 指标逐一剔除消融 LOFO、多阈值负平衡、Landmark-72 h 存活者限定、跨 ICU 单元可迁移性与 VanderWeele-Ding E-value[33]；详见 ESM 附图 E1–E4、附表 E3–E17）。")

    add_heading_zh(doc, "结果", level=1)
    add_heading_zh(doc, "跨大西洋队列特征、最优模型与零重拟合外部验证", level=2)
    add_body_zh(doc, "共纳入来自 3 个国家 5 个重症数据库的 194,044 例危重症成人患者：MIMIC-IV 50,255 例、eICU-CRD 206 家医院 95,412 例、NWICU 17,190 例、SICdb 14,725 例与 HiRID 16,462 例。在具备完整指标的数据库中核心生理参数覆盖率超过 85%，而 CVP 覆盖率跨库分布于 0.0%（NWICU）、16.9%（eICU-CRD）、25.6%（MIMIC-IV）、47.0%（SICdb）至 62.6%（HiRID），利钠肽覆盖率为 1.2%–15.0%（ESM 附表 E2）。在 MIMIC-IV 中评估 K = 2 至 6（ESM 附图 E1），K = 4 为最优解（BIC 959,881.1；标准化熵 0.638；平均最大后验概率 0.800；5×80% 自助法稳定性最高，ARI = 0.732，高于 K = 3 的 0.686 与 K = 5 的 0.610）。")
    add_body_zh(doc, "构建队列识别的四种亚表型——S0 正常容量/代偿型（31.0%）、S1 高排/去淤血型（13.3%）、S2 血管舒张/血液稀释型（33.2%）与 S3 淤血-心肾/低灌注型（22.6%）——在北美与欧洲外部队列中零重拟合高度复现（表 1、图 1a–b）。在全部 3 个完整 10 指标外部数据库中，平均最大后验概率达 0.785–0.810，S0–S3 质心余弦相似度介于 0.934–0.988（eICU-CRD 0.934–0.988；SICdb 0.939–0.988；HiRID 0.944–0.979），S3 占比稳定在 22.9%–24.5%。在结构性缺失 CVP、尿量与净液体平衡的 NWICU（7/10 项指标）中，零重拟合投影仍以 0.945–0.993 的余弦相似度精准保留 S0、S2 与 S3（S3 占比 20.3%；平均后验概率 0.712），仅 S1 因核心界定指标为尿量与负液体平衡而收缩至 3.8%（余弦相似度 0.661）。")
    add_body_zh(doc, "在全部 5 个数据库中，S3 均一致识别最高危人群（图 1c–d、图 2c）：S3 与 S0 粗死亡率分别为 MIMIC-IV 27.5% vs 7.4%、eICU-CRD 17.9% vs 4.2%、NWICU 22.8% vs 5.8%、SICdb 21.2% vs 4.2%、HiRID 15.6% vs 6.8%。多因素校正后 S3 相对 S0 的死亡 OR 在全部 5 个队列均具显著统计学意义（MIMIC-IV 2.24 [2.05–2.44]；eICU-CRD 1.83 [1.63–2.04]；NWICU 4.48 [3.89–5.16]；SICdb 2.24 [1.85–2.70]；HiRID 1.26 [1.07–1.47]），5 库随机效应汇总 OR 为 2.20（95% CI 1.54–3.15，P < 0.0001）。在独立外部器官验证指标上（图 1d），S3 在欧美队列均表现出显著多器官淤血与肾损伤：MIMIC-IV 胸片肺水肿（41.2% vs 23.5%）、7 天 AKI（59.1% vs 21.1%；2–3 期重度 AKI OR 5.79）与 7 天 RRT（8.5% vs 0.2%；OR 13.36）；eICU-CRD APACHE IV（69 vs 43）与 PaO2/FiO2（150 vs 188 mmHg）；SICdb SAPS-3（55.0 vs 39.0）、168 h KDIGO AKI（77.8% vs 46.5%）、CRRT 使用率（16.9% vs 1.0%，达 17.7 倍）及有创 PAPD（20.9 vs 17.6 mmHg）。")

    add_heading_zh(doc, "五大数据库第 1 天至第 2 天动态表型演变", level=2)
    add_body_zh(doc, "在横跨 5 个数据库共计 111,512 例 Landmark-24 h 患者中，35.0%–49.7% 的第 1 天 S3 患者于第 2 天脱离淤血表型（MIMIC-IV 44.2%、eICU-CRD 38.0%、NWICU 35.0%、SICdb 49.7%、HiRID 44.2%）。在全部 5 个队列中，早期缓解型 S3 死亡率显著低于持续型 S3，且在 eICU-CRD（OR 1.04，P = 0.42）与 SICdb（OR 1.19，P = 0.12）中校正风险回归至持续非淤血组基线水平（图 2a、ESM 附表 E1）。")
    add_body_zh(doc, "在头对头比较中，持续型 S3 较早期缓解型 S3 在每一个数据库中均显著增加校正死亡风险（图 2b）：MIMIC-IV OR 2.21（1.97–2.49）、eICU-CRD OR 1.57（1.43–1.73）、NWICU OR 2.03（1.63–2.54）、SICdb OR 2.35（1.88–2.94）与 HiRID OR 2.39（1.89–3.04；均 P < 0.0001），5 库随机效应汇总 OR 达 2.07（95% CI 1.70–2.50，P < 0.0001）。纳入第 2 天亚表型在全部 5 个数据库中均显著改善区分度与风险重分类，第 2 天无分类 NRI 介于 +0.244（eICU-CRD）、+0.291（NWICU）、+0.317（MIMIC-IV）、+0.330（HiRID）至 +0.431（SICdb；图 2d）。")

    add_heading_zh(doc, "跨大西洋因果液体治疗异质性与晶体推注反应性", level=2)
    add_body_zh(doc, "连续液体平衡剂量-反应曲线在 MIMIC-IV 与 eICU-CRD 各亚表型中均呈陡峭单调上升（图 3a–b）；在 SICdb 中，第 2 天净液体平衡每增加 +1 L/day 选择性升高 S3 死亡风险（OR 1.17 [1.12–1.23]，ARD +1.83%，P < 0.0001），而对 S0 无显著影响（OR 0.97，P = 0.63；交互 ROR 1.201，P = 0.0024）。")
    add_body_zh(doc, "在全部 4 个含液体平衡记录的数据库中，各亚型内倾向评分重叠加权均实现精确协变量平衡（加权后全部 SMD = 0.000；ESM 附图 E3、附表 E1），一致证实主动去充血（< −0.5 L/day）在 S3 中带来显著更大的因果绝对生存获益（图 3c）：MIMIC-IV OW ARD −13.22%（95% CI −15.24% 至 −11.20%，NNT 8）vs −5.53%（NNT 18）；eICU-CRD −3.83%（−6.06% 至 −1.60%，NNT 26）vs −1.81%（NNT 55）；SICdb −6.74%（−11.88% 至 −1.59%，NNT 15）vs +2.67%（−1.14% 至 +6.48%，呈质性交叉且边际交互 ROR 0.304，P = 0.0012）；HiRID −9.89%（−12.52% 至 −7.25%，NNT 10）vs −5.55%（−7.73% 至 −3.37%，NNT 18）。4 库随机效应荟萃分析显示，S3 汇总因果 OW ARD 为 −8.51%（95% CI −13.31% 至 −3.71%，P = 0.0005；推算汇总 NNT 12），而 S0 为 −2.92%（95% CI −5.77% 至 −0.08%，P = 0.044；汇总 NNT 34），S3 的绝对生存获益达 S0 的 2.91 倍。S3 的超额获益在四个负平衡阈值（< 0.0 至 < −1.5 L/day）及 Landmark-72 h 存活者检验中均保持稳健（图 3d）。未以负平衡为条件的 24–48 h 呋塞米暴露在 MIMIC-IV（S3 OR 1.000）、eICU-CRD（0.932）与 SICdb（0.986，P = 0.93）均呈中性，仅在利尿剂使用与主动负平衡高度重合的 HiRID 中伴随死亡率降低（OR 0.404）。")
    add_body_zh(doc, "在 MIMIC-IV 11,570 例无同期升压药加量的清洁等渗晶体推注事件中，校正推注前 MAP 后，S2 与 S3 在全部三种定义下均呈现一致的反应钝化（图 4a）：ΔMAP ≥ 10%（S2 OR 0.630 [0.560–0.708]；S3 OR 0.723 [0.633–0.827]）、≥ 5 mmHg（0.648；0.745）与 ≥ 15%（0.569；0.689；均 P < 0.0001）。")

    add_heading_zh(doc, "10 大维度敏感性与跨单元可迁移性审计", level=2)
    add_body_zh(doc, "在 MIMIC-IV 与 eICU-CRD 中完成的全部 10 项敏感性分析一致验证了结论稳健性（图 4b–d、ESM 附图 E3–E4、附表 E9–E16）：（1）无 CVP 监测患者仍保留陡峭 S3 相对 S0 死亡梯度（MIMIC-IV 27.5% vs 8.2%；eICU-CRD 15.3% vs 3.9%），且校正观测指标数与 CVP 可及性后 OR 偏移 < 1.6%；（2）10 指标 LOFO 消融中剔除 CVP（OR 2.275）或 NT-proBNP（2.274）不影响 S3 风险估计（全部单特征剔除后 OR 紧缩于 1.964–2.430；图 4b）；（3）提高后验置信度阈值使 S3 风险单调增强（MIMIC-IV OR 2.238 → P_max ≥ 0.90 时达 2.664）；（4）中位数填补 k-means（2.293）、≥ 8 项指标子集（3.337）、K = 3（2.259）、K = 5（2.571）、院内死亡（2.111）、Landmark-72 h 存活者（1.677）、排除 CKD（2.429）及排除心脏/CVICU（1.978）均一致支持 S3 超额风险（图 4c）；（5）S3 在 11 类 ICU 单元中的 10 类及全部 20 个临床亚组均显著预测更高死亡率（均 P < 0.0001；图 4d），E-value 为 1.65–2.36。")

    add_heading_zh(doc, "讨论", level=1)
    add_body_zh(doc, "在涵盖美国、奥地利与瑞士 5 个独立重症数据库共计 194,044 例危重症成人患者的跨大西洋研究中，精确边缘化 EM-GMM 直接利用常规 EHR 数据稳定识别出四种可复现、缺失容忍的动态容量亚表型，无需普遍有创监测或完全病例剔除。三项核心发现对床旁液体管理及临床试验设计具有直接转化价值。")
    add_body_zh(doc, "首先，该框架打通了床旁静脉淤血超声评估（如 VExUS）[16–18]与大规模国际 EHR 表型分型之间的路径。通过对五大生理维度的未观测变量实施解析边缘化[30]，固定 MIMIC-IV 参数零重拟合外推至美国 206 家医院及两家欧洲大学医院 ICU 时质心余弦相似度均超过 93%，即便在结构性缺失 CVP、尿量与液体平衡的 NWICU 中仍以 0.945 余弦相似度精准识别 S3。跨洲独立器官验证指标——包括 MIMIC-IV 胸片肺水肿（41.2%）与重度 AKI（OR 5.79），以及奥地利 SICdb 中 17.7 倍升高的 CRRT 需求与升高的有创肺动脉舒张压（20.9 mmHg）——共同证实 S3 反映了真实的心肾静脉淤血病理生理表型[19, 20]。")
    add_body_zh(doc, "其次，覆盖 111,512 例患者的 Landmark-24 h 动态分析确立了第 2 天再评估作为跨地域通用的关键预后节点。35%–50% 的第 1 天 S3 患者在 48 h 内实现缓解，而持续型 S3 在全部 5 个数据库中均使校正死亡风险升至两倍以上（汇总 OR 2.07；第 2 天 NRI +0.244 至 +0.431）。该结果将脓毒症生命体征动态轨迹研究[23]拓展至全身容量状态维度，为四阶段 ROSE 液体管理理念[10]在 24–48 h 降阶梯窗口提供了跨洲大样本定量依据。")
    add_body_zh(doc, "第三，跨大西洋重叠加权 HTE 分析阐明了非分层液体 RCT 屡呈中性结果的原因[1, 6–9, 21, 24, 32]。在 4 个欧美数据库中实现精确协变量平衡（SMD = 0.000）后，主动去充血（< −0.5 L/day）在 S3 中的汇总因果绝对生存获益达 S0 的 2.91 倍（−8.51% [NNT 12] vs −2.92% [NNT 34]），既涵盖 MIMIC-IV、eICU-CRD 与 HiRID 中的加性绝对获益放大，也体现为 SICdb 中的质性交互（S3 显著获益而 S0 呈潜在不利趋势，交互 P = 0.0012）。相反，未以负平衡为条件的呋塞米暴露在 4 个数据库中的 3 个呈中性关联，提示单纯处方利尿剂而未实现负液体平衡并不能改善生存。结合 S2 与 S3 均表现为晶体推注反应钝化的发现，统一非分层限制液体策略必然稀释获益：S2 血管舒张型反映血管麻痹，应侧重早期血管活性药物滴定；而 S3 淤血-心肾型则是规范化去复苏临床试验[9, 19]最具绝对获益潜力的核心富集人群。")
    add_body_zh(doc, "本研究存在若干局限性。首先，尽管实施了精确重叠加权（SMD = 0.000）、Landmark-72 h 限定、1.65–2.36 的 E-value 检验[33]及 5 库跨洲验证，观察性数据仍难以完全排除残余未测量混杂。其次，各数据库在死亡随访窗口（28 天、院内、ICU）、病情严重度评分体系及液体入量记录精细度上存在固有差异，这解释了随机效应汇总中的统计异质性（I²），但也进一步凸显了方向与临床效应的跨国稳健性。第三，本研究缺乏前瞻性床旁超声心动图与 VExUS 多普勒指标，未来应开展将 EHR 原生 S3 概率与床旁超声联合的前瞻性干预验证。")

    add_heading_zh(doc, "结论", level=1)
    add_body_zh(doc, "在涵盖北美与欧洲 5 大重症数据库共计 194,044 例危重症成人患者中，缺失容忍精确边缘化 EM-GMM 可在无需完全病例剔除的前提下零重拟合识别四种可复现动态容量亚表型。第 2 天持续状态使死亡风险升至两倍以上，S2 与 S3 晶体推注反应钝化，且主动去充血（< −0.5 L/day）在 S3 中带来近三倍更大的汇总因果绝对生存获益，为个体化液体管理与未来去复苏临床试验提供了可直接部署的电子病历原生富集框架。")

    add_heading_zh(doc, "声明", level=1)
    add_body_zh(doc, "MIMIC-IV v3.1、eICU-CRD v2.0、NWICU v0.1.0、SICdb v1.0.8 与 HiRID v1.1.1 均为托管于 PhysioNet 的公开去标识化重症数据库，相关宿主机构已豁免伦理审批及知情同意；全部分析遵循 PhysioNet 认证数据使用协议。", bold_prefix="伦理审批与知情同意：")
    add_body_zh(doc, "所有作者声明无利益冲突。", bold_prefix="利益冲突：")
    add_body_zh(doc, "[基金资助信息待作者补充]。", bold_prefix="基金资助：")
    add_body_zh(doc, "全部 5 个数据库均可经 PhysioNet 认证申请获取；可复现分析代码、固定 EM-GMM 衍生参数与汇总表已提供于配套开源仓库。", bold_prefix="数据与代码可用性：")
    add_body_zh(doc, "[作者具体贡献待作者补充]。", bold_prefix="作者贡献：")

    doc.add_page_break()
    add_heading_zh(doc, f"参考文献（{len(REFERENCES_ICM_33)} 篇，ICM 格式）", level=1)
    for ref in REFERENCES_ICM_33:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2.5)
        p.paragraph_format.left_indent = Inches(0.28)
        p.paragraph_format.first_line_indent = Inches(-0.28)
        r = p.add_run(ref)
        set_run_font_zh(r, size_pt=8.8, color=DARK)

    # 表 1（5 库主表）
    doc.add_page_break()
    add_heading_zh(doc, "表 1 欧美五大重症数据库（N = 194,044）队列特征、零重拟合结构一致性、预后分层、动态轨迹与重叠加权主动去充血汇总", level=2)
    t1_headers = [
        "数据库（国家）", "分析例数\n(LM-24h)", "可用指标\n(CVP %)", "后验概率 /\n余弦相似度",
        "S3 占比\n(死亡 S3 vs S0)", "S3 vs S0\n调整 OR (95% CI)", "持续 vs 缓解 S3\nOR (95% CI) | NRI",
        "OW 去充血 ARD\nS3 vs S0 (SMD=0)"
    ]
    t1_rows = [
        ["MIMIC-IV v3.1（美国，构建）", "50,255\n(29,956)", "10/10\n(25.6%)", "0.800 /\n构建基准", "22.6%\n(27.5% vs 7.4%)", "2.24 (2.05–2.44)", "2.21 (1.97–2.49)\nNRI +0.317", f"{ow_m['S3']['OW_ARD_pct']:.2f}% (NNT 8)\nvs {ow_m['S0']['OW_ARD_pct']:.2f}% (NNT 18)"],
        ["eICU-CRD v2.0（美国 206 院）", "95,412\n(53,874)", "10/10\n(16.9%)", "0.798 /\n0.934–0.988", "23.0%\n(17.9% vs 4.2%)", "1.83 (1.63–2.04)", "1.57 (1.43–1.73)\nNRI +0.244", f"{ow_e['S3']['OW_ARD_pct']:.2f}% (NNT 26)\nvs {ow_e['S0']['OW_ARD_pct']:.2f}% (NNT 55)"],
        ["NWICU v0.1.0（美国）", f"{nw['analytic_n']:,}\n({nw['landmark_24h_n']:,})", "7/10*\n(0.0%)", f"{nw['avg_max_post_prob']:.3f} /\n0.945–0.993*", f"20.3%\n({nw['subtypes'][3]['Mort_pct']:.1f}% vs {nw['subtypes'][0]['Mort_pct']:.1f}%)", f"{nw['s3_vs_s0_adj_or']['or']:.2f} ({nw['s3_vs_s0_adj_or']['ci_lo']:.2f}–{nw['s3_vs_s0_adj_or']['ci_hi']:.2f})", f"{nw['persistent_vs_early_resolved_s3_or']['or']:.2f} ({nw['persistent_vs_early_resolved_s3_or']['ci_lo']:.2f}–{nw['persistent_vs_early_resolved_s3_or']['ci_hi']:.2f})\nNRI +{nw['incremental']['D2_vs_D1_NRI']:.3f}", "不适用\n（无液体平衡）"],
        ["SICdb v1.0.8（奥地利）", f"{sic['analytic_n']:,}\n({sic['landmark_24h_n']:,})", "10/10\n(47.0%)", f"{sic['avg_max_post_prob']:.3f} /\n0.939–0.988", f"24.1%\n({sic['subtypes'][3]['Mort_pct']:.1f}% vs {sic['subtypes'][0]['Mort_pct']:.1f}%)", f"{sic['s3_vs_s0_adj_or']['or']:.2f} ({sic['s3_vs_s0_adj_or']['ci_lo']:.2f}–{sic['s3_vs_s0_adj_or']['ci_hi']:.2f})", f"{sic['persistent_vs_early_resolved_s3_or']['or']:.2f} ({sic['persistent_vs_early_resolved_s3_or']['ci_lo']:.2f}–{sic['persistent_vs_early_resolved_s3_or']['ci_hi']:.2f})\nNRI +{sic['incremental']['D2_vs_D1_NRI']:.3f}", f"{sic['fluid_hte']['ow_active_decongestion']['S3']['ow_ard_pct']:.2f}% (NNT 15)\nvs +{sic['fluid_hte']['ow_active_decongestion']['S0']['ow_ard_pct']:.2f}%"],
        ["HiRID v1.1.1（瑞士）", f"{hir['analytic_n']:,}\n({hir['landmark_24h_n']:,})", "10/10\n(62.6%)", f"{hir['avg_max_post_prob']:.3f} /\n0.944–0.979", f"24.5%\n({hir['subtypes'][3]['Mort_pct']:.1f}% vs {hir['subtypes'][0]['Mort_pct']:.1f}%)", f"{hir['s3_vs_s0_adj_or']['or']:.2f} ({hir['s3_vs_s0_adj_or']['ci_lo']:.2f}–{hir['s3_vs_s0_adj_or']['ci_hi']:.2f})", f"{hir['persistent_vs_early_resolved_s3_or']['or']:.2f} ({hir['persistent_vs_early_resolved_s3_or']['ci_lo']:.2f}–{hir['persistent_vs_early_resolved_s3_or']['ci_hi']:.2f})\nNRI +{hir['incremental']['D2_vs_D1_NRI']:.3f}", f"{hir['fluid_hte']['ow_active_decongestion']['S3']['ow_ard_pct']:.2f}% (NNT 10)\nvs {hir['fluid_hte']['ow_active_decongestion']['S0']['ow_ard_pct']:.2f}% (NNT 18)"],
        ["随机效应荟萃汇总（合计）", "194,044\n(111,512)", "5 数据库\n3 个国家", "零重拟合\n跨洲外推", "S3: 20.3%–24.5%", f"{pm['s3_vs_s0_adj_or_5db']['pooled_or']:.2f} ({pm['s3_vs_s0_adj_or_5db']['ci_lo']:.2f}–{pm['s3_vs_s0_adj_or_5db']['ci_hi']:.2f})\nP < 0.0001", f"{pm['persistent_vs_early_resolved_s3_or_5db']['pooled_or']:.2f} ({pm['persistent_vs_early_resolved_s3_or_5db']['ci_lo']:.2f}–{pm['persistent_vs_early_resolved_s3_or_5db']['ci_hi']:.2f})\nP < 0.0001", f"{pm['ow_decongestion_ard_s3_4db']['pooled_est']:.2f}% (NNT 12)\nvs {pm['ow_decongestion_ard_s0_4db']['pooled_est']:.2f}% (NNT 34; 2.9倍)"],
    ]
    tbl1 = doc.add_table(rows=1, cols=len(t1_headers))
    style_three_line_table(tbl1, t1_headers, t1_rows, font_size=7.3, zh=True)
    add_body_zh(doc, "主要死亡结局：MIMIC-IV、NWICU、SICdb 为 28 天死亡率；eICU-CRD 为院内死亡率；HiRID 为 ICU 死亡率。*NWICU 结构性缺失 CVP、尿量与净液体平衡（可用 7/10 项指标），表中余弦相似度为 S0、S2 与 S3 范围（S1 为 0.661）。LM-24h：Landmark-24 h 队列（ICU 住院 ≥ 48 h）；OW ARD：主动去充血（< −0.5 L/day）倾向评分重叠加权绝对风险差，4 个含液体平衡数据库加权后均实现精确协变量平衡（SMD = 0.000）。", space_after=8, italic=True)

    fig_specs_zh = [
        ("Fig1_5DB_Transatlantic_Profiles_and_Validation.png",
         "图 1 欧美五大重症数据库（N = 194,044）四大动态容量亚表型的零重拟合跨大西洋验证。",
         "a MIMIC-IV 构建队列（N = 50,255）10 项指标 Z-score 质心热图及 eICU-CRD（美国）、NWICU（美国，7/10 项指标）、SICdb（奥地利）与 HiRID（瑞士）零重拟合质心余弦相似度矩阵；b 五大数据库亚表型分布与平均最大后验概率；c 五大国际队列 S0 至 S3 粗死亡率梯度；d 独立于聚类之外的欧美跨洲器官与淤血验证指标（MIMIC-IV 肺水肿、7 天 AKI/RRT、eICU APACHE IV 及 SICdb 168 h KDIGO AKI、SAPS-3、CRRT 与有创 PAPD）。"),
        ("Fig2_5DB_Dynamic_Trajectories_and_Meta.png",
         "图 2 五大数据库第 1 天至第 2 天动态轨迹表型、随机效应荟萃分析与增量预后重分类（Landmark-24 h N = 111,512）。",
         "a 五大数据库四种第 1 天至第 2 天轨迹表型粗死亡率；b 持续型 S3 相对早期缓解型 S3 头对头多因素调整死亡 OR 的 5 库随机效应森林图（汇总 OR 2.07 [95% CI 1.70–2.50]，P < 0.0001）；c 第 1 天 S3 相对 S0 多因素调整死亡 OR 的 5 库随机效应森林图（汇总 OR 2.20 [1.54–3.15]，P < 0.0001）；d 五大数据库第 2 天无分类 NRI（+0.244 至 +0.431）与总 ΔAUROC 增量。"),
        ("Fig3_4DB_Causal_Decongestion_HTE_and_Meta.png",
         "图 3 非线性液体平衡剂量-反应曲线、跨大西洋 4 库因果重叠加权主动去充血荟萃分析与敏感性验证。",
         "a、b MIMIC-IV 与 eICU-CRD 中 S0–S3 在 −2.5 至 +4.0 L/day 液体平衡区间的调整后非线性剂量-反应曲线（95% CI 带）；c 4 个含液体平衡数据库（MIMIC-IV、eICU-CRD、SICdb、HiRID）主动去充血（< −0.5 L/day）因果倾向评分重叠加权 ARD 森林图（全部 SMD = 0.000），随机效应汇总显示 S3 绝对获益达 S0 的 2.91 倍（−8.51% [NNT 12] vs −2.92% [NNT 34]）；d 四个负平衡阈值（< 0.0 至 < −1.5 L/day）敏感性与 Landmark-72 h 永生时间偏倚检验。"),
        ("Fig4_Bolus_Subgroups_and_Robustness.png",
         "图 4 三种定义的清洁晶体推注反应性、10 指标 LOFO 消融、12 项方法学敏感性森林图及临床亚组一致性。",
         "a MIMIC-IV 清洁晶体推注（N = 11,570）校正推注前 MAP 后在三种 ΔMAP 阈值（≥ 5 mmHg、≥ 10%、≥ 15%）下的反应性 OR；b 10 指标逐一剔除消融（LOFO）证实即使剔除 CVP 或 NT-proBNP，S3 死亡 OR 仍紧缩于 1.96–2.43；c 12 项方法学、替代器官结局与人群排除敏感性森林图；d MIMIC-IV 与 eICU-CRD 共 20 个临床亚组中 S3 相对 S0 调整死亡风险的一致性（均 P < 0.0001）。"),
    ]
    for fname, ftitle, fcap in fig_specs_zh:
        doc.add_page_break()
        add_heading_zh(doc, ftitle, level=2)
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(FIG_DIR / fname), width=Inches(6.7))
        add_body_zh(doc, fcap, space_after=6, italic=True)

    out_zh = ICM_DIR / "01_手稿中文版_动态容量亚型与液体治疗异质性_ICM五库版.docx"
    doc.save(out_zh)
    return str(out_zh)


# ==============================================================================
# 3. ICM COVER LETTER (5-Database Transatlantic Version)
# ==============================================================================
def build_icm_cover_letter_5db(metrics):
    doc = Document()
    set_doc_defaults_en(doc)
    add_body_en(doc, "December 16, 2026", space_after=10)
    add_body_en(doc, "Professor Samir Jaber\nEditor-in-Chief\nIntensive Care Medicine", space_after=10)
    add_body_en(doc, "Dear Professor Jaber,", space_after=8)
    add_body_en(doc, 'We are pleased to submit our Original Article entitled "Dynamic volume subphenotypes and heterogeneity of response to active decongestion in critically ill patients: a multicenter validation study" for consideration for publication in Intensive Care Medicine.')
    add_body_en(doc, "Recent landmark randomized trials of uniform non-stratified restrictive versus liberal fluid protocols in critical illness (CLASSIC, CLOVERS) have been neutral, while systematic reviews and the RADAR-2 trial in Intensive Care Medicine underscored the urgent need to identify which critically ill patients genuinely benefit from active deresuscitation. A critical translational barrier is that routine ICU congestion markers exhibit severe, selective missingness, causing complete-case clustering to discard most patients.")
    add_body_en(doc, "Across 194,044 critically ill adults from five independent databases spanning three countries—MIMIC-IV v3.1 (derivation, N = 50,255), eICU-CRD v2.0 (206 US hospitals, N = 95,412), NWICU v0.1.0 (USA, N = 17,190), SICdb v1.0.8 (Austria, N = 14,725), and HiRID v1.1.1 (Switzerland, N = 16,462)—we introduce an exact marginalized expectation-maximization Gaussian mixture model (EM-GMM) that resolves four reproducible dynamic volume subphenotypes directly from routine electronic health records without imputation or universal invasive monitoring. Key findings include:")
    add_body_en(doc, "1. Transatlantic Zero-Refit Reproducibility: Fixed MIMIC-IV parameters transport zero-refit across North America and Europe (centroid cosine similarity 0.934–0.988 in complete cohorts and 0.945–0.993 for S0/S2/S3 in NWICU despite structural absence of CVP, urine output, and fluid balance), predicting mortality across all five cohorts (pooled adjusted OR 2.20 [95% CI 1.54–3.15], P < 0.0001) and converging with pulmonary edema (41.2%), severe AKI (OR 5.79), 17.7-fold higher CRRT use in Austria, and elevated invasive PAPD (20.9 mmHg).", space_after=4)
    add_body_en(doc, "2. Universal Day-2 Prognostic Checkpoint (N = 111,512): Across all five databases, Persistent versus Early-Resolved S3 at 48 h doubled adjusted mortality (pooled OR 2.07 [1.70–2.50], P < 0.0001; Day-2 incremental NRI +0.244 to +0.431).", space_after=4)
    add_body_en(doc, "3. Causal Overlap-Weighted Active Decongestion HTE Across Four Databases: Under exact covariate balance (all SMD = 0.000), active decongestion (< −0.5 L/day) yielded a 2.91-fold greater pooled causal absolute survival benefit in S3 (−8.51% [95% CI −13.31% to −3.71%], NNT 12) than in S0 (−2.92% [−5.77% to −0.08%], NNT 34), while crystalloid bolus responsiveness was blunted in S2 and S3 across three delta-MAP definitions.", space_after=8)
    add_body_en(doc, f"This manuscript strictly conforms to Intensive Care Medicine Original Article guidelines: structured Purpose/Methods/Results/Conclusion abstract ({metrics['abstract_words_with_labels']} words, <= 250), concise main text ({metrics['main_text_words']:,} words, <= 3,000), 2-sentence Take-home message ({metrics['take_home_words']} words, <= 65), 5 keywords, 5 main display items (1 Table and 4 Multi-Panel Figures), {metrics['refs']} references in ICM format, and a comprehensive Electronic Supplementary Material. The work is original, has not been published previously, and is not under consideration elsewhere.")
    add_body_en(doc, "Thank you for considering our manuscript for Intensive Care Medicine. We look forward to your editorial evaluation.")
    add_body_en(doc, "Sincerely,\n\n[Corresponding Author Name, MD/PhD]\nOn behalf of all co-authors\n[Department of Critical Care Medicine]\n[Institution, City, Country]\n[Email Address]", space_after=4)

    out_cl = ICM_DIR / "02_Cover_Letter_ICM_5DB.docx"
    doc.save(out_cl)
    return str(out_cl)


# ==============================================================================
# 4. ICM ELECTRONIC SUPPLEMENTARY MATERIAL (5-Database Version)
# ==============================================================================
def build_icm_esm_5db(m, s, m5):
    doc = Document()
    set_doc_defaults_en(doc)
    add_heading_en(doc, "Electronic Supplementary Material (ESM)", level=1)
    add_body_en(doc, "Dynamic volume subphenotypes and heterogeneity of response to active decongestion in critically ill patients: a multicenter validation study (Five-Database Transatlantic Validation, Submitted to Intensive Care Medicine)", italic=True)

    add_heading_en(doc, "Supplementary Methods", level=2)
    add_body_en(doc, "1. Exact Marginalized Diagonal EM-GMM: Let x_i in R^D denote the D = 10 standardized physiological indicators for patient i, with observed index set O_i subseteq {1, ..., D}. Under a K-component diagonal Gaussian mixture model with mixing weights pi_k, component means mu_{k,j}, and component variances sigma^2_{k,j} (floored at 0.05), the exact marginal log-likelihood integrates analytically over unobserved dimensions: log p(x_{i, O_i} | z_i = k) = -0.5 * sum_{j in O_i} [ log(2 * pi * sigma^2_{k,j}) + (x_{i,j} - mu_{k,j})^2 / sigma^2_{k,j} ]. Fixed MIMIC-IV derivation parameters were projected zero-refit onto eICU-CRD, NWICU, SICdb, HiRID, and all Day-2 landmark-24 h cohorts.")
    add_body_en(doc, "2. Transatlantic Harmonization & Unit Conversion: European urea measurements were converted to BUN (mg/dL) via urea [mg/dL] / 2.1428 in SICdb and urea [mmol/L] * 2.801 in HiRID; creatinine in umol/L was divided by 88.4; albumin in g/L was divided by 10; and hemoglobin (g/L) in HiRID was converted to hematocrit-equivalent scale (*0.3, mathematically invariant under linear z-standardization). HiRID cumulative fluid intake (variable 30005010) and output (30005110) were aggregated via reset-safe positive daily increments.")
    add_body_en(doc, "3. Propensity-Score Overlap Weighting (OW) & Random-Effects Meta-Analysis: Within each subphenotype across all four fluid-balance databases, propensity scores e(X_i) = P(A_i = 1 | X_i) for active decongestion (< −0.5 L/day) were estimated by multivariable logistic regression; overlap weights w_i = 1 - e(X_i) (treated) and e(X_i) (untreated) achieved exact covariate balance (post-weighting SMD = 0.000 in all cohorts) [Li et al., JASA 2018]. Cross-database estimates were pooled using DerSimonian-Laird random-effects models.")

    # Table E1: Detailed 5-DB Dynamic Trajectories & 4-DB Fluid HTE
    doc.add_page_break()
    add_heading_en(doc, "Table E1 Five-database Day 1 to Day 2 trajectory mortality, incremental reclassification, and four-database overlap-weighted active decongestion (N = 111,512 landmark-24 h)", level=2)
    t_e1_h = ["Database", "Persist. Non-Cong.\nN | Mort %", "Early-Resolved S3\nN | Mort % | OR", "New-Onset S3\nN | Mort % | OR", "Persistent S3\nN | Mort % | OR", "Persist. vs Res. S3\nOR (95% CI)", "OW ARD (< −0.5 L/d)\nS3 vs S0 (Max SMD)"]
    md = m["dynamic_trajectories"]["mimic_death28d"]
    ed = m["dynamic_trajectories"]["eicu_hosp_death"]
    mpvr = m["dynamic_trajectories"]["mimic_pers_vs_res_death28d"]
    epvr = m["dynamic_trajectories"]["eicu_pers_vs_res_death"]
    ow_m = {r["Subtype"]: r for r in s["overlap_weighting_decongestion"] if r["Database"] == "MIMIC-IV"}
    ow_e = {r["Subtype"]: r for r in s["overlap_weighting_decongestion"] if r["Database"] == "eICU-CRD"}
    nw, sic, hir = m5["NWICU"], m5["SICdb"], m5["HiRID"]

    def fmt_tr(tr_list, idx, rate_k="Mort_pct", or_k="or"):
        r = tr_list[idx]
        if idx == 0:
            return f"{r['N']:,} | {r[rate_k]:.1f}%"
        return f"{r['N']:,} | {r[rate_k]:.1f}% | {r[or_k]:.2f}"

    t_e1_rows = [
        ["MIMIC-IV (US)", fmt_tr(md, 0, "Rate_pct", "Adj_OR"), fmt_tr(md, 1, "Rate_pct", "Adj_OR"), fmt_tr(md, 2, "Rate_pct", "Adj_OR"), fmt_tr(md, 3, "Rate_pct", "Adj_OR"), f"{mpvr['or']:.2f} ({mpvr['ci_lo']:.2f}–{mpvr['ci_hi']:.2f})", f"{ow_m['S3']['OW_ARD_pct']:.2f}% vs {ow_m['S0']['OW_ARD_pct']:.2f}% (0.000)"],
        ["eICU-CRD (US)", fmt_tr(ed, 0, "Rate_pct", "Adj_OR"), fmt_tr(ed, 1, "Rate_pct", "Adj_OR"), fmt_tr(ed, 2, "Rate_pct", "Adj_OR"), fmt_tr(ed, 3, "Rate_pct", "Adj_OR"), f"{epvr['or']:.2f} ({epvr['ci_lo']:.2f}–{epvr['ci_hi']:.2f})", f"{ow_e['S3']['OW_ARD_pct']:.2f}% vs {ow_e['S0']['OW_ARD_pct']:.2f}% (0.000)"],
        ["NWICU (US)", fmt_tr(nw["dynamic_trajectories"], 0), fmt_tr(nw["dynamic_trajectories"], 1), fmt_tr(nw["dynamic_trajectories"], 2), fmt_tr(nw["dynamic_trajectories"], 3), f"{nw['persistent_vs_early_resolved_s3_or']['or']:.2f} ({nw['persistent_vs_early_resolved_s3_or']['ci_lo']:.2f}–{nw['persistent_vs_early_resolved_s3_or']['ci_hi']:.2f})", "N/A (no fluid balance)"],
        ["SICdb (AT)", fmt_tr(sic["dynamic_trajectories"], 0), fmt_tr(sic["dynamic_trajectories"], 1), fmt_tr(sic["dynamic_trajectories"], 2), fmt_tr(sic["dynamic_trajectories"], 3), f"{sic['persistent_vs_early_resolved_s3_or']['or']:.2f} ({sic['persistent_vs_early_resolved_s3_or']['ci_lo']:.2f}–{sic['persistent_vs_early_resolved_s3_or']['ci_hi']:.2f})", f"{sic['fluid_hte']['ow_active_decongestion']['S3']['ow_ard_pct']:.2f}% vs +{sic['fluid_hte']['ow_active_decongestion']['S0']['ow_ard_pct']:.2f}% (0.000)"],
        ["HiRID (CH)", fmt_tr(hir["dynamic_trajectories"], 0), fmt_tr(hir["dynamic_trajectories"], 1), fmt_tr(hir["dynamic_trajectories"], 2), fmt_tr(hir["dynamic_trajectories"], 3), f"{hir['persistent_vs_early_resolved_s3_or']['or']:.2f} ({hir['persistent_vs_early_resolved_s3_or']['ci_lo']:.2f}–{hir['persistent_vs_early_resolved_s3_or']['ci_hi']:.2f})", f"{hir['fluid_hte']['ow_active_decongestion']['S3']['ow_ard_pct']:.2f}% vs {hir['fluid_hte']['ow_active_decongestion']['S0']['ow_ard_pct']:.2f}% (0.000)"],
    ]
    tbl_e1 = doc.add_table(rows=1, cols=len(t_e1_h))
    style_three_line_table(tbl_e1, t_e1_h, t_e1_rows, font_size=7.4, zh=False)

    # Table E2: 10-Indicator Coverage Across All 5 Databases
    doc.add_page_break()
    add_heading_en(doc, "Table E2 Day-1 availability (%) of the 10 harmonized volume and congestion indicators across all five databases", level=2)
    cov_h = ["Indicator", "MIMIC-IV (%)", "eICU-CRD (%)", "NWICU (%)", "SICdb (%)", "HiRID (%)"]
    cov_rows = []
    for f in ["CVP", "Natriuretic_Peptide", "MAP", "Lactate", "Creatinine", "BUN_Cr_Ratio", "Hematocrit", "Albumin", "Urine_Output", "Net_Fluid_Balance"]:
        cov_rows.append([
            f.replace("_", " "),
            f"{m['feature_coverage'][f]['mimic_pct']:.1f}%",
            f"{m['feature_coverage'][f]['eicu_pct']:.1f}%",
            f"{nw['coverage_pct'][f]:.1f}%",
            f"{sic['coverage_pct'][f]:.1f}%",
            f"{hir['coverage_pct'][f]:.1f}%",
        ])
    tbl_e2 = doc.add_table(rows=1, cols=len(cov_h))
    style_three_line_table(tbl_e2, cov_h, cov_rows, font_size=8.2, zh=False)

    for fname, ftitle in [
        ("FigS1_Model_Selection_BIC_ARI.png", "Fig. E1 EM-GMM model selection (BIC) and 5x80% subsample bootstrap stability (ARI) in MIMIC-IV (K = 2–6)."),
        ("FigS2_4x4_Transition_Mortality_Heatmaps.png", "Fig. E2 Full 4x4 Day 1 to Day 2 subtype transition mortality heatmaps in MIMIC-IV (N = 29,956) and eICU-CRD (N = 53,874)."),
        ("FigS3_Missingness_and_OW_LovePlot.png", "Fig. E3 Missingness audit stratified by CVP observation status (a) and propensity-score overlap weighting covariate balance Love plots in MIMIC-IV and eICU-CRD (b, c; post-weighting SMD = 0.000)."),
        ("FigS4_Cross_ICU_Transportability.png", "Fig. E4 Cross-ICU transportability of S3 Congested-Cardiorenal adjusted mortality risk across 11 distinct ICU unit types."),
    ]:
        doc.add_page_break()
        add_heading_en(doc, ftitle, level=2)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(FIG_DIR / fname), width=Inches(6.5))

    supp_csvs = [
        ("TableS1_model_selection.csv", "Table E3 Exact marginalized EM-GMM model selection criteria and bootstrap stability (K = 2–6)."),
        ("TableS2_missingness_cvp_stratified.csv", "Table E4 Missingness sensitivity audit stratified by CVP observation status."),
        ("TableS3a_MIMIC_4x4_transitions.csv", "Table E5a Full 4x4 Day 1 to Day 2 transition counts and mortality in MIMIC-IV (N = 29,956)."),
        ("TableS3b_eICU_4x4_transitions.csv", "Table E5b Full 4x4 Day 1 to Day 2 transition counts and mortality in eICU-CRD (N = 53,874)."),
        ("TableS4_incremental_discrimination.csv", "Table E6 Incremental discrimination (AUROC), calibration (Brier), and NRI in MIMIC-IV and eICU-CRD."),
        ("Table4_fluid_HTE_dualDB.csv", "Table E7 Complete dual-scale fluid treatment heterogeneity across all four subphenotypes."),
        ("TableS6_bolus_responsiveness.csv", "Table E8 Clean crystalloid bolus hemodynamic responsiveness (MIMIC-IV, N = 11,570)."),
        ("TableS7_subgroups_dualDB.csv", "Table E9 Complete clinical subgroup consistency across 22 strata in MIMIC-IV and eICU-CRD."),
        ("TableS8_sensitivity_posterior_thresholds.csv", "Table E10 Sensitivity 1: Posterior assignment certainty thresholds (P_max >= 0.70, 0.80, 0.90)."),
        ("TableS9_sensitivity_methods_endpoints.csv", "Table E11 Sensitivity 2–3: Alternative clustering algorithms, hard organ endpoints, and exclusions."),
        ("TableS10_sensitivity_LOFO_ablation.csv", "Table E12 Sensitivity 4: Leave-one-feature-out (LOFO) 10-indicator ablation."),
        ("TableS11_sensitivity_decongestion_thresholds.csv", "Table E13 Sensitivity 5: Multi-threshold active decongestion cutoffs (< 0.0 to < −1.5 L/day)."),
        ("TableS12_sensitivity_overlap_weighting.csv", "Table E14 Sensitivity 6: Propensity-score overlap weighting (SMD = 0.000) for active decongestion."),
        ("TableS13_sensitivity_cross_icu_transportability.csv", "Table E15 Sensitivity 8: Cross-ICU transportability across 11 ICU unit types."),
        ("TableS14_sensitivity_e_values.csv", "Table E16 Sensitivity 9: VanderWeele and Ding E-values for primary associations."),
        ("TableS15_sensitivity_bolus_definitions.csv", "Table E17 Sensitivity 10: Clean crystalloid bolus responsiveness across three delta-MAP thresholds."),
    ]
    for csv_name, title in supp_csvs:
        doc.add_page_break()
        add_heading_en(doc, title, level=2)
        df = pd.read_csv(TAB_DIR / csv_name).astype(object).fillna("—")
        for col in df.select_dtypes(include="float").columns:
            df[col] = df[col].map(lambda x: f"{x:.3f}" if abs(x) < 10 else f"{x:.2f}")
        tbl = doc.add_table(rows=1, cols=len(df.columns))
        fs = 6.8 if len(df.columns) >= 8 else 7.6
        style_three_line_table(tbl, list(df.columns), df.values.tolist(), font_size=fs, zh=False)

    out_esm = ICM_DIR / "03_ESM_IntensiveCareMedicine_5DB.docx"
    doc.save(out_esm)
    return str(out_esm)


def verify_colloquialisms(docx_path, banned_terms):
    doc = Document(docx_path)
    full_text = "\n".join(p.text for p in doc.paragraphs)
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                full_text += "\n" + c.text
    return {term: full_text.count(term) for term in banned_terms if term in full_text}


def main():
    m = json.loads((CC_DIR / "master_results.json").read_text())
    s = json.loads((CC_DIR / "sensitivity_results.json").read_text())
    m5 = json.loads((ICM_DIR / "master_5db_results.json").read_text())

    metrics = build_icm_english_5db(m, s, m5)
    zh_path = build_icm_chinese_5db(m, s, m5, metrics)
    cl_path = build_icm_cover_letter_5db(metrics)
    esm_path = build_icm_esm_5db(m, s, m5)

    en_banned = ["one-size-fits-all", "all-comer", "all-comers", "game-changer", "silver bullet", "double-edged"]
    zh_banned = ["一刀切", "翻倍", "架起", "破解", "大跌眼镜", "不言而喻", "抓手", "痛点"]

    en_hits = verify_colloquialisms(metrics["path"], en_banned)
    zh_hits = verify_colloquialisms(zh_path, zh_banned)

    print("=== 5-DATABASE TRANSATLANTIC ICM PACKAGE COMPLIANCE AUDIT ===")
    print(f"English Manuscript: {metrics['path']}")
    print(f"  - Abstract words (with headings): {metrics['abstract_words_with_labels']} (ICM limit: 150-250)")
    print(f"  - Abstract words (body only):     {metrics['abstract_words_body']}")
    print(f"  - Main text words:                {metrics['main_text_words']} (ICM limit: <= 3,000)")
    print(f"  - Take-home message words:        {metrics['take_home_words']} (ICM limit: 2 sentences, <= 65 words)")
    print(f"  - Tweet characters:               {metrics['tweet_chars']} (<= 140)")
    print(f"  - Main display items:             {metrics['display_items']} (ICM limit: <= 5)")
    print(f"  - References:                     {metrics['refs']} (ICM limit: <= 40)")
    print(f"  - English colloquialism hits:     {en_hits}")
    print(f"Chinese Manuscript: {zh_path}")
    print(f"  - Chinese colloquialism hits:     {zh_hits}")
    print(f"Cover Letter:       {cl_path}")
    print(f"ESM Supplement:     {esm_path}")

    assert 150 <= metrics["abstract_words_with_labels"] <= 250, f"Abstract out of 150-250 range: {metrics['abstract_words_with_labels']}"
    assert metrics["main_text_words"] <= 3000, f"Main text exceeds 3000 words: {metrics['main_text_words']}"
    assert metrics["take_home_words"] <= 65, f"Take-home exceeds 65 words: {metrics['take_home_words']}"
    assert metrics["tweet_chars"] <= 140, f"Tweet exceeds 140 chars: {metrics['tweet_chars']}"
    assert not en_hits, f"English colloquialisms found: {en_hits}"
    assert not zh_hits, f"Chinese colloquialisms found: {zh_hits}"
    print("ALL 5-DATABASE ICM COMPLIANCE AND FORMAL ACADEMIC TONE CHECKS PASSED!")


if __name__ == "__main__":
    main()
