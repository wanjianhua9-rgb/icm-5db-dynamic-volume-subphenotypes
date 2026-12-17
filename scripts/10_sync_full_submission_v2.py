import json
import os
import shutil
from pathlib import Path
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

OUT_DIR = Path('/Volumes/万剑华硬盘/液体管理/output/Dynamic_Volume_Subtypes_CC_v1')
FIG_DIR = OUT_DIR / 'figures'
TAB_DIR = OUT_DIR / 'tables'
SRC_TMP = Path('/Volumes/万剑华硬盘/液体管理/tmp/Dynamic_Volume_Subtypes_DualDB_20261215')
REPO_DIR = OUT_DIR / 'github_repo_dynamic_volume_subtypes'

NAVY = RGBColor(0x1B, 0x4F, 0x72)
DARK = RGBColor(0x22, 0x22, 0x22)


def set_doc_defaults(doc):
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


def add_heading_cc(doc, text, level=1):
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


def add_body_p(doc, text, bold_prefix=None, space_after=5, italic=False):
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


def style_three_line_table(table, headers, rows, font_size=8.5):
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
            r.font.name = 'Times New Roman'
            r.font.size = Pt(font_size)
            s_val = str(val)
            r.font.bold = (j == 0 and (
                s_val.startswith('S3') or s_val.startswith('Persistent') or
                s_val.startswith('Panel ') or s_val.startswith('Head-to-Head') or
                s_val.startswith('Overlap-Weighted')
            ))
            r.font.color.rgb = DARK


# 42 Verified Vancouver-Style References (Standard BMC / Critical Care DOI notation)
REFERENCES_42 = [
    "1. Vincent JL, Sakr Y, Sprung CL, Ranieri VM, Reinhart K, Gerlach H, et al. Sepsis in European intensive care units: results of the SOAP study. Crit Care Med. 2006;34(2):344-53. doi:10.1097/01.ccm.0000194725.48928.3a.",
    "2. Wiedemann HP, Wheeler AP, Bernard GR, Thompson BT, Hayden D, deBoisblanc B, et al. Comparison of two fluid-management strategies in acute lung injury. N Engl J Med. 2006;354(24):2564-75. doi:10.1056/NEJMoa062200.",
    "3. Payen D, de Pont AC, Sakr Y, Spies C, Reinhart K, Vincent JL, et al. A positive fluid balance is associated with a worse outcome in patients with acute renal failure. Crit Care. 2008;12(3):R74. doi:10.1186/cc6916.",
    "4. Boyd JH, Forbes J, Nakada TA, Walley KR, Russell JA. Fluid resuscitation in septic shock: a positive fluid balance and elevated central venous pressure are associated with increased mortality. Crit Care Med. 2011;39(2):259-65. doi:10.1097/CCM.0b013e3181feeb15.",
    "5. Acheampong A, Vincent JL. A positive fluid balance is an independent prognostic factor in patients with sepsis. Crit Care. 2015;19(1):251. doi:10.1186/s13054-015-0970-1.",
    "6. Sakr Y, Rubatto Birri PN, Kotfis K, Nanchal R, Shah B, Kluge S, et al. Higher fluid balance increases the risk of death from sepsis: results from a large international audit. Crit Care Med. 2017;45(3):386-94. doi:10.1097/CCM.0000000000002189.",
    "7. Messmer AS, Zingg C, Müller M, Gerber JL, Schefold JC, Pfortmueller CA. Fluid overload and mortality in adult critical care patients—a systematic review and meta-analysis of observational studies. Crit Care Med. 2020;48(12):1862-70. doi:10.1097/CCM.0000000000004617.",
    "8. Kelm DJ, Perrin JT, Cartin-Ceba R, Gajic O, Schenck L, Kennedy CC. Fluid overload in patients with severe sepsis and septic shock treated with early goal-directed therapy is associated with increased acute need for fluid-related medical interventions and hospital death. Shock. 2015;43(1):68-73. doi:10.1097/SHK.0000000000000268.",
    "9. Meyhoff TS, Hjortrup PB, Wetterslev J, Sivapalan P, Laake JH, Cronhjort M, et al. Restriction of intravenous fluid in ICU patients with septic shock. N Engl J Med. 2022;386(26):2459-70. doi:10.1056/NEJMoa2202707.",
    "10. Shapiro NI, Douglas IS, Brower RG, Brown SM, Exline MC, Ginde AA, et al. Early restrictive or liberal fluid management for sepsis-induced hypotension. N Engl J Med. 2023;388(6):499-510. doi:10.1056/NEJMoa2212663.",
    "11. Silversides JA, Major E, Ferguson AJ, Mann EE, McAuley DF, Marshall JC, et al. Conservative fluid management or deresuscitation for patients with sepsis or acute respiratory distress syndrome following the resuscitation phase of critical illness: a systematic review and meta-analysis. Intensive Care Med. 2017;43(2):155-70. doi:10.1007/s00134-016-4573-3.",
    "12. Silversides JA, McMullan R, Emerson LM, Bradbury I, Bannard-Smith J, Szakmany T, et al. Feasibility of conservative fluid administration and deresuscitation compared with usual care in critical illness: the Role of Active Deresuscitation After Resuscitation-2 (RADAR-2) randomised clinical trial. Intensive Care Med. 2022;48(2):190-200. doi:10.1007/s00134-021-06596-8.",
    "13. Malbrain MLNG, Marik PE, Witters I, Cordemans C, Kirkpatrick AW, Roberts DJ, et al. Fluid overload, de-resuscitation, and outcomes in critically ill or injured patients: a systematic review with suggestions for clinical practice. Anaesthesiol Intensive Ther. 2014;46(5):361-80. doi:10.5603/AIT.2014.0060.",
    "14. Malbrain MLNG, Van Regenmortel N, Saugel B, De Tavernier B, Van Gaal PJ, Joannes-Boyau O, et al. Principles of fluid management and stewardship in septic shock: it is time to consider the four D's and the four phases of fluid therapy. Ann Intensive Care. 2018;8(1):66. doi:10.1186/s13613-018-0402-x.",
    "15. Vincent JL. Fluid management in the critically ill. Kidney Int. 2019;96(1):52-7. doi:10.1016/j.kint.2018.11.047.",
    "16. Evans L, Rhodes A, Alhazzani W, Antonelli M, Coopersmith CM, French C, et al. Surviving Sepsis Campaign: international guidelines for management of sepsis and septic shock 2021. Intensive Care Med. 2021;47(11):1181-247. doi:10.1007/s00134-021-06506-y.",
    "17. Marik PE, Baram M, Vahid B. Does central venous pressure predict fluid responsiveness? A systematic review of the literature and the tale of seven mares. Chest. 2008;134(1):172-8. doi:10.1378/chest.07-2331.",
    "18. Marik PE, Cavallazzi R. Does the central venous pressure predict fluid responsiveness? An updated meta-analysis and a plea for some common sense. Crit Care Med. 2013;41(7):1774-81. doi:10.1097/CCM.0b013e31828a25fd.",
    "19. Cecconi M, Hofer C, Teboul JL, Pettila V, Wilkman E, Molnar Z, et al. Fluid challenges in intensive care: the FENICE study: a global inception cohort study. Intensive Care Med. 2015;41(9):1529-37. doi:10.1007/s00134-015-3850-x.",
    "20. Monnet X, Marik PE, Teboul JL. Prediction of fluid responsiveness: an update. Ann Intensive Care. 2016;6(1):111. doi:10.1186/s13613-016-0216-7.",
    "21. Kattan E, Castro R, Miralles-Aguiar F, Hernández G, Rola P. The emerging concept of fluid tolerance: a position paper. J Crit Care. 2022;71:154070. doi:10.1016/j.jcrc.2022.154070.",
    "22. Beaubien-Souligny W, Rola P, Haycock K, Bouchard J, Lamarche Y, Spiegel R, et al. Quantifying systemic congestion with Point-Of-Care ultrasound: development of the venous excess ultrasound grading system. Ultrasound J. 2020;12(1):16. doi:10.1186/s13089-020-00163-w.",
    "23. Rola P, Miralles-Aguiar F, Argaiz E, Beaubien-Souligny W, Haycock K, Karimov T, et al. Clinical applications of the venous excess ultrasound (VExUS) score: conceptual review and case series. Ultrasound J. 2021;13(1):32. doi:10.1186/s13089-021-00232-8.",
    "24. Andrei S, Bahr PA, Nguyen M, Bouhemad B, Guinot PG. Prevalence of systemic venous congestion assessed by Venous Excess Ultrasound Grading System (VExUS) and association with acute kidney injury in a general ICU cohort: a prospective multicentric study. Crit Care. 2023;27(1):224. doi:10.1186/s13054-023-04524-4.",
    "25. Muñoz F, Born P, Bruna M, Ulloa R, González C, Philp V, et al. Coexistence of a fluid responsive state and venous congestion signals in critically ill patients: a multicenter observational proof-of-concept study. Crit Care. 2024;28(1):52. doi:10.1186/s13054-024-04834-1.",
    "26. Mullens W, Abrahams Z, Francis GS, Sokos G, Taylor DO, Starling RC, et al. Importance of venous congestion for worsening of renal function in advanced decompensated heart failure. J Am Coll Cardiol. 2009;53(7):589-96. doi:10.1016/j.jacc.2008.05.068.",
    "27. Prowle JR, Echeverri JE, Ligabo EV, Ronco C, Bellomo R. Fluid balance and acute kidney injury. Nat Rev Nephrol. 2010;6(2):107-15. doi:10.1038/nrneph.2009.213.",
    "28. Legrand M, Dupuis C, Simon C, Gayat E, Mateo J, Lukaszewicz AC, et al. Association between systemic hemodynamics and septic acute kidney injury in critically ill patients: a retrospective observational study. Crit Care. 2013;17(6):R278. doi:10.1186/cc13133.",
    "29. Chen CY, Zhou Y, Wang P, Qi EY, Gu WJ. Elevated central venous pressure is associated with increased mortality and acute kidney injury in critically ill patients: a meta-analysis. Crit Care. 2020;24(1):80. doi:10.1186/s13054-020-2770-5.",
    "30. Calfee CS, Delucchi K, Parsons PE, Thompson BT, Ware LB, Matthay MA, et al. Subphenotypes in acute respiratory distress syndrome: latent class analysis of data from two randomised controlled trials. Lancet Respir Med. 2014;2(8):611-20. doi:10.1016/S2213-2600(14)70097-9.",
    "31. Famous KR, Delucchi K, Ware LB, Kangelaris KN, Liu KD, Thompson BT, et al. Acute respiratory distress syndrome subphenotypes respond differently to randomized fluid management strategy. Am J Respir Crit Care Med. 2017;195(3):331-8. doi:10.1164/rccm.201603-0645OC.",
    "32. Seymour CW, Kennedy JN, Wang S, Chang CH, Elliott CF, Xu Z, et al. Derivation, validation, and potential treatment implications of novel clinical phenotypes for sepsis. JAMA. 2019;321(20):2003-17. doi:10.1001/jama.2019.5791.",
    "33. Bhavani SV, Semler M, Qian ET, Verhoef PA, Robichaux C, Churpek MM, et al. Development and validation of novel sepsis subphenotypes using trajectories of vital signs. Intensive Care Med. 2022;48(11):1582-92. doi:10.1007/s00134-022-06890-z.",
    "34. Kent DM, Paulus JK, van Klaveren D, D'Agostino R, Goodman S, Hayward R, et al. The Predictive Approaches to Treatment effect Heterogeneity (PATH) Statement. Ann Intern Med. 2020;172(1):35-45. doi:10.7326/M18-3667.",
    "35. Johnson AEW, Bulgarelli L, Shen L, Gayles A, Shammout A, Horng S, et al. MIMIC-IV, a freely accessible electronic health record dataset. Sci Data. 2023;10(1):1. doi:10.1038/s41597-022-01899-x.",
    "36. Pollard TJ, Johnson AEW, Raffa JD, Celi LA, Mark RG, Badawi O. The eICU Collaborative Research Database, a freely available multi-center database for critical care research. Sci Data. 2018;5:180178. doi:10.1038/sdata.2018.178.",
    "37. Dempster AP, Laird NM, Rubin DB. Maximum likelihood from incomplete data via the EM algorithm. J R Stat Soc Series B Methodol. 1977;39(1):1-22. doi:10.1111/j.2517-6161.1977.tb01600.x.",
    "38. Collins GS, Moons KGM, Dhiman P, Riley RD, Beam AL, Van Calster B, et al. TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. BMJ. 2024;385:e078378. doi:10.1136/bmj-2023-078378.",
    "39. von Elm E, Altman DG, Egger M, Pocock SJ, Gøtzsche PC, Vandenbroucke JP, et al. Strengthening the Reporting of Observational Studies in Epidemiology (STROBE): explanation and elaboration. Epidemiology. 2007;18(6):805-35. doi:10.1097/EDE.0b013e3181577511.",
    "40. Kidney Disease: Improving Global Outcomes (KDIGO) Acute Kidney Injury Work Group. KDIGO Clinical Practice Guideline for Acute Kidney Injury. Kidney Int Suppl. 2012;2(1):1-138. doi:10.1038/kisup.2012.7.",
    "41. Li F, Morgan KL, Zaslavsky AM. Balancing covariates via propensity score weighting. J Am Stat Assoc. 2018;113(521):390-400. doi:10.1080/01621459.2016.1260466.",
    "42. VanderWeele TJ, Ding P. Sensitivity analysis in observational research: introducing the E-value. Ann Intern Med. 2017;167(4):268-74. doi:10.7326/M16-2607.",
]


def build_main_manuscript(m, s):
    doc = Document()
    set_doc_defaults(doc)

    # ---------------- TITLE PAGE ----------------
    p_cat = doc.add_paragraph()
    r_cat = p_cat.add_run('RESEARCH ARTICLE  |  Critical Care')
    r_cat.font.name = 'Times New Roman'; r_cat.font.bold = True; r_cat.font.size = Pt(10); r_cat.font.color.rgb = NAVY

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(8)
    rt = p_title.add_run('Missing-Tolerant Dynamic Volume Subtyping, Day-2 Phenotype Transitions, and Dual-Scale Fluid Treatment Heterogeneity Across 145,667 Critically Ill Adults: A Dual-Database Derivation and Multicenter External Validation Study')
    rt.font.name = 'Times New Roman'; rt.font.bold = True; rt.font.size = Pt(16); rt.font.color.rgb = NAVY

    add_body_p(doc, 'Missing-Tolerant Dynamic Volume Subtypes in Critical Illness', bold_prefix='Running Title: ')
    add_body_p(doc, '[Author List to be Completed by Corresponding Author]', bold_prefix='Authors: ')
    add_body_p(doc, '[Department of Critical Care Medicine / Institutional Affiliations to be Completed]', bold_prefix='Affiliations: ')
    add_body_p(doc, '[Name, Email, ORCID to be Completed]', bold_prefix='Corresponding Author: ')
    add_body_p(doc, '6 main display items (2 Main Tables, 4 Multi-Panel Main Figures); 42 References; Graphical Abstract; Electronic Supplementary Material (Additional File 1: Supplementary Methods, Figures S1–S4, Tables S1–S15).', bold_prefix='Display Items & Supplements: ')
    add_body_p(doc, 'Fluid management; Venous congestion; Fluid tolerance; Dynamic subphenotypes; Gaussian mixture modeling; Treatment effect heterogeneity; Overlap weighting; Deresuscitation; Critical care.', bold_prefix='Keywords: ')

    doc.add_page_break()

    # ---------------- STRUCTURED ABSTRACT (Strictly <= 350 words per Critical Care guidelines) ----------------
    add_heading_cc(doc, 'Abstract', level=1)
    add_body_p(doc, 'Uniform restrictive versus liberal fluid trials in critical illness have been neutral, largely because selective monitoring of central venous pressure (CVP) and natriuretic peptides impedes bedside phenotyping. We derived and externally validated missing-tolerant dynamic volume subtypes and evaluated Day-2 transitions, bolus responsiveness, and fluid treatment heterogeneity.', bold_prefix='Background: ')
    add_body_p(doc, 'We analyzed 145,667 adult first ICU stays (>=24 h, non-ESRD) from MIMIC-IV v3.1 (derivation, N=50,255) and eICU-CRD v2.0 (206 hospitals, N=95,412). Using 10 harmonized volume/congestion indicators, an exact marginalized diagonal expectation-maximization Gaussian mixture model (EM-GMM) clustered patients without imputation and was projected zero-refit onto eICU-CRD and Day-2 (24–48 h) features in landmark-24 h cohorts (N=29,956; N=53,874). We assessed incremental prognostic value (AUROC, NRI), clean crystalloid bolus responsiveness (N=11,570), and fluid heterogeneity on odds ratio (OR), marginal, and propensity-score overlap-weighted (OW) absolute risk difference (ARD) scales across a 10-battery sensitivity suite.', bold_prefix='Methods: ')
    add_body_p(doc, 'Four subtypes were optimal (bootstrap ARI 0.732; posterior probability 0.800): S0 Normovolemic (31.0%), S1 High-Output/Decongesting (13.3%), S2 Vasodilated/Hemodiluted (33.2%), and S3 Congested-Cardiorenal (22.6%), replicating zero-refit in eICU-CRD (cosine similarity 0.934–0.988). S3 had the highest radiographic edema (41.2%), severe AKI (OR 5.79), 7-day RRT (OR 13.36), and mortality (MIMIC-IV 28-day: 27.5% vs 7.4%, OR 2.24 [95% CI 2.05–2.44], E-value 2.36; eICU-CRD hospital: 17.9% vs 4.2%, OR 1.83 [1.63–2.04]), persisting across 10/11 ICU types and 10 leave-one-feature-out ablations (OR 1.96–2.43). By Day 2, 38.0%–44.2% of S3 resolved; Persistent versus Early-Resolved S3 increased mortality (MIMIC-IV OR 2.21; eICU-CRD OR 1.57; P<0.0001; Day-2 NRI +0.32/+0.24). Bolus responsiveness was blunted in S2 (OR 0.63) and S3 (OR 0.72). Active decongestion (<−0.5 L/day) yielded similar ORs across subtypes but 2.1- to 2.4-fold larger causal OW survival benefit in S3 (SMD=0.000; MIMIC-IV ARD −13.22% [NNT 8] vs −5.53% [NNT 18]; eICU-CRD −3.83% vs −1.81%), whereas unconditioned furosemide was neutral.', bold_prefix='Results: ')
    add_body_p(doc, 'Missing-tolerant dynamic volume subtyping identifies four reproducible phenotypes without universal invasive monitoring. Day-2 persistence governs mortality, and active decongestion yields more than twofold greater causal absolute survival benefit in S3, enabling EHR-native enrichment for future deresuscitation trials.', bold_prefix='Conclusions: ')

    # ---------------- BACKGROUND ----------------
    add_heading_cc(doc, 'Background', level=1)
    add_body_p(doc, 'Intravenous fluid therapy is among the most frequent interventions in intensive care medicine, yet its therapeutic window is narrow. Observational cohorts spanning two decades have consistently linked cumulative positive fluid balance to acute kidney injury (AKI), prolonged mechanical ventilation, and excess mortality [1-8]. Despite this robust epidemiological signal, landmark multicenter randomized controlled trials (RCTs) comparing uniform restrictive versus standard or liberal fluid strategies in septic shock—including CLASSIC and CLOVERS—demonstrated no overall mortality reduction [9, 10], while conservative fluid management in acute lung injury (FACTT) improved ventilator-free days without lowering 60-day mortality [2]. Similarly, systematic reviews and the RADAR-2 pilot trial confirmed that active deresuscitation lowers cumulative fluid balance but underscored the challenge of identifying which critically ill patients truly benefit from active fluid removal [11-16].')
    add_body_p(doc, 'A central explanation for neutral all-comer trials is profound physiological heterogeneity. Classic hemodynamic paradigms emphasized fluid responsiveness—whether stroke volume rises after preload expansion—demonstrating that static central venous pressure (CVP) poorly predicts responsiveness [17-20]. More recently, the conceptual shift toward "fluid tolerance" and venous congestion has highlighted that organ injury occurs when elevated venous filling pressures impede renal and splanchnic perfusion, even in patients who remain preload-responsive [21-29]. Point-of-care ultrasound frameworks such as the Venous Excess Ultrasound (VExUS) grading system quantify systemic venous congestion at the bedside [22-24], and prospective proof-of-concept studies demonstrate that fluid responsiveness and venous congestion frequently coexist [25]. However, structured Doppler ultrasound metrics are rarely recorded in routine electronic health records (EHRs), limiting their scalability for population-wide phenotyping and clinical trial enrichment.')
    add_body_p(doc, 'Unsupervised subphenotyping has successfully uncovered reproducible biological and clinical subphenotypes with heterogeneous treatment effects (HTE) in acute respiratory distress syndrome (ARDS) and sepsis [30-33], including differential mortality responses to randomized fluid strategy in FACTT [31]. Yet applying standard clustering algorithms (such as k-means or complete-case latent class analysis) to routine ICU volume data faces two critical barriers: (1) selective, non-random monitoring of key congestion markers (e.g., CVP is measured in only 17%-26% of ICU stays and natriuretic peptides in 5%-14%), whereby complete-case deletion discards >75% of critically ill patients and imputation distorts unobserved tails; and (2) static single-timepoint clustering ignores the dynamic evolution from resuscitation (Day 1) to stabilization and evacuation (Day 2) [14, 15, 33]. Furthermore, evaluating HTE solely on the multiplicative odds ratio (OR) scale can obscure clinically decisive differences in absolute risk reduction among high-risk congested patients, as emphasized by the Predictive Approaches to Treatment effect Heterogeneity (PATH) Statement [34].')
    add_body_p(doc, 'To overcome these barriers, we developed and externally validated a missing-tolerant dynamic volume subtyping framework using an exact marginalized expectation-maximization Gaussian mixture model (EM-GMM) across 145,667 critically ill adults in MIMIC-IV and the multicenter eICU Collaborative Research Database (eICU-CRD). We tested four prespecified hypotheses: (1) missing-tolerant subtyping identifies reproducible volume phenotypes across institutions without refitting and without bias from informative missingness; (2) Day 1 to Day 2 phenotype transitions provide substantial incremental prognostic value over baseline severity; (3) subtypes exhibit distinct hemodynamic responsiveness to clean crystalloid boluses; and (4) active decongestion confers a substantially greater causal absolute survival benefit in the congested-cardiorenal subtype.')

    # ---------------- METHODS ----------------
    add_heading_cc(doc, 'Methods', level=1)
    add_heading_cc(doc, 'Study Design, Data Sources, and Reporting Standards', level=2)
    add_body_p(doc, 'We conducted a retrospective dual-database cohort study reported in accordance with the TRIPOD+AI [38] and STROBE [39] statements (completed checklists provided separately). The derivation cohort was drawn from the Medical Information Mart for Intensive Care IV (MIMIC-IV v3.1, Beth Israel Deaconess Medical Center, Boston, MA) [35]. External validation was performed in the multicenter eICU Collaborative Research Database (eICU-CRD v2.0, 208 US hospitals) [36]. Both databases are fully deidentified and exempt from institutional review board informed consent requirements; data access followed PhysioNet credentialed use agreements.')
    add_body_p(doc, 'We included all adult patients (age >= 18 years) during their first ICU admission with an ICU length of stay (LOS) >= 24 h. Patients with documented end-stage renal disease (ESRD) or chronic maintenance dialysis prior to ICU admission were excluded, as were eICU-CRD stays with fewer than three observed Day-1 volume indicators (yielding N = 50,255 in MIMIC-IV and N = 95,412 across 206 hospitals in eICU-CRD; total N = 145,667). For dynamic Day 1 to Day 2 transition and fluid HTE analyses, we defined a landmark-24 h cohort restricted to patients alive in the ICU for >= 48 h with >= 2 observed Day-2 volume indicators (MIMIC-IV N = 29,956; eICU-CRD N = 53,874).')

    add_heading_cc(doc, 'Variable Harmonization and Preprocessing', level=2)
    add_body_p(doc, 'Ten routinely collected indicators spanning five pathophysiological domains of volume status and organ congestion were extracted separately for Day 1 (0-24 h) and Day 2 (24-48 h): (1) central venous filling pressure (median CVP, mmHg); (2) atrial stretch (NT-proBNP in MIMIC-IV; BNP in eICU-CRD, aligned via database-specific log1p standardization); (3) systemic perfusion pressure (combined invasive and noninvasive median MAP, mmHg); (4) tissue hypoperfusion (maximum lactate, mmol/L); (5) renal congestion and filtration (maximum serum creatinine, mg/dL, and BUN/creatinine ratio); (6) hemodilution and capillary leak (minimum hematocrit, %, and minimum serum albumin, g/dL); and (7) renal output and net volume load (24-h urine/total output, mL/kg/h, and 24-h net fluid balance, mL/kg). Right-skewed biomarkers (NT-proBNP/BNP, lactate, creatinine, BUN/Cr, urine output) were log1p-transformed, winsorized at the 0.5th and 99.5th percentiles, and z-standardized using MIMIC-IV Day-1 parameters. Critically, eICU-CRD and Day-2 features were transformed strictly using fixed derivation-set scaling parameters (with database-specific natriuretic peptide z-alignment) and projected zero-refit.')

    add_heading_cc(doc, 'Exact Marginalized Missing-Tolerant EM-GMM Clustering', level=2)
    add_body_p(doc, 'To cluster patients directly in the presence of heterogeneous clinical missingness without complete-case deletion or imputation artifacts, we implemented an exact marginalized diagonal EM-GMM [37] (mathematical equations detailed in Additional File 1: Supplementary Methods). In the E-step, for each patient i with observed indicator subset O_i, the component log-likelihood is evaluated strictly over j in O_i by integrating out unobserved dimensions analytically under the diagonal Gaussian covariance assumption. In the M-step, component means and variances for feature j are updated solely across patients with observed j, weighted by posterior responsibilities. Models for K = 2 to 6 were fit in MIMIC-IV with multiple random initializations. Optimal K was selected jointly by Bayesian Information Criterion (BIC) elbow, normalized classification entropy, mean maximum posterior assignment probability, minimum cluster size (>= 10%), and 5x80% subsample bootstrap stability measured by adjusted Rand index (ARI). Fixed MIMIC-IV parameters were projected zero-refit onto eICU-CRD; external structural agreement was evaluated via mean posterior probability and 10-dimensional centroid cosine similarity, and latent cluster separation was visualized via principal component analysis (PCA) with 1.5-SD concentration ellipses.')

    add_heading_cc(doc, 'External Validation Endpoints, Dynamic Trajectories, and Fluid HTE', level=2)
    add_body_p(doc, 'Primary clinical endpoints were 28-day mortality in MIMIC-IV and in-hospital mortality in eICU-CRD. Secondary and independent external validation endpoints included radiographic pulmonary edema extracted via structured radiology report parsing in MIMIC-IV (N = 36,133 with Day-1 chest radiographs), 7-day KDIGO AKI [40] (overall and severe Stage 2-3) and 7-day renal replacement therapy (RRT) in MIMIC-IV, pulmonary artery diastolic pressure (PADP), PaO2/FiO2 ratio, APACHE IV score, and prolonged ICU LOS >= 7 days.')
    add_body_p(doc, 'In the landmark-24 h cohorts, patients were categorized into four clinically actionable Day 1 -> Day 2 trajectory phenotypes: Persistently Non-Congested (non-S3 -> non-S3, reference), Early-Resolved S3 (S3 -> non-S3), New-Onset S3 (non-S3 -> S3), and Persistent S3 (S3 -> S3). Multivariable logistic regression models adjusted for age, sex, ICU type, sepsis, baseline severity/comorbidities (APACHE IV in eICU-CRD; CHF, CKD, vasopressor use, invasive mechanical ventilation [IMV] in MIMIC-IV), with hospital-clustered robust standard errors in eICU-CRD. Incremental prognostic utility of Day-1 and Day-2 subtypes over baseline clinical models was evaluated by AUROC, Brier score, and category-free NRI.')
    add_body_p(doc, 'To evaluate fluid treatment heterogeneity (HTE) following PATH guidelines [34], we modeled subtype-by-exposure interactions across three post-24 h exposures in the landmark-24 h cohorts: (1) continuous net fluid balance (+1 L/day over 24-72 h in MIMIC-IV; +1 L over 24-48 h in eICU-CRD, plus nonlinear restricted cubic spline dose-response curves across -2.5 to +4.0 L/day); (2) active decongestion / negative fluid balance (< -0.5 L/day); and (3) loop diuretic exposure (intravenous or oral furosemide during 24-48 h, unconditioned on achieved balance). We reported multiplicative-scale ORs (and ratios of ORs [ROR] vs S0), additive-scale marginal standardization ARDs (with delta-method 95% CIs) and implied numbers needed to treat (NNT = 100 / |ARD|), and causal propensity-score overlap-weighted (OW) ARDs [41]. For clean crystalloid bolus responsiveness in MIMIC-IV, we identified first isotonic crystalloid boluses (250-1000 mL) administered without concurrent vasopressor initiation or dose escalation within +/- 1 h (N = 11,570) and modeled delta MAP >= 10% within 1 h post-bolus adjusting for pre-bolus MAP and baseline covariates.')

    add_heading_cc(doc, 'Comprehensive 10-Battery Methodological and Causal Sensitivity Suite', level=2)
    add_body_p(doc, 'To rigorously stress-test internal validity, causal inference, and cross-unit transportability, we executed ten prespecified sensitivity batteries (Additional File 1: Figures S3–S4 and Tables S8–S15): (1) Posterior assignment certainty thresholds (P_max >= 0.70, >= 0.80, >= 0.90) in both databases; (2) Alternative clustering algorithms and model specifications (median-imputed k-means [K=4], high-completeness subset with >= 8 observed features, EM-GMM K=3 and K=5); (3) Alternative clinical endpoints and population exclusions (in-hospital mortality, severe KDIGO Stage 2-3 AKI, 7-day RRT, prolonged ICU LOS >= 7 days, excluding baseline CKD, and excluding cardiac/CVICU stays); (4) Leave-one-feature-out (LOFO) 10-indicator ablation evaluating ARI and S3 mortality OR upon dropping each variable individually; (5) Nonlinear fluid balance dose-response modeling and multi-threshold active decongestion cutoffs (< 0.0, < -0.5, < -1.0, and < -1.5 L/day); (6) Propensity-score overlap weighting (OW) [41] within each subtype for active decongestion (< -0.5 L/day), verifying exact covariate balance via standardized mean differences (SMD); (7) Landmark-72 h survivor conditioning (excluding deaths before 72 h) to exclude immortal-time bias; (8) Cross-ICU transportability across 11 distinct ICU unit types (6 in MIMIC-IV, 5 in eICU-CRD); (9) VanderWeele & Ding E-value quantification [42] of minimum unmeasured confounding strength required to explain away primary associations; and (10) Alternative clean crystalloid bolus response definitions (delta MAP >= 5 mmHg, >= 10%, and >= 15%).')

    # ---------------- RESULTS ----------------
    add_heading_cc(doc, 'Results', level=1)
    add_heading_cc(doc, 'Cohort Characteristics, Feature Coverage, and Optimal 4-Subtype Model', level=2)
    add_body_p(doc, 'A total of 145,667 critically ill adults met inclusion criteria: 50,255 in MIMIC-IV (derivation) and 95,412 across 206 US hospitals in eICU-CRD (external validation). Feature coverage reflected real-world ICU monitoring heterogeneity: core vital and laboratory parameters exceeded 85%-99% coverage in both databases (MAP 99.5%/98.5%, creatinine 99.7%/97.5%, hematocrit 98.7%/97.5%, urine output 93.6%/85.8%, 24-h net balance 93.5%/84.7%), whereas specialized congestion markers were selectively obtained (CVP 25.6% in MIMIC-IV vs 16.9% in eICU-CRD; NT-proBNP/BNP 5.4% vs 14.2%; albumin 35.7% vs 68.4%; lactate 65.8% vs 38.5%).')
    add_body_p(doc, 'Across K = 2 to 6 candidate models in MIMIC-IV (Additional File 1: Table S1 and Figure S1), K = 4 achieved the optimal balance of parsimony, separation, and stability (BIC 959,881.1; normalized entropy 0.638; mean maximum posterior probability 0.800; minimum subtype prevalence 13.3%), with the highest 5x80% bootstrap stability (ARI = 0.732 vs 0.686 for K = 3 and 0.610 for K = 5).')

    add_heading_cc(doc, 'Physiological Signatures and Zero-Refit Multicenter External Validation', level=2)
    add_body_p(doc, 'The four subtypes formed well-separated domains in 2D PCA latent space (PC1 23.0%, PC2 17.1% variance explained; Figure 1A) and replicated with high fidelity when projected zero-refit onto eICU-CRD (mean posterior probability 0.798; 10-dimensional centroid cosine similarities 0.982 [S0], 0.988 [S1], 0.974 [S2], and 0.934 [S3]; Table 1 and Figure 1B-D):')
    add_body_p(doc, 'Comprising 31.0% of MIMIC-IV (n = 15,573) and 33.7% of eICU-CRD (n = 32,181), characterized by preserved MAP (median 85-88 mmHg), normal renal function (creatinine 0.9 mg/dL), preserved hematocrit (38.9%-39.8%) and albumin (3.7-3.9 g/dL), neutral-to-negative fluid balance, and the lowest mortality (MIMIC-IV 28-day: 7.4%; eICU-CRD hospital: 4.2%).', bold_prefix='• S0 (Normovolemic / Compensated): ')
    add_body_p(doc, 'Comprising 13.3% (n = 6,678) and 10.6% (n = 10,141), distinguished by vigorous urine output (1.92 mL/kg/h in MIMIC-IV; 3.58 mL/kg/h total output in eICU-CRD), deeply negative 24-h fluid balance (-26.3 and -49.4 mL/kg), low CVP (8-9 mmHg), and low mortality (8.0% and 5.9%).', bold_prefix='• S1 (High-Output / Decongesting): ')
    add_body_p(doc, 'Comprising 33.2% (n = 16,666) and 32.6% (n = 31,124), marked by hypotension (MAP 72-73 mmHg), elevated vasopressor use (45.3% in MIMIC-IV), hemodilution/hypoalbuminemia (hematocrit 30.2%-31.2%, albumin 2.8-3.0 g/dL), relatively low lactate (1.4-1.5 mmol/L), and intermediate mortality (11.1% and 9.3%).', bold_prefix='• S2 (Vasodilated / Hemodiluted): ')
    add_body_p(doc, 'Comprising 22.6% (n = 11,338) and 23.0% (n = 21,966), defined by severe multisystem congestion and hypoperfusion: highest CVP (median 12.0 mmHg, IQR 9.0-16.0), highest natriuretic peptides (NT-proBNP 7,057 pg/mL; BNP 1,080 pg/mL), hyperlactatemia (2.5-2.7 mmol/L), acute renal dysfunction (creatinine 1.7-2.4 mg/dL), and marked positive 24-h fluid balance (+26.1 and +29.3 mL/kg). On independent external validators excluded from clustering, S3 had the highest radiographic pulmonary edema (41.2% vs 23.5% in S0), 7-day KDIGO AKI (59.1% vs 21.1%; severe Stage 2-3 AKI adjusted OR 5.79 [5.15-6.52]), 7-day RRT (8.5% vs 0.2%; OR 13.36 [9.31-19.18]), lowest PaO2/FiO2 (150.0 vs 187.5 mmHg), highest APACHE IV (69 vs 43), and highest mortality (MIMIC-IV 28-day: 27.5%, adjusted OR 2.24 [2.05-2.44]; eICU-CRD hospital: 17.9%, hospital-clustered OR 1.83 [1.63-2.04]; Table 1 and Figure 1D).', bold_prefix='• S3 (Congested-Cardiorenal / Hypoperfused): ')

    add_heading_cc(doc, 'Dynamic Day 1 to Day 2 Transitions and Incremental Prognostic Value', level=2)
    add_body_p(doc, 'In the landmark-24 h cohorts (MIMIC-IV N = 29,956; eICU-CRD N = 53,874), subtype membership was highly dynamic between Day 1 and Day 2 (Figure 2A-B; full 4x4 transition mortality heatmaps in Additional File 1: Figure S2). Among patients presenting in S3 on Day 1, 44.2% (3,577/8,090) in MIMIC-IV and 38.0% (5,495/14,453) in eICU-CRD resolved to a non-S3 subtype by Day 2, while 55.8% and 62.0% remained persistently congested.')
    add_body_p(doc, 'Dynamic trajectory strongly governed survival in both cohorts (Table 2 and Figure 2C-D). Relative to Persistently Non-Congested patients (MIMIC-IV 28-day mortality 10.7%; eICU-CRD hospital mortality 8.6%), Early-Resolved S3 had only minimally elevated risk in MIMIC-IV (18.8%; adjusted OR 1.19 [95% CI 1.07-1.32], P = 0.0015) and returned statistically to baseline risk in eICU-CRD (13.8%; hospital-clustered OR 1.04 [0.94-1.15], P = 0.42). Conversely, both New-Onset S3 (MIMIC-IV 25.8%, OR 2.55 [2.24-2.92]; eICU-CRD 17.4%, OR 1.65 [1.45-1.89]) and Persistent S3 (MIMIC-IV 34.5%, OR 2.63 [2.39-2.90]; eICU-CRD 21.6%, OR 1.64 [1.50-1.79]) carried markedly higher mortality (all P < 0.0001). In direct head-to-head comparison, Persistent S3 conferred 2.21-fold higher odds of 28-day death in MIMIC-IV (95% CI 1.97-2.49, E-value 2.34) and 1.57-fold higher odds of hospital death in eICU-CRD (1.43-1.73, E-value 1.82; both P < 0.0001) versus Early-Resolved S3. Adding Day-1 and Day-2 subtypes progressively improved discrimination and reclassification over baseline clinical models (MIMIC-IV AUROC 0.7588 -> 0.7636 -> 0.7734, Brier 0.1189 -> 0.1159, Day-2 incremental NRI +0.317; eICU-CRD AUROC 0.7605 -> 0.7641 -> 0.7676, Day-2 incremental NRI +0.244; Table 2 and Figure 2D).')

    add_heading_cc(doc, 'Dual-Scale Fluid Treatment Heterogeneity, Nonlinear Dose-Response, and Causal Overlap Weighting', level=2)
    add_body_p(doc, 'Continuous fluid balance exhibited steep, monotonically increasing adjusted mortality curves across all subtypes in both databases (Figure 3A-B). In MIMIC-IV, adjusted 28-day mortality in S3 spanned 16.68% at -2.5 L/day to 25.85% at 0.0 L/day and 43.06% at +4.0 L/day (versus 4.84% to 10.28% to 34.28% in S0), while eICU-CRD S3 hospital mortality declined from 18.57% at 0.0 L/day to 13.76% at -2.5 L/day. Incremental positive fluid balance (+1 L/day) increased mortality universally across subtypes (Table 2).')
    add_body_p(doc, 'Evaluating active decongestion (< -0.5 L/day) revealed a decisive divergence between multiplicative and additive scales (Table 2 and Figure 3C-D). Multiplicative ORs were virtually identical in S0 and S3 (MIMIC-IV: 0.452 vs 0.461, ROR 1.020, P = 0.843; eICU-CRD: 0.723 vs 0.714, ROR 0.987, P = 0.907), yet marginal standardization yielded a 2.06- to 2.21-fold larger absolute survival benefit in S3 (MIMIC-IV ARD -12.94% [NNT 8] vs -6.28% [NNT 16]; eICU-CRD ARD -4.06% vs -1.84%). Propensity-score overlap weighting achieved exact covariate balance across all 10 MIMIC-IV and 7 eICU-CRD confounders (all post-weighting SMD = 0.000; Additional File 1: Figure S3B-C and Table S12) and confirmed an even sharper 2.39-fold causal absolute benefit in MIMIC-IV S3 (OW ARD -13.22% [-15.24% to -11.20%], OW OR 0.488 [0.434-0.548], NNT 8 vs S0 OW ARD -5.53% [-6.76% to -4.30%], NNT 18; E-value 2.31) and 2.12-fold benefit in eICU-CRD S3 (OW ARD -3.83% [-6.06% to -1.60%], NNT 26 vs S0 -1.81% [-3.09% to -0.54%], NNT 55; E-value 1.65; Figure 3C). This excess S3 benefit persisted across four negative-balance cutoffs (< 0.0 to < -1.5 L/day; Figure 3D and Table S11) and in Landmark-72 h survivor conditioning excluding immortal-time bias (MIMIC-IV S3 ARD -11.04% vs S0 -5.21%; eICU-CRD S3 -3.82% vs S0 -2.12%). By contrast, unconditioned loop diuretic exposure (furosemide 24-48 h) remained neutral in both cohorts (MIMIC-IV S3 OR 1.000 [0.875-1.143]; eICU-CRD S3 OR 0.932 [0.753-1.154]).')

    add_heading_cc(doc, 'Clean Crystalloid Bolus Responsiveness, Subgroups, and Comprehensive Sensitivity Audit', level=2)
    add_body_p(doc, 'Among 11,570 MIMIC-IV patients receiving clean isotonic crystalloid boluses without concurrent vasopressor escalation, pre-bolus-MAP-adjusted hemodynamic responsiveness was significantly blunted in S2 Vasodilated and S3 Congested-Cardiorenal across all three response definitions (Figure 4A and Additional File 1: Table S15): primary delta MAP >= 10% (S2 OR 0.630 [0.560-0.708]; S3 OR 0.723 [0.633-0.827]), delta MAP >= 5 mmHg (S2 OR 0.648; S3 OR 0.745), and delta MAP >= 15% (S2 OR 0.569; S3 OR 0.689; all P < 0.0001).')
    add_body_p(doc, 'All ten methodological, missingness, and transportability sensitivity batteries corroborated the primary findings (Figure 4B-D and Additional File 1: Figures S3–S4, Tables S8–S14): (1) Missingness audit confirmed steep S3-versus-S0 mortality gradients among patients without CVP monitoring (MIMIC-IV 27.5% vs 8.2%; eICU-CRD 15.3% vs 3.9%; Figure S3A), with <1.6% OR shift after adjusting for observed-feature count and CVP availability (MIMIC-IV 2.238 -> 2.274; eICU-CRD 1.825 -> 1.839); (2) In 10-indicator LOFO ablation, dropping CVP (ARI 0.673, OR 2.275) or NT-proBNP (ARI 0.656, OR 2.274) left S3 risk unchanged, and across all 10 single-feature drops S3 OR stayed tightly bounded between 1.964 and 2.430 (Figure 4B); (3) Increasing posterior certainty thresholds monotonically strengthened S3 risk in MIMIC-IV (All: 2.238 -> P_max >= 0.70 [70.3%]: 2.460 -> >= 0.80 [57.1%]: 2.481 -> >= 0.90 [40.3%]: 2.664; eICU-CRD 1.825 -> 1.916; Table S8); (4) Alternative algorithms and exclusions—including median-imputed k-means (OR 2.293), high-completeness >= 8 features (OR 3.337), EM-GMM K=3 (2.259) and K=5 (2.571), hospital mortality (2.111), Landmark-72 h survivors (1.677), excluding baseline CKD (2.429), and excluding cardiac/CVICU stays (1.978)—uniformly confirmed excess S3 risk (Figure 4C and Table S9); (5) Cross-ICU transportability confirmed significant S3 mortality elevation across 10 of 11 ICU unit types (MIMIC-IV OR 1.49 in SICU to 6.22 in CVICU; eICU-CRD OR 1.81 in MICU to 2.38 in SICU; Neuro ICU 1.15 [0.90-1.46]; Figure S4 and Table S13); and (6) S3 predicted significantly higher mortality across all 20 clinical subgroups in both databases (all P < 0.0001; Figure 4D). VanderWeele & Ding E-values ranged from 1.65 to 2.36 (lower CI bounds 1.45-2.22; Table S14).')

    # ---------------- DISCUSSION ----------------
    add_heading_cc(doc, 'Discussion', level=1)
    add_body_p(doc, 'In this dual-database investigation of 145,667 critically ill adults across 207 ICUs, we demonstrate that an exact marginalized EM-GMM resolves four reproducible, missing-tolerant volume subtypes directly from routine EHR data without requiring invasive monitoring or complete-case deletion. Three findings carry immediate translational relevance for critical care practice and clinical trial design.')
    add_body_p(doc, 'First, our study bridges the gap between bedside ultrasound congestion frameworks (such as VExUS) [22-25] and scalable EHR phenotyping. While VExUS and pulmonary ultrasound offer direct anatomical visualization of venous congestion, they are rarely documented in structured EHR fields. By jointly modeling central filling pressures, natriuretic stretch, perfusion pressure, lactate, renal filtration, hemodilution, urine output, and net balance while analytically marginalizing unobserved variables [37], our framework identifies the high-risk S3 Congested-Cardiorenal subtype with >93% centroid cosine fidelity across 206 external hospitals—even among the >75% of patients lacking CVP catheters. Crucially, S3 showed strong external biological convergence with radiographic pulmonary edema (41.2%), severe KDIGO Stage 2-3 AKI (OR 5.79), 7-day RRT (OR 13.36), elevated PADP, and impaired oxygenation, aligning directly with cardiorenal congestion physiology [26-29], and proved invariant to dropping any single biomarker in LOFO ablation.')
    add_body_p(doc, 'Second, our landmark-24 h dynamic transition analysis demonstrates that Day-1 volume status is modifiable and that Day-2 reassessment is the decisive prognostic inflection point. Nearly 38%-44% of Day-1 S3 patients transitioned out of the congested phenotype by 48 h, and their adjusted mortality normalized completely in eICU-CRD (OR 1.04) and fell sharply in MIMIC-IV (OR 1.19), whereas persistent or new-onset S3 doubled mortality risk. This mirrors dynamic trajectory insights in sepsis subphenotyping [33] and provides quantitative justification for the four-phase ROSE (Resuscitation, Optimization, Stabilization, Evacuation) stewardship model [14, 15], pinpointing the 24-48 h window as the critical checkpoint to pivot from resuscitation to active de-escalation.')
    add_body_p(doc, 'Third, our dual-scale and overlap-weighted HTE analyses reconcile a longstanding paradox in fluid management trials [2, 9-12, 31, 34, 41]. When evaluated on the multiplicative OR scale alone, active decongestion (< -0.5 L/day) appeared homogeneous across subtypes (ROR ~1.0). Yet because baseline mortality in S3 is 3- to 4-fold higher than in S0, an identical relative risk reduction translates into a 2.1- to 2.4-fold larger causal absolute survival benefit in S3 under exact overlap-weighted covariate balance (SMD = 0.000; MIMIC-IV OW ARD -13.22% [NNT 8] vs -5.53% [NNT 18]; eICU-CRD OW ARD -3.83% vs -1.81%), persisting across Landmark-72 h immortal-time checks and four negative-balance cutoffs. Equally important, unconditioned loop diuretic administration (furosemide 24-48 h) was neutral in both cohorts—indicating that prescribing a diuretic without achieving physiological negative fluid balance does not improve outcomes, likely reflecting diuretic resistance and confounding by indication. Together with our finding of consistently blunted crystalloid bolus responsiveness in S2 and S3 across three delta-MAP thresholds, these data explain why untargeted fluid restriction trials [9, 10] dilute benefit across heterogeneous populations: S2 vasodilated patients fail to respond to boluses due to vasoplegia (requiring earlier vasopressors), whereas S3 congested patients sit on the flat portion of the Frank-Starling curve and stand to gain the largest absolute survival benefit from protocolized decongestion—potentially requiring stepped diuretic combinations or ultrafiltration when loop diuretic monotherapy fails [12, 26].')
    add_body_p(doc, 'Our study has limitations. First, as an observational study, associations between negative fluid balance and survival remain susceptible to residual unmeasured confounding; however, exact propensity-score overlap weighting (SMD = 0.000), Landmark-72 h immortal-time conditioning, E-values of 1.65-2.36 [42], and replication across 206 external hospitals substantially strengthen causal plausibility. Second, MIMIC-IV and eICU-CRD differ in natriuretic peptide assays (NT-proBNP vs BNP), fluid charting granularity, and mortality ascertainment (28-day vs in-hospital), which explains differences in absolute risk magnitudes while reinforcing directional and relative replication. Third, we lacked prospective bedside echocardiography or VExUS Doppler measurements to correlate S3 directly with hepatic/portal/renal venous pulsatility; prospective validation pairing EHR-derived S3 probability with bedside VExUS and lung ultrasound is an immediate next step.')

    # ---------------- CONCLUSIONS ----------------
    add_heading_cc(doc, 'Conclusions', level=1)
    add_body_p(doc, 'Across 145,667 critically ill adults in two independent US ICU databases, missing-tolerant exact marginalized EM-GMM identifies four reproducible dynamic volume subtypes without complete-case deletion or imputation bias. Day-2 phenotype persistence—rather than Day-1 congestion alone—determines mortality, crystalloid bolus responsiveness is blunted in vasodilated (S2) and congested-cardiorenal (S3) states, and achieving active decongestion (< -0.5 L/day) confers a more than twofold greater causal absolute survival benefit in S3. Dynamic volume subtyping offers an immediately deployable, EHR-native tool for individualized fluid stewardship and predictive enrichment in future deresuscitation trials.')

    # ---------------- ABBREVIATIONS & DECLARATIONS ----------------
    add_heading_cc(doc, 'List of Abbreviations', level=1)
    add_body_p(doc, 'AKI: Acute kidney injury; APACHE IV: Acute Physiology and Chronic Health Evaluation IV; ARD: Absolute risk difference; ARI: Adjusted Rand index; AUROC: Area under the receiver operating characteristic curve; BIC: Bayesian information criterion; BNP: B-type natriuretic peptide; BUN: Blood urea nitrogen; CHF: Congestive heart failure; CI: Confidence interval; CKD: Chronic kidney disease; CVP: Central venous pressure; CXR: Chest radiograph; EHR: Electronic health record; EM-GMM: Expectation-maximization Gaussian mixture model; ESRD: End-stage renal disease; HTE: Heterogeneity of treatment effect; ICU: Intensive care unit; IMV: Invasive mechanical ventilation; KDIGO: Kidney Disease: Improving Global Outcomes; LOFO: Leave-one-feature-out; LOS: Length of stay; MAP: Mean arterial pressure; MNAR: Missing not at random; NNT: Number needed to treat; NRI: Net reclassification improvement; NT-proBNP: N-terminal pro-B-type natriuretic peptide; OR: Odds ratio; OW: Overlap weighting; PADP: Pulmonary artery diastolic pressure; PCA: Principal component analysis; ROR: Ratio of odds ratios; RRT: Renal replacement therapy; SMD: Standardized mean difference; VExUS: Venous Excess Ultrasound.')

    add_heading_cc(doc, 'Declarations', level=1)
    add_body_p(doc, 'Both MIMIC-IV v3.1 and eICU-CRD v2.0 are publicly available, deidentified critical care databases hosted on PhysioNet. Institutional review board approval and individual patient informed consent were waived by the respective host institutions (Beth Israel Deaconess Medical Center / MIT and Philips eICU Research Institute). All analyses complied with PhysioNet credentialed data use agreements.', bold_prefix='Ethics approval and consent to participate: ')
    add_body_p(doc, 'Not applicable (deidentified retrospective database study).', bold_prefix='Consent for publication: ')
    add_body_p(doc, 'The MIMIC-IV v3.1 and eICU-CRD v2.0 datasets are available to credentialed researchers via PhysioNet. All reproducible analysis code, model parameters, and aggregate summary tables are publicly available in the companion open-source repository.', bold_prefix='Availability of data and materials: ')
    add_body_p(doc, 'The authors declare that they have no competing interests.', bold_prefix='Competing interests: ')
    add_body_p(doc, '[Funding sources to be completed by the authors].', bold_prefix='Funding: ')
    add_body_p(doc, '[Author contributions to be completed by the authors].', bold_prefix='Authors\' contributions: ')
    add_body_p(doc, 'We thank the Laboratory for Computational Physiology at MIT and the Philips eICU Research Institute for maintaining the MIMIC-IV and eICU-CRD databases.', bold_prefix='Acknowledgements: ')

    # ---------------- REFERENCES (42 Verified) ----------------
    doc.add_page_break()
    add_heading_cc(doc, 'References', level=1)
    for ref in REFERENCES_42:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2.5)
        p.paragraph_format.left_indent = Inches(0.28)
        p.paragraph_format.first_line_indent = Inches(-0.28)
        r = p.add_run(ref)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(9.5)
        r.font.color.rgb = DARK

    # ---------------- MAIN TABLE 1 (Consolidated Dual-DB Profiles) ----------------
    doc.add_page_break()
    add_heading_cc(doc, 'Table 1. Baseline Physiological Profiles, External Validators, and Clinical Outcomes Across the Four Volume Subtypes in MIMIC-IV Derivation (N = 50,255) and eICU-CRD Zero-Refit External Validation (N = 95,412)', level=2)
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
    style_three_line_table(tbl1, t1_headers, t1_rows, font_size=8.0)
    add_body_p(doc, 'Values are medians (full IQRs provided in Additional File 1 and Excel workbook). *NP: NT-proBNP in MIMIC-IV; BNP in eICU-CRD. †External validators excluded from clustering: Day-1 chest radiograph pulmonary edema and 7-day KDIGO AKI in MIMIC-IV; APACHE IV and PaO2/FiO2 ratio in eICU-CRD. ‡28-day mortality in MIMIC-IV; hospital mortality in eICU-CRD.', space_after=8, italic=True)

    # ---------------- MAIN TABLE 2 (Dynamic Trajectories + Dual-Scale & OW Causal Fluid HTE) ----------------
    add_heading_cc(doc, 'Table 2. Dynamic Day 1 → Day 2 Trajectory Phenotypes, Incremental Prognostic Value, and Dual-Scale / Overlap-Weighted Fluid Treatment Heterogeneity in Landmark-24 h Cohorts', level=2)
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
        ['Panel A: Day 1 → Day 2 Dynamic Trajectories', '', '', '', ''],
        ['Persistently Non-Congested (Ref)', '1.00 (Ref)', f"{md[0]['Rate_pct']:.2f}% (n={md[0]['N']:,})", '1.00 (Ref)', f"{ed[0]['Rate_pct']:.2f}% (n={ed[0]['N']:,})"],
        ['Early-Resolved S3 (S3 → non-S3)', f"{md[1]['Adj_OR']:.2f} ({md[1]['CI_lo']:.2f}–{md[1]['CI_hi']:.2f})", f"{md[1]['Rate_pct']:.2f}% (n={md[1]['N']:,})", f"{ed[1]['Adj_OR']:.2f} ({ed[1]['CI_lo']:.2f}–{ed[1]['CI_hi']:.2f})", f"{ed[1]['Rate_pct']:.2f}% (n={ed[1]['N']:,})"],
        ['New-Onset S3 (non-S3 → S3)', f"{md[2]['Adj_OR']:.2f} ({md[2]['CI_lo']:.2f}–{md[2]['CI_hi']:.2f})", f"{md[2]['Rate_pct']:.2f}% (n={md[2]['N']:,})", f"{ed[2]['Adj_OR']:.2f} ({ed[2]['CI_lo']:.2f}–{ed[2]['CI_hi']:.2f})", f"{ed[2]['Rate_pct']:.2f}% (n={ed[2]['N']:,})"],
        ['Persistent S3 (S3 → S3)', f"{md[3]['Adj_OR']:.2f} ({md[3]['CI_lo']:.2f}–{md[3]['CI_hi']:.2f})", f"{md[3]['Rate_pct']:.2f}% (n={md[3]['N']:,})", f"{ed[3]['Adj_OR']:.2f} ({ed[3]['CI_lo']:.2f}–{ed[3]['CI_hi']:.2f})", f"{ed[3]['Rate_pct']:.2f}% (n={ed[3]['N']:,})"],
        ['Head-to-Head: Persistent vs Early-Resolved S3', fmt_or(mpvr), 'P < 0.0001 (E = 2.34)', fmt_or(epvr), 'P < 0.0001 (E = 1.82)'],
        ['Incremental AUROC (Base → +D1 → +D1+D2)', f"{im['M1_Baseline_AUROC']:.4f}→{im['M2_PlusD1_AUROC']:.4f}→{im['M3_PlusD1D2_AUROC']:.4f}", f"D2 NRI +{im['M3_vs_M2_NRI']:.3f}", f"{ie['M1_Baseline_AUROC']:.4f}→{ie['M2_PlusD1_AUROC']:.4f}→{ie['M3_PlusD1D2_AUROC']:.4f}", f"D2 NRI +{ie['M3_vs_M2_NRI']:.3f}"],
        ['Panel B: Dual-Scale & Overlap-Weighted Fluid HTE (S0 vs S3)', '', '', '', ''],
        ['Positive Balance (+1 L/day): S0 vs S3', f"S0 {fmt_or(hte['mimic_cont_death28d']['or_s0'])}\nS3 {fmt_or(hte['mimic_cont_death28d']['or_s3'])}", f"S0 +{hte['mimic_cont_death28d']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 +{hte['mimic_cont_death28d']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%", f"S0 {fmt_or(hte['eicu_cont_hosp_death']['or_s0'])}\nS3 {fmt_or(hte['eicu_cont_hosp_death']['or_s3'])}", f"S0 +{hte['eicu_cont_hosp_death']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 +{hte['eicu_cont_hosp_death']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%"],
        ['Active Decongestion (< −0.5 L/day): Marginal', f"S0 {fmt_or(hte['mimic_negbal_death28d']['or_s0'])}\nS3 {fmt_or(hte['mimic_negbal_death28d']['or_s3'])}", f"S0 {hte['mimic_negbal_death28d']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}% (NNT 16)\nS3 {hte['mimic_negbal_death28d']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}% (NNT 8)", f"S0 {fmt_or(hte['eicu_negbal_hosp_death']['or_s0'])}\nS3 {fmt_or(hte['eicu_negbal_hosp_death']['or_s3'])}", f"S0 {hte['eicu_negbal_hosp_death']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 {hte['eicu_negbal_hosp_death']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%"],
        ['Overlap-Weighted (< −0.5 L/day, SMD = 0.000)', f"S0 {ow_m['S0']['OW_OR']:.2f} ({ow_m['S0']['OW_OR_CI_lo']:.2f}–{ow_m['S0']['OW_OR_CI_hi']:.2f})\nS3 {ow_m['S3']['OW_OR']:.2f} ({ow_m['S3']['OW_OR_CI_lo']:.2f}–{ow_m['S3']['OW_OR_CI_hi']:.2f})", f"S0 {ow_m['S0']['OW_ARD_pct']:.2f}% (NNT 18)\nS3 {ow_m['S3']['OW_ARD_pct']:.2f}% (NNT 8, 2.39×)", f"S0 {ow_e['S0']['OW_OR']:.2f} ({ow_e['S0']['OW_OR_CI_lo']:.2f}–{ow_e['S0']['OW_OR_CI_hi']:.2f})\nS3 {ow_e['S3']['OW_OR']:.2f} ({ow_e['S3']['OW_OR_CI_lo']:.2f}–{ow_e['S3']['OW_OR_CI_hi']:.2f})", f"S0 {ow_e['S0']['OW_ARD_pct']:.2f}% (NNT 55)\nS3 {ow_e['S3']['OW_ARD_pct']:.2f}% (NNT 26, 2.12×)"],
        ['Furosemide (24–48 h, unconditioned): S0 vs S3', f"S0 {fmt_or(hte['mimic_furo_death28d']['or_s0'])}\nS3 {fmt_or(hte['mimic_furo_death28d']['or_s3'])}", f"S0 +{hte['mimic_furo_death28d']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 {hte['mimic_furo_death28d']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%", f"S0 {fmt_or(hte['eicu_furo_hosp_death']['or_s0'])}\nS3 {fmt_or(hte['eicu_furo_hosp_death']['or_s3'])}", f"S0 +{hte['eicu_furo_hosp_death']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 {hte['eicu_furo_hosp_death']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%"],
    ]
    tbl2 = doc.add_table(rows=1, cols=len(t2_headers))
    style_three_line_table(tbl2, t2_headers, t2_rows, font_size=7.9)
    add_body_p(doc, 'All eICU-CRD models incorporate hospital-clustered robust standard errors across 206 US hospitals. Propensity-score overlap weighting achieved exact covariate balance (post-weighting SMD = 0.000 across all covariates). Full 4-subtype HTE, OW, and sensitivity estimates are provided in Additional File 1: Tables S4 and S8–S15.', space_after=8, italic=True)

    # ---------------- MAIN FIGURES 1-4 (Upgraded Top-Journal 4-Panel Figures) ----------------
    fig_specs = [
        ('Fig1_Subtype_Profiles_and_Validation.png',
         'Figure 1. Latent Phenotypic Manifold, Harmonized 10-Indicator Signatures, Six-Domain Radar Profiles, and External Clinical Validation of the Four Dynamic Volume Subtypes.',
         'A Two-dimensional PCA latent manifold (PC1 23.0%, PC2 17.1% variance explained) of MIMIC-IV derivation patients (N = 8,000 stratified sample) with 1.5-SD concentration ellipses and subtype centroids. B Standardized 10-indicator Z-score heatmap across S0–S3 in MIMIC-IV (N = 50,255) paired with zero-refit eICU-CRD external projection centroid cosine similarities (0.934–0.988 across 206 hospitals, N = 95,412). C Six-domain polar radar signature contrasting S3 Congested-Cardiorenal (crimson) against S0–S2. D Cleveland lollipop plot of independent external clinical validators excluded from clustering (28-day and hospital mortality, 7-day KDIGO AKI, and Day-1 radiographic pulmonary edema).'),
        ('Fig2_Dynamic_Sankey_and_Trajectories.png',
         'Figure 2. Dynamic Day 1 → Day 2 Subtype Transitions (Alluvial Diagrams), Adjusted Trajectory Mortality, and Incremental Prognostic Value in Landmark-24 h Cohorts.',
         'A, B Dual-database Day 1 (0–24 h) to Day 2 (24–48 h) alluvial Sankey diagrams in MIMIC-IV (N = 29,956) and eICU-CRD (N = 53,874), showing that 44.2% and 38.0% of Day-1 S3 patients resolve by Day 2. C Dual-database multivariable adjusted mortality odds ratios (95% CI) for the four trajectory phenotypes relative to Persistently Non-Congested patients, with head-to-head Persistent versus Early-Resolved S3 comparisons (MIMIC-IV OR 2.21, eICU-CRD OR 1.57; both P < 0.0001). D Stepwise incremental AUROC and Day-2 category-free NRI (+0.317 in MIMIC-IV; +0.244 in eICU-CRD) over baseline clinical models.'),
        ('Fig3_DualScale_Fluid_HTE_and_NNT.png',
         'Figure 3. Nonlinear Fluid Balance Dose-Response Curves, Causal Overlap-Weighted Active Decongestion Benefit (ARD & NNT), and Multi-Threshold / Landmark-72 h Sensitivity.',
         'A, B Adjusted nonlinear fluid balance dose-response curves (with 95% CI bands) from −2.5 to +4.0 L/day across S0–S3 in MIMIC-IV (28-day mortality) and eICU-CRD (hospital mortality). C Causal propensity-score overlap-weighted absolute risk differences (OW ARD, exact covariate balance SMD = 0.000) and implied NNT for active decongestion (< −0.5 L/day), confirming a 2.39× larger benefit in MIMIC-IV S3 (NNT 8 vs 18) and 2.12× larger benefit in eICU-CRD S3 (NNT 26 vs 55). D Multi-threshold decongestion sensitivity across four negative-balance cutoffs (< 0.0 to < −1.5 L/day), alongside Landmark-72 h immortal-time verification and unconditioned furosemide neutrality.'),
        ('Fig4_Bolus_Subgroups_and_Robustness.png',
         'Figure 4. Clean Crystalloid Bolus Responsiveness Across Three Definitions, 10-Indicator LOFO Ablation, 12-Battery Methodological Sensitivity Forest Plot, and Dual-Database Clinical Subgroups.',
         'A Pre-bolus-MAP-adjusted odds ratios for clean crystalloid bolus responsiveness (N = 11,570) across three delta-MAP thresholds (>= 5 mmHg, >= 10%, >= 15%), showing consistently blunted response in S2 and S3. B Leave-one-feature-out (LOFO) 10-indicator ablation confirming tightly bounded S3 mortality ORs (1.96–2.43) and ARI stability even upon omitting CVP or NT-proBNP. C Twelve-row methodological, alternative-endpoint, and exclusion sensitivity forest plot in MIMIC-IV (including severe KDIGO Stage 2–3 AKI OR 5.79, 7-day RRT OR 13.36, k-means, K=3/K=5, and E-value 2.36). D Consistency of S3 versus S0 adjusted mortality across 20 clinical strata in MIMIC-IV and eICU-CRD (all P < 0.0001).'),
    ]
    for fname, ftitle, fcap in fig_specs:
        doc.add_page_break()
        add_heading_cc(doc, ftitle, level=2)
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(FIG_DIR / fname), width=Inches(6.7))
        add_body_p(doc, fcap, space_after=6, italic=True)

    out_docx = OUT_DIR / '01_Manuscript_Dynamic_Volume_Subtypes_CriticalCare.docx'
    doc.save(out_docx)
    print(f"Saved upgraded Critical Care manuscript (4 Figs + 2 Tables = 6 display items, 42 refs): {out_docx}")


def build_cover_letter():
    doc = Document()
    set_doc_defaults(doc)
    add_body_p(doc, 'December 16, 2026', space_after=10)
    add_body_p(doc, 'Professor Jean-Louis Vincent\nEditor-in-Chief\nCritical Care', space_after=10)
    add_body_p(doc, 'Dear Professor Vincent,', space_after=8)
    add_body_p(doc, 'We are pleased to submit our original Research Article entitled "Missing-Tolerant Dynamic Volume Subtyping, Day-2 Phenotype Transitions, and Dual-Scale Fluid Treatment Heterogeneity Across 145,667 Critically Ill Adults: A Dual-Database Derivation and Multicenter External Validation Study" for consideration for publication in Critical Care.')
    add_body_p(doc, 'Despite overwhelming observational evidence linking positive fluid balance and venous congestion to organ failure and death, recent landmark randomized trials of uniform restrictive versus liberal fluid strategies (CLASSIC, CLOVERS) have been neutral. A key barrier to precision fluid stewardship—and to scaling emerging "fluid tolerance" concepts beyond specialized ultrasound cohorts—is that routine ICU volume indicators exhibit severe, informative missingness (central venous pressure is measured in only 17%–26% of ICU stays and natriuretic peptides in 5%–14%), causing complete-case clustering to discard most critically ill patients and imputation to distort unobserved extremes.')
    add_body_p(doc, 'In this study of 145,667 critically ill adults across MIMIC-IV v3.1 (derivation, N = 50,255) and eICU-CRD v2.0 (multicenter external validation across 206 US hospitals, N = 95,412), we address these gaps with five novel contributions directly aligned with the readership of Critical Care:')
    add_body_p(doc, '1. Missing-Tolerant EHR-Native Subtyping: Using an exact marginalized expectation-maximization Gaussian mixture model (EM-GMM), we derive four reproducible volume subtypes without complete-case deletion or imputation. Zero-refit projection onto 206 external hospitals yields centroid cosine similarities of 0.934–0.988, with <1.6% OR shift after adjusting for missingness and CVP availability, and full invariance across 10-indicator leave-one-feature-out ablations.', space_after=4)
    add_body_p(doc, '2. Day-2 Reassessment as the Decisive Prognostic Window: Nearly 38%–44% of Day-1 S3 Congested-Cardiorenal patients resolve by Day 2 and return near baseline risk (eICU OR 1.04, P = 0.42), whereas Persistent S3 carries 1.57- to 2.21-fold higher mortality (both P < 0.0001; Day-2 incremental NRI +0.24 to +0.32).', space_after=4)
    add_body_p(doc, '3. Causal Overlap-Weighted & Dual-Scale Fluid Treatment Heterogeneity: Achieving active decongestion (< −0.5 L/day) shows similar multiplicative ORs across subtypes but produces a 2.1- to 2.4-fold larger causal absolute survival benefit in S3 under exact propensity-score overlap weighting (all covariate SMD = 0.000; MIMIC-IV OW ARD −13.22% [NNT 8] vs −5.53% [NNT 18]; eICU-CRD OW ARD −3.83% [NNT 26] vs −1.81% [NNT 55]), persisting in Landmark-72 h immortal-time checks and across four negative-balance cutoffs, whereas unconditioned furosemide exposure is neutral.', space_after=4)
    add_body_p(doc, '4. Blunted Crystalloid Bolus Responsiveness Across Three Definitions: Across 11,570 clean boluses without vasopressor escalation, pre-bolus-MAP-adjusted hemodynamic responsiveness is consistently impaired in both S2 Vasodilated (OR 0.57–0.65) and S3 Congested-Cardiorenal (OR 0.69–0.75) phenotypes across delta-MAP >= 5 mmHg, >= 10%, and >= 15% definitions.', space_after=4)
    add_body_p(doc, '5. Rigorous 10-Battery Methodological & Transportability Audit: Primary findings replicate across posterior certainty thresholds (P_max >= 0.70–0.90), alternative algorithms (k-means, high-completeness, K=3/K=5), hard organ endpoints (severe KDIGO Stage 2–3 AKI OR 5.79; 7-day RRT OR 13.36), 10 of 11 distinct ICU unit types, and VanderWeele & Ding E-value stress tests (1.65–2.36).', space_after=8)
    add_body_p(doc, 'This manuscript is original, has not been published previously, and is not under consideration elsewhere. The main text adheres strictly to Critical Care formatting (6 main display items: 2 Tables and 4 Multi-Panel Figures, 42 references, Graphical Abstract, Electronic Supplementary Material [Figures S1–S4, Tables S1–S15], and TRIPOD+AI/STROBE checklists). All reproducible analysis scripts will be made openly available upon publication.')
    add_body_p(doc, 'Thank you for considering our manuscript. We look forward to your editorial evaluation.')
    add_body_p(doc, 'Sincerely,\n\n[Corresponding Author Name, MD/PhD]\nOn behalf of all co-authors\n[Department of Critical Care Medicine]\n[Institution, City, Country]\n[Email Address]', space_after=4)
    out_cl = OUT_DIR / '02_Cover_Letter_CriticalCare.docx'
    doc.save(out_cl)
    print(f"Saved upgraded Cover Letter: {out_cl}")


def build_supplementary_material():
    doc = Document()
    set_doc_defaults(doc)
    add_heading_cc(doc, 'Additional File 1: Electronic Supplementary Material', level=1)
    add_body_p(doc, 'Missing-Tolerant Dynamic Volume Subtyping, Day-2 Phenotype Transitions, and Dual-Scale Fluid Treatment Heterogeneity Across 145,667 Critically Ill Adults', italic=True)

    add_heading_cc(doc, 'Supplementary Methods', level=2)
    add_body_p(doc, '1. Exact Marginalized Diagonal EM-GMM: Let x_i in R^D denote the D = 10 standardized physiological indicators for patient i, with observed index set O_i subseteq {1, ..., D}. Under a K-component diagonal Gaussian mixture model with mixing weights pi_k, component means mu_{k,j}, and component variances sigma^2_{k,j} (floored at 0.05 for numerical stability), the exact marginal log-likelihood for patient i in component k integrates analytically over missing dimensions: log p(x_{i, O_i} | z_i = k) = -0.5 * sum_{j in O_i} [ log(2 * pi * sigma^2_{k,j}) + (x_{i,j} - mu_{k,j})^2 / sigma^2_{k,j} ]. In the E-step, posterior responsibilities gamma_{i,k} are computed via log-sum-exp normalization. In the M-step, each feature-specific parameter (mu_{k,j}, sigma^2_{k,j}) is updated using only patients with j in O_i weighted by gamma_{i,k}.')
    add_body_p(doc, '2. Propensity-Score Overlap Weighting (OW): Within each volume subtype, propensity scores e(X_i) = P(A_i = 1 | X_i) for achieving active decongestion (A_i = 1 if net fluid balance < -0.5 L/day) were estimated via logistic regression over baseline demographics, comorbidities, organ support, ICU type, and Day-1 severity (10 covariates in MIMIC-IV; 7 in eICU-CRD). Overlap weights w_i = 1 - e(X_i) for treated patients and w_i = e(X_i) for untreated patients target the clinically equipoise population (ATO) and guarantee exact mean balance (SMD = 0.000) across all included covariates [Li et al., JASA 2018].')
    add_body_p(doc, '3. Unmeasured Confounding Sensitivity (E-Value): Following VanderWeele and Ding [Ann Intern Med 2017], E-values were computed on the square-root risk-ratio approximation for common outcomes (RR ~ sqrt(OR)) as E = RR* + sqrt(RR* * (RR* - 1)), quantifying the minimum strength of association an unmeasured confounder would require with both exposure and outcome to explain away the observed point estimate and lower 95% CI bound.')

    for fname, ftitle in [
        ('FigS1_Model_Selection_BIC_ARI.png', 'Figure S1. EM-GMM Model Selection (BIC) and 5×80% Subsample Bootstrap Stability (ARI) in MIMIC-IV (K = 2–6).'),
        ('FigS2_4x4_Transition_Mortality_Heatmaps.png', 'Figure S2. Full 4×4 Day 1 → Day 2 Subtype Transition Mortality Heatmaps in MIMIC-IV (N = 29,956) and eICU-CRD (N = 53,874).'),
        ('FigS3_Missingness_and_OW_LovePlot.png', 'Figure S3. Missingness Audit Stratified by CVP Observation Status (Panel A) and Propensity-Score Overlap Weighting Covariate Balance Love Plots in MIMIC-IV and eICU-CRD (Panels B–C, Post-Weighting SMD = 0.000).'),
        ('FigS4_Cross_ICU_Transportability.png', 'Figure S4. Cross-ICU Transportability of S3 Congested-Cardiorenal Adjusted Mortality Risk Across 11 Distinct ICU Unit Types in MIMIC-IV (6 Units) and eICU-CRD (5 Units).'),
    ]:
        doc.add_page_break()
        add_heading_cc(doc, ftitle, level=2)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(FIG_DIR / fname), width=Inches(6.5))

    supp_csvs = [
        ('TableS1_model_selection.csv', 'Table S1. Exact Marginalized EM-GMM Model Selection Criteria and Bootstrap Stability (K = 2–6).'),
        ('TableS2_missingness_cvp_stratified.csv', 'Table S2. Missingness Sensitivity Audit: Mortality Gradient Across S0–S3 Stratified by CVP Observation Status.'),
        ('TableS3a_MIMIC_4x4_transitions.csv', 'Table S3a. Full 4×4 Day 1 → Day 2 Subtype Transition Counts and Mortality in MIMIC-IV (N = 29,956).'),
        ('TableS3b_eICU_4x4_transitions.csv', 'Table S3b. Full 4×4 Day 1 → Day 2 Subtype Transition Counts and Mortality in eICU-CRD (N = 53,874).'),
        ('TableS4_incremental_discrimination.csv', 'Table S4. Incremental Discrimination (AUROC), Calibration (Brier Score), and Net Reclassification Improvement (NRI).'),
        ('Table4_fluid_HTE_dualDB.csv', 'Table S5. Complete Dual-Scale Fluid Treatment Heterogeneity (OR, ROR, and Marginal ARD) Across All Four Subtypes.'),
        ('TableS6_bolus_responsiveness.csv', 'Table S6. Clean Crystalloid Bolus Hemodynamic Responsiveness (MIMIC-IV, N = 11,570).'),
        ('TableS7_subgroups_dualDB.csv', 'Table S7. Complete Clinical Subgroup Consistency Across 22 Strata in MIMIC-IV and eICU-CRD.'),
        ('TableS8_sensitivity_posterior_thresholds.csv', 'Table S8. Sensitivity Analysis 1: Posterior Assignment Certainty Thresholds (P_max >= 0.70, 0.80, 0.90) in MIMIC-IV and eICU-CRD.'),
        ('TableS9_sensitivity_methods_endpoints.csv', 'Table S9. Sensitivity Analysis 2–3: Alternative Clustering Algorithms (K-Means, High-Completeness, K=3/K=5), Alternative Organ Endpoints (Severe AKI, RRT, LOS), and Population Exclusions.'),
        ('TableS10_sensitivity_LOFO_ablation.csv', 'Table S10. Sensitivity Analysis 4: Leave-One-Feature-Out (LOFO) 10-Indicator Ablation Study (ARI and Adjusted S3 Mortality OR).'),
        ('TableS11_sensitivity_decongestion_thresholds.csv', 'Table S11. Sensitivity Analysis 5: Multi-Threshold Active Decongestion Cutoffs (< 0.0, < −0.5, < −1.0, < −1.5 L/day) in MIMIC-IV and eICU-CRD.'),
        ('TableS12_sensitivity_overlap_weighting.csv', 'Table S12. Sensitivity Analysis 6: Propensity-Score Overlap Weighting (Exact Covariate Balance SMD = 0.000) for Active Decongestion (< −0.5 L/day).'),
        ('TableS13_sensitivity_cross_icu_transportability.csv', 'Table S13. Sensitivity Analysis 8: Cross-ICU Unit Transportability Across 11 ICU Unit Types in MIMIC-IV and eICU-CRD.'),
        ('TableS14_sensitivity_e_values.csv', 'Table S14. Sensitivity Analysis 9: VanderWeele & Ding E-Values for Primary Prognostic, Trajectory, and Active Decongestion Associations.'),
        ('TableS15_sensitivity_bolus_definitions.csv', 'Table S15. Sensitivity Analysis 10: Clean Crystalloid Bolus Hemodynamic Responsiveness Across Three Delta-MAP Thresholds (>= 5 mmHg, >= 10%, >= 15%).'),
    ]
    for csv_name, title in supp_csvs:
        doc.add_page_break()
        add_heading_cc(doc, title, level=2)
        df = pd.read_csv(TAB_DIR / csv_name).fillna('—')
        for col in df.select_dtypes(include='float').columns:
            df[col] = df[col].map(lambda x: f"{x:.3f}" if abs(x) < 10 else f"{x:.2f}")
        tbl = doc.add_table(rows=1, cols=len(df.columns))
        fs = 6.8 if len(df.columns) >= 8 else 7.6
        style_three_line_table(tbl, list(df.columns), df.values.tolist(), font_size=fs)

    out_supp = OUT_DIR / '03_Additional_File_1_Supplementary_Material.docx'
    doc.save(out_supp)
    print(f"Saved upgraded Additional File 1 Supplementary Material (FigS1–S4, TableS1–S15): {out_supp}")


def build_checklists():
    doc = Document()
    set_doc_defaults(doc)
    add_heading_cc(doc, 'TRIPOD+AI and STROBE Reporting Compliance Checklist', level=1)
    add_body_p(doc, 'Mapped to Manuscript: "Missing-Tolerant Dynamic Volume Subtyping, Day-2 Phenotype Transitions, and Dual-Scale Fluid Treatment Heterogeneity Across 145,667 Critically Ill Adults"', italic=True)

    headers = ['Guideline / Item', 'Section / Topic', 'Checklist Requirement', 'Reported Location in Submission']
    rows = [
        ['TRIPOD+AI 1 / STROBE 1', 'Title', 'Identify study as developing/validating a multivariable model / cohort design', 'Title Page (Dual-Database Derivation & Multicenter External Validation)'],
        ['TRIPOD+AI 2 / STROBE 1b', 'Abstract', 'Structured summary of objectives, data sources, methods, results, conclusions', 'Abstract (Background, Methods, Results, Conclusions)'],
        ['TRIPOD+AI 3a–3c / STROBE 2–3', 'Background & Objectives', 'Clinical context, rationale for missing-tolerant subtyping, prespecified hypotheses', 'Background (Paragraphs 1–4)'],
        ['TRIPOD+AI 4–5 / STROBE 4–5', 'Data Sources & Eligibility', 'Describe derivation (MIMIC-IV v3.1) and external validation (eICU-CRD v2.0) eligibility', 'Methods: Study Design, Data Sources, and Reporting Standards'],
        ['TRIPOD+AI 6–7 / STROBE 7', 'Outcomes & Predictors', 'Clearly define 10 harmonized indicators, primary/secondary endpoints, and time windows', 'Methods: Variable Harmonization; External Validation Endpoints'],
        ['TRIPOD+AI 8 / STROBE 10', 'Sample Size', 'Explain cohort sizes (50,255 derivation; 95,412 external; 29,956 & 53,874 landmark-24 h)', 'Methods: Study Design; Results: Cohort Characteristics'],
        ['TRIPOD+AI 9 / STROBE 12c', 'Missing Data', 'Detail exact marginalized EM-GMM handling of missingness, CVP strata, and LOFO ablation', 'Methods; Fig 4B; Additional File 1: Fig S3A, Tables S2 & S10'],
        ['TRIPOD+AI 10–12 / STROBE 12', 'Model Building & Validation', 'Detail K selection (BIC, entropy, 5×80% Bootstrap ARI), zero-refit projection, k-means/K=3/K=5', 'Methods; Fig 1 & 4C; Additional File 1: Fig S1, Tables S1, S8–S9'],
        ['TRIPOD+AI 13–15 / STROBE 12e', 'Performance, HTE & Causal Sensitivity', 'Report AUROC, Brier, NRI, dual-scale OR + marginal/OW ARD (SMD=0.000), Landmark-72 h, E-values', 'Methods; Results; Table 2; Figs 2–4; Additional File 1: Fig S3B–C, Tables S4–S15'],
        ['TRIPOD+AI 16–17 / STROBE 12d', 'Transportability & Subgroups', 'Evaluate consistency across 11 ICU unit types and 20–22 clinical subgroups in both databases', 'Results; Fig 4D; Additional File 1: Fig S4, Tables S7 & S13'],
        ['TRIPOD+AI 18–21 / STROBE 13–17', 'Results Reporting', 'Report participant flow, subtype characteristics, external validation agreement, unadjusted & adjusted estimates', 'Results (Sections 1–5); Tables 1–2; Figures 1–4'],
        ['TRIPOD+AI 22–24 / STROBE 18–21', 'Discussion & Limitations', 'Interpret clinical implications, unmeasured confounding (E-values), assay/charting differences, VExUS', 'Discussion (Paragraphs 1–5); Conclusions'],
        ['TRIPOD+AI 25–27 / STROBE 22', 'Open Science & Ethics', 'Ethics waiver, data availability (PhysioNet), open-source code repository, funding, COI', 'Declarations; Companion GitHub Repository'],
    ]
    tbl = doc.add_table(rows=1, cols=4)
    style_three_line_table(tbl, headers, rows, font_size=8.3)
    out_chk = OUT_DIR / '04_TRIPOD_AI_and_STROBE_Checklist.docx'
    doc.save(out_chk)
    print(f"Saved upgraded TRIPOD+AI & STROBE Checklist: {out_chk}")


def build_excel_workbook():
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    sheets = [
        ('Table1_MIMIC', 'Table1_MIMIC_subtypes.csv'),
        ('Table2_eICU', 'Table2_eICU_projected_subtypes.csv'),
        ('Table3a_MIMIC_Traj', 'Table3a_MIMIC_dynamic_trajectories_death28d.csv'),
        ('Table3b_eICU_Traj', 'Table3b_eICU_dynamic_trajectories_hospdeath.csv'),
        ('Table4_Fluid_HTE', 'Table4_fluid_HTE_dualDB.csv'),
        ('S1_Model_Select', 'TableS1_model_selection.csv'),
        ('S2_CVP_Missing', 'TableS2_missingness_cvp_stratified.csv'),
        ('S3a_MIMIC_4x4', 'TableS3a_MIMIC_4x4_transitions.csv'),
        ('S3b_eICU_4x4', 'TableS3b_eICU_4x4_transitions.csv'),
        ('S4_Incremental', 'TableS4_incremental_discrimination.csv'),
        ('S6_Bolus_Resp', 'TableS6_bolus_responsiveness.csv'),
        ('S7_Subgroups', 'TableS7_subgroups_dualDB.csv'),
        ('S8_Posterior_Pmax', 'TableS8_sensitivity_posterior_thresholds.csv'),
        ('S9_Methods_Endpts', 'TableS9_sensitivity_methods_endpoints.csv'),
        ('S10_LOFO_Ablation', 'TableS10_sensitivity_LOFO_ablation.csv'),
        ('S11_Decong_Cutoffs', 'TableS11_sensitivity_decongestion_thresholds.csv'),
        ('S12_Overlap_Weight', 'TableS12_sensitivity_overlap_weighting.csv'),
        ('S13_Cross_ICU', 'TableS13_sensitivity_cross_icu_transportability.csv'),
        ('S14_E_Values', 'TableS14_sensitivity_e_values.csv'),
        ('S15_Bolus_Defs', 'TableS15_sensitivity_bolus_definitions.csv'),
    ]

    hdr_fill = PatternFill(start_color='1B4F72', end_color='1B4F72', fill_type='solid')
    alt_fill = PatternFill(start_color='F4F7F9', end_color='F4F7F9', fill_type='solid')
    hdr_font = Font(name='Times New Roman', size=10, bold=True, color='FFFFFF')
    body_font = Font(name='Times New Roman', size=10, color='222222')
    thin_side = Side(style='thin', color='D5D8DC')
    border = Border(bottom=thin_side)

    for sheet_name, csv_name in sheets:
        csv_path = TAB_DIR / csv_name
        if not csv_path.exists():
            continue
        df = pd.read_csv(csv_path).fillna('')
        ws = wb.create_sheet(title=sheet_name[:31])
        ws.append(list(df.columns))
        for j in range(1, len(df.columns) + 1):
            c = ws.cell(row=1, column=j)
            c.fill = hdr_fill
            c.font = hdr_font
            c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        for i, row in enumerate(df.values.tolist(), start=2):
            ws.append(row)
            for j in range(1, len(df.columns) + 1):
                c = ws.cell(row=i, column=j)
                c.font = body_font
                c.border = border
                if i % 2 == 1:
                    c.fill = alt_fill
                c.alignment = Alignment(horizontal='left' if j == 1 else 'center', vertical='center')
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 12), 42)
        ws.freeze_panes = 'A2'

    out_xlsx = OUT_DIR / 'Complete_Audit_Tables_DualDB.xlsx'
    wb.save(out_xlsx)
    print(f"Saved upgraded Excel workbook ({len(wb.sheetnames)} sheets): {out_xlsx}")


def update_chinese_report():
    md_path = OUT_DIR / '00_完整双库分析报告_中文详版.md'
    if not md_path.exists():
        return
    txt = md_path.read_text(encoding='utf-8')
    marker = '## 八、顶刊级 10 大维度敏感性分析与可视化全面升级'
    if marker in txt:
        txt = txt.split(marker)[0].rstrip() + '\n\n'
    appendix = f"""{marker}

为满足 *Critical Care* 顶刊审稿人对方法学稳健性、因果推断严谨性与图表美学的高标准要求，我们在原双库主分析基础上完成了 **10 大维度全套敏感性分析**（`sensitivity_results.json`、`TableS8`–`TableS15`）及 **9 幅顶刊级高信息密度多面板图表**（Times New Roman 字体、去饱和 *Nature Medicine / Lancet / Critical Care* 配色、300 dpi PNG + 矢量 PDF + LZW TIFF）。

### 8.1 10 大敏感性分析核心实证结果
1. **后验归属置信度分层（Table S8）**：按最大后验概率 $P_{{\\max}} \\ge 0.70 / 0.80 / 0.90$ 递增筛选高置信核心患者，MIMIC-IV 中 S3 相对 S0 的 28 天死亡调整 OR 单调递增：**2.238 (全队列) → 2.460 ($\\ge 0.70$, 70.3%) → 2.481 ($\\ge 0.80$, 57.1%) → 2.664 ($\\ge 0.90$, 40.3%)**；eICU-CRD 稳定维持 **1.825 → 1.970 → 1.960 → 1.916**。
2. **替代聚类算法与硬器官结局（Table S9，Fig 4C）**：中位数填补 K-Means ($K=4$) 与 EM-GMM 一致性 ARI = 0.459，S3 死亡 OR = **2.293 (2.067–2.545)**；高完整度子集（$\\ge 8$ 指标，N = 21,051）OR = **3.337 (2.856–3.899)**；$K=3$ 与 $K=5$ 均保持显著（OR **2.259**、**2.571**）。硬器官结局上，S3 发生 **KDIGO 2–3 期重度 AKI** 的调整 OR 达 **5.794 (5.152–6.516)**，**7 天 RRT** 调整 OR 高达 **13.362 (9.311–19.176)**；排除基线 CKD（OR **2.429**）或排除心脏/CVICU（OR **1.978**）结论不变。
3. **10 指标逐一剔除消融（LOFO Ablation，Table S10，Fig 4B）**：逐一剔除 10 项指标中的任意一项，S3 相对 S0 死亡 OR 始终紧缩在 **1.964–2.430** 极窄区间；剔除 **CVP**（ARI 0.673，OR **2.275**）或 **NT-proBNP**（ARI 0.656，OR **2.274**）几乎完全不影响分型与预后，证实模型不依赖单一有创监测指标。
4. **非线性液体平衡剂量-反应曲线与多阈值去充血验证（Table S11，Fig 3A–B, 3D）**：MIMIC-IV 中 S3 调整后 28 天死亡率随 24–72 h 液体平衡从 **−2.5 L/day 的 16.68%** 单调攀升至 **0.0 L/day 的 25.85%** 与 **+4.0 L/day 的 43.06%**；eICU-CRD 中 S3 从 **0.0 L/day 的 18.57%** 降至 **−2.5 L/day 的 13.76%**。在 `< 0.0 / < −0.5 / < −1.0 / < −1.5 L/day` 四个负平衡阈值下，S3 的绝对死亡获益持续大幅领先 S0。
5. **倾向评分重叠加权（Overlap Weighting）因果验证（Table S12，Fig 3C，Fig S3B–C）**：针对主动去充血（`< −0.5 L/day`）在各亚型内实施重叠加权，MIMIC-IV 10 项协变量与 eICU-CRD 7 项协变量加权后均实现 **精确平衡（所有 SMD = 0.000）**。因果 OW ARD 显示：MIMIC-IV S3 为 **−13.22% (−15.24% 至 −11.20%，NNT = 8)**，是 S0（**−5.53%，NNT = 18**）的 **2.39 倍**；eICU-CRD S3 为 **−3.83% (−6.06% 至 −1.60%，NNT = 26)**，是 S0（**−1.81%，NNT = 55**）的 **2.12 倍**。
6. **Landmark-72 h 存活者检验（排除永生时间偏倚，Fig 3D）**：剔除 72 h 内死亡患者后，主动去充血在 S3 的绝对获益仍超过 S0 两倍（MIMIC-IV S3 ARD **−11.04%** vs S0 **−5.21%**；eICU-CRD S3 **−3.82%** vs S0 **−2.12%**）。
7. **跨 11 类 ICU 单元外部可迁移性（Table S13，Fig S4）**：在 MIMIC-IV 6 类与 eICU-CRD 5 类共 11 个 ICU 专科单元中，10/11 个单元均显著复现 S3 超额死亡风险（MIMIC-IV OR 1.49–6.22；eICU-CRD OR 1.81–2.38；仅神经 ICU 1.15 呈边界趋势）。
8. **VanderWeele & Ding E-value 未测量混杂量化（Table S14）**：核心关联 E-value 介于 **1.65–2.36**（置信区间下限 **1.45–2.22**），表明需极强未测量混杂因子方可推翻主结论。
9. **清洁晶体 Bolus 反应性 3 种定义敏感性（Table S15，Fig 4A）**：在 $\\Delta\\text{{MAP}} \\ge 5\\text{{ mmHg}}$、$\\ge 10\\%$、$\\ge 15\\%$ 三种定义下，S2（OR **0.569–0.648**）与 S3（OR **0.689–0.745**）均呈现一致的扩容反应钝化。

### 8.2 顶刊级图表矩阵升级（4 主图 + 4 附图 + Graphical Abstract）
- **Fig 1**：A 2D PCA 潜空间流形 + 1.5-SD 置信椭圆；B 10 指标 Z-score 热图 + eICU 零重拟合余弦相似度条带；C 六维床旁雷达图；D 外部临床验证 Cleveland 棒棒糖图。
- **Fig 2**：A–B MIMIC/eICU Day 1→Day 2 桑基流图；C 双库轨迹森林图 + Persistent vs Early-Resolved 头对头对比；D 逐步增量 AUROC 与 Day-2 NRI。
- **Fig 3**：A–B 双库非线性液体平衡剂量-反应曲线（含 95% CI 带）；C 因果重叠加权 OW ARD 与 NNT 对比柱图；D 多阈值去充血敏感性 + Landmark-72 h 与速尿中性验证。
- **Fig 4**：A 3 种 Bolus 定义森林图；B 10 指标 LOFO 消融 + ARI 徽章；C 12 行方法学与硬终点敏感性森林图 + E-value；D 双库 20 亚组森林图。
- **Fig S1–S4**：模型选择 BIC/ARI（Fig S1）、双库 4×4 转移死亡热图（Fig S2）、CVP 缺失分层审计 + 双库 OW Love Plot（Fig S3）、跨 11 类 ICU 单元可迁移性森林图（Fig S4）。
- **Graphical Abstract**：宽屏三栏杂志摘要图（内嵌真实雷达图、轨迹死亡柱图与 OW ARD 获益图）。
"""
    md_path.write_text(txt + '\n' + appendix, encoding='utf-8')
    print(f"Updated Chinese report with Section 8: {md_path}")


def build_github_repo():
    if REPO_DIR.exists():
        shutil.rmtree(REPO_DIR)
    (REPO_DIR / 'src').mkdir(parents=True)
    (REPO_DIR / 'results').mkdir(parents=True)
    (REPO_DIR / 'figures').mkdir(parents=True)

    script_map = [
        ('01_extract_mimic_full.py', '01_extract_mimic_full.py'),
        ('02_extract_eicu_full.py', '02_extract_eicu_full.py'),
        ('03_run_full_dualdb_analysis.py', '03_run_full_dualdb_analysis.py'),
        ('08_run_comprehensive_sensitivity_analyses.py', '04_run_sensitivity_analyses.py'),
        ('09_generate_top_journal_figures.py', '05_generate_top_journal_figures.py'),
        ('10_sync_full_submission_v2.py', '06_build_submission_package.py'),
    ]
    for src_name, dst_name in script_map:
        src_p = SRC_TMP / src_name
        if src_p.exists():
            txt = src_p.read_text(encoding='utf-8')
            txt = txt.replace("'/Volumes/万剑华硬盘/数据库/项目20：公共数据库爬取/raw_data/mimiciv-3.1'", "os.environ.get('MIMIC_IV_DIR', './data/mimic-iv-3.1')")
            txt = txt.replace("'/Volumes/万剑华硬盘/数据库/项目20：公共数据库爬取/raw_data/eicu数据库/EICU 2.0数据'", "os.environ.get('EICU_CRD_DIR', './data/eicu-crd-2.0')")
            txt = txt.replace("'/Volumes/万剑华硬盘/液体管理/output/Dynamic_Volume_Subtypes_CC_v1'", "os.environ.get('OUTPUT_DIR', './output')")
            txt = txt.replace("'/Volumes/万剑华硬盘/液体管理/tmp/Dynamic_Volume_Subtypes_DualDB_20261215'", "os.environ.get('WORK_DIR', './work')")
            if 'import os' not in txt:
                txt = 'import os\n' + txt
            (REPO_DIR / 'src' / dst_name).write_text(txt, encoding='utf-8')

    for jname in ['master_results.json', 'sensitivity_results.json']:
        jp = OUT_DIR / jname
        if jp.exists():
            shutil.copy2(jp, REPO_DIR / 'results' / jname)
    for csv_f in sorted(TAB_DIR.glob('*.csv')):
        if not csv_f.name.startswith('._'):
            shutil.copy2(csv_f, REPO_DIR / 'results' / csv_f.name)

    for fig_name in [
        'Graphical_Abstract_CriticalCare.png',
        'Fig1_Subtype_Profiles_and_Validation.png',
        'Fig2_Dynamic_Sankey_and_Trajectories.png',
        'Fig3_DualScale_Fluid_HTE_and_NNT.png',
        'Fig4_Bolus_Subgroups_and_Robustness.png',
        'FigS1_Model_Selection_BIC_ARI.png',
        'FigS2_4x4_Transition_Mortality_Heatmaps.png',
        'FigS3_Missingness_and_OW_LovePlot.png',
        'FigS4_Cross_ICU_Transportability.png',
    ]:
        fp = FIG_DIR / fig_name
        if fp.exists():
            shutil.copy2(fp, REPO_DIR / 'figures' / fig_name)

    readme = """# Missing-Tolerant Dynamic Volume Subtyping in Critical Illness

Reproducible analysis pipeline for:
**"Missing-Tolerant Dynamic Volume Subtyping, Day-2 Phenotype Transitions, and Dual-Scale Fluid Treatment Heterogeneity Across 145,667 Critically Ill Adults: A Dual-Database Derivation and Multicenter External Validation Study"** (*Submitted to Critical Care*).

## Study Overview
- **Derivation Cohort**: MIMIC-IV v3.1 (`N = 50,255` adult first ICU stays, LOS >= 24 h, non-ESRD; landmark-24 h `N = 29,956`).
- **External Validation Cohort**: eICU-CRD v2.0 (`N = 95,412` across 206 US hospitals; landmark-24 h `N = 53,874`).
- **Method**: Exact Marginalized Diagonal EM-GMM across 10 harmonized volume/congestion indicators (zero complete-case deletion, zero imputation distortion), with zero-refit external projection.
- **Key Findings & 10-Battery Sensitivity Suite**:
  - Four reproducible subtypes (`S0`–`S3`; zero-refit eICU centroid cosine similarities `0.934–0.988`; LOFO 10-indicator ablation S3 OR `1.964–2.430`).
  - `Early-Resolved S3` normalizes risk by Day 2 (`eICU OR 1.04, P = 0.42`), whereas `Persistent S3` carries `1.57x–2.21x` higher mortality (`P < 0.0001`).
  - Active decongestion (`< -0.5 L/day`) yields a **2.1x–2.4x larger causal overlap-weighted (SMD = 0.000) absolute survival benefit in S3** (`MIMIC OW ARD -13.22% [NNT 8]` vs `-5.53% [NNT 18]`; `eICU OW ARD -3.83% [NNT 26]` vs `-1.81% [NNT 55]`), persisting across Landmark-72 h immortal-time checks and 4 negative-balance cutoffs, while unconditioned furosemide exposure is neutral.
  - Robust across posterior thresholds (`P_max >= 0.70–0.90`), k-means / K=3 / K=5, severe AKI (`OR 5.79`) & RRT (`OR 13.36`), 10/11 ICU unit types, E-values (`1.65–2.36`), and 3 clean bolus response definitions.

## Repository Structure
```text
github_repo_dynamic_volume_subtypes/
├── README.md
├── LICENSE
├── CITATION.cff
├── requirements.txt
├── .gitignore
├── src/
│   ├── 01_extract_mimic_full.py             # MIMIC-IV 3.1 cohort & 10-indicator extraction
│   ├── 02_extract_eicu_full.py              # eICU-CRD 2.0 cohort & 10-indicator extraction
│   ├── 03_run_full_dualdb_analysis.py       # Exact Marginalized EM-GMM, trajectories, HTE, bolus, MNAR
│   ├── 04_run_sensitivity_analyses.py       # 10-battery sensitivity suite (OW, LOFO, E-values, etc.)
│   ├── 05_generate_top_journal_figures.py   # 300-dpi Times New Roman multi-panel figures & GA
│   └── 06_build_submission_package.py       # Manuscript, Cover Letter, Supplements & Checklists
├── results/                                 # Aggregate summary tables & JSONs (NO patient-level data)
└── figures/                                 # Publication-ready PNG figures (Fig1–4, FigS1–S4, GA)
```

## Quickstart
```bash
pip install -r requirements.txt

export MIMIC_IV_DIR="/path/to/mimic-iv-3.1"
export EICU_CRD_DIR="/path/to/eicu-crd-2.0"
export WORK_DIR="./work"
export OUTPUT_DIR="./output"

python3 src/01_extract_mimic_full.py
python3 src/02_extract_eicu_full.py
python3 src/03_run_full_dualdb_analysis.py
python3 src/04_run_sensitivity_analyses.py
python3 src/05_generate_top_journal_figures.py
```

## Data Governance
No patient-level data are stored in this repository. Access to MIMIC-IV v3.1 and eICU-CRD v2.0 requires PhysioNet credentialing and completion of CITI training.
"""
    (REPO_DIR / 'README.md').write_text(readme, encoding='utf-8')
    (REPO_DIR / 'requirements.txt').write_text("numpy>=1.24\npandas>=2.0\nscipy>=1.10\nscikit-learn>=1.3\nstatsmodels>=0.14\nmatplotlib>=3.7\npillow>=10.0\nopenpyxl>=3.1\npython-docx>=1.1\n", encoding='utf-8')
    (REPO_DIR / '.gitignore').write_text("data/\nwork/\n*.pkl\n*.parquet\n*.csv.gz\n__pycache__/\n.DS_Store\n._*\n", encoding='utf-8')
    (REPO_DIR / 'LICENSE').write_text("MIT License\n\nCopyright (c) 2026 Authors\n\nPermission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the \"Software\"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED.\n", encoding='utf-8')
    (REPO_DIR / 'CITATION.cff').write_text("cff-version: 1.2.0\nmessage: \"If you use this software, please cite the accompanying manuscript.\"\ntitle: \"Missing-Tolerant Dynamic Volume Subtyping in Critical Illness\"\nversion: \"2.0.0\"\ndate-released: \"2026-12-16\"\nlicense: \"MIT\"\n", encoding='utf-8')
    print(f"Built synced GitHub repository at: {REPO_DIR}")


def main():
    m = json.loads((OUT_DIR / 'master_results.json').read_text())
    s = json.loads((OUT_DIR / 'sensitivity_results.json').read_text())
    build_main_manuscript(m, s)
    build_cover_letter()
    build_supplementary_material()
    build_checklists()
    build_excel_workbook()
    update_chinese_report()
    build_github_repo()


if __name__ == '__main__':
    main()
