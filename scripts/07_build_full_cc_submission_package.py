import json
import os
import shutil
from pathlib import Path
import pandas as pd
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
        sec.top_margin = Inches(0.9)
        sec.bottom_margin = Inches(0.9)
        sec.left_margin = Inches(0.9)
        sec.right_margin = Inches(0.9)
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


def style_three_line_table(table, headers, rows, font_size=9.0):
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
            r.font.bold = (j == 0 and (str(val).startswith('S3') or str(val).startswith('Persistent') or str(val).startswith('Panel ') or str(val).startswith('Head-to-Head')))
            r.font.color.rgb = DARK


# 40 Verified Vancouver-Style References (Standard BMC / Critical Care DOI notation)
REFERENCES_40 = [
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
]


def build_main_manuscript(m):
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
    add_body_p(doc, '6 main display items (2 Main Tables, 4 Multi-Panel Main Figures); 40 References; Graphical Abstract; Electronic Supplementary Material (Additional File 1: Supplementary Methods, Figures S1–S2, Tables S1–S6).', bold_prefix='Display Items & Supplements: ')
    add_body_p(doc, 'Fluid management; Venous congestion; Fluid tolerance; Dynamic subphenotypes; Gaussian mixture modeling; Treatment effect heterogeneity; Deresuscitation; Critical care.', bold_prefix='Keywords: ')

    doc.add_page_break()

    # ---------------- STRUCTURED ABSTRACT ----------------
    add_heading_cc(doc, 'Abstract', level=1)
    add_body_p(doc, 'Fluid administration in critical illness requires balancing restoration of tissue perfusion against iatrogenic venous congestion, yet large randomized trials of uniform restrictive versus liberal strategies have been neutral. Bedside volume assessment is hindered because key congestion markers such as central venous pressure (CVP) and natriuretic peptides are selectively measured, causing complete-case deletion or imputation distortion in conventional clustering. We aimed to derive and externally validate missing-tolerant dynamic volume subtypes, characterize Day 1 to Day 2 phenotype transitions, and evaluate both hemodynamic bolus responsiveness and dual-scale fluid treatment heterogeneity across critically ill adults.', bold_prefix='Background: ')
    add_body_p(doc, 'We analyzed 145,667 adult first intensive care unit (ICU) stays (length of stay >= 24 h, excluding end-stage renal disease) from MIMIC-IV v3.1 (derivation, N = 50,255) and eICU-CRD v2.0 (multicenter external validation across 206 US hospitals, N = 95,412). Using 10 harmonized volume/congestion indicators (CVP, NT-proBNP/BNP, mean arterial pressure [MAP], lactate, creatinine, BUN/creatinine ratio, hematocrit, albumin, urine output, and 24-h net fluid balance), we fitted an exact marginalized diagonal expectation-maximization Gaussian mixture model (EM-GMM) that evaluates marginal likelihoods over each patient\'s observed feature subset without imputation. Fixed MIMIC-IV parameters were projected zero-refit onto eICU-CRD and onto Day 2 (24-48 h) features in landmark-24 h cohorts (MIMIC-IV N = 29,956; eICU-CRD N = 53,874). We quantified incremental prognostic value (AUROC, Brier score, category-free net reclassification improvement [NRI]), pre-bolus-MAP-adjusted crystalloid bolus responsiveness (N = 11,570 clean boluses), and fluid treatment heterogeneity on both multiplicative odds ratio (OR) and marginal standardization absolute risk difference (ARD) scales.', bold_prefix='Methods: ')
    add_body_p(doc, 'A 4-subtype solution was optimal (BIC 959,881.1; highest 5x80% bootstrap adjusted Rand index 0.732; mean posterior probability 0.800): S0 Normovolemic/Compensated (31.0%), S1 High-Output/Decongesting (13.3%), S2 Vasodilated/Hemodiluted (33.2%), and S3 Congested-Cardiorenal/Hypoperfused (22.6%). Zero-refit projection onto eICU-CRD reproduced all four subtypes with centroid cosine similarities of 0.934-0.988 and mean posterior probability 0.798. S3 exhibited the highest radiographic pulmonary edema (41.2% vs 23.5% in S0), 7-day KDIGO acute kidney injury (59.1% vs 21.1%), and mortality (MIMIC-IV 28-day: 27.5% vs 7.4%, adjusted OR 2.24 [95% CI 2.05-2.44]; eICU-CRD hospital: 17.9% vs 4.2%, hospital-clustered OR 1.83 [1.63-2.04]), remaining unchanged (<1.6% shift) after adjusting for missingness count and CVP availability. Among Day-1 S3 patients, 38.0%-44.2% resolved by Day 2; Early-Resolved S3 returned to baseline risk in eICU-CRD (OR 1.04 [0.94-1.15], P = 0.42), whereas Persistent S3 carried markedly elevated mortality versus Early-Resolved S3 (MIMIC-IV OR 2.21 [1.97-2.49]; eICU-CRD OR 1.57 [1.43-1.73]; both P < 0.0001; Day-2 incremental NRI +0.32 and +0.24). After clean crystalloid boluses, pre-bolus-MAP-adjusted hemodynamic responsiveness (delta MAP >= 10%) was blunted in S2 (OR 0.63 [0.56-0.71]) and S3 (OR 0.72 [0.63-0.83]). While positive fluid balance (+1 L/day) increased mortality universally, achieving active decongestion (< -0.5 L/day) yielded similar multiplicative ORs across subtypes (S0 vs S3: 0.45 vs 0.46 in MIMIC-IV; 0.72 vs 0.71 in eICU-CRD) but a 2.1- to 2.2-fold larger absolute survival benefit in S3 (MIMIC-IV ARD -12.94% vs -6.28%, implied NNT 8 vs 16; eICU-CRD ARD -4.06% vs -1.84%). Unconditioned loop diuretic exposure (furosemide 24-48 h) was neutral in both cohorts.', bold_prefix='Results: ')
    add_body_p(doc, 'Missing-tolerant dynamic volume subtyping reliably identifies four reproducible phenotypes across heterogeneous ICUs without requiring invasive monitoring in every patient. Day-2 phenotype persistence—rather than Day-1 baseline state alone—governs mortality, and active decongestion confers more than twofold greater absolute survival benefit in the S3 Congested-Cardiorenal subtype. These findings provide a practical, EHR-native framework for predictive enrichment in future deresuscitation trials.', bold_prefix='Conclusions: ')

    # ---------------- BACKGROUND ----------------
    add_heading_cc(doc, 'Background', level=1)
    add_body_p(doc, 'Intravenous fluid therapy is among the most frequent interventions in intensive care medicine, yet its therapeutic window is narrow. Observational cohorts spanning two decades have consistently linked cumulative positive fluid balance to acute kidney injury (AKI), prolonged mechanical ventilation, and excess mortality [1-8]. Despite this robust epidemiological signal, landmark multicenter randomized controlled trials (RCTs) comparing uniform restrictive versus standard or liberal fluid strategies in septic shock—including CLASSIC and CLOVERS—demonstrated no overall mortality reduction [9, 10], while conservative fluid management in acute lung injury (FACTT) improved ventilator-free days without lowering 60-day mortality [2]. Similarly, systematic reviews and the RADAR-2 pilot trial confirmed that active deresuscitation lowers cumulative fluid balance but underscored the challenge of identifying which critically ill patients truly benefit from active fluid removal [11-16].')
    add_body_p(doc, 'A central explanation for neutral all-comer trials is profound physiological heterogeneity. Classic hemodynamic paradigms emphasized fluid responsiveness—whether stroke volume rises after preload expansion—demonstrating that static central venous pressure (CVP) poorly predicts responsiveness [17-20]. More recently, the conceptual shift toward "fluid tolerance" and venous congestion has highlighted that organ injury occurs when elevated venous filling pressures impede renal and splanchnic perfusion, even in patients who remain preload-responsive [21-29]. Point-of-care ultrasound frameworks such as the Venous Excess Ultrasound (VExUS) grading system quantify systemic venous congestion at the bedside [22-24], and prospective proof-of-concept studies demonstrate that fluid responsiveness and venous congestion frequently coexist [25]. However, structured Doppler ultrasound metrics are rarely recorded in routine electronic health records (EHRs), limiting their scalability for population-wide phenotyping and clinical trial enrichment.')
    add_body_p(doc, 'Unsupervised subphenotyping has successfully uncovered reproducible biological and clinical subphenotypes with heterogeneous treatment effects (HTE) in acute respiratory distress syndrome (ARDS) and sepsis [30-33], including differential mortality responses to randomized fluid strategy in FACTT [31]. Yet applying standard clustering algorithms (such as k-means or complete-case latent class analysis) to routine ICU volume data faces two critical barriers: (1) selective, non-random monitoring of key congestion markers (e.g., CVP is measured in only 17%-26% of ICU stays and natriuretic peptides in 5%-14%), whereby complete-case deletion discards >75% of critically ill patients and imputation distorts unobserved tails; and (2) static single-timepoint clustering ignores the dynamic evolution from resuscitation (Day 1) to stabilization and evacuation (Day 2) [14, 15, 33]. Furthermore, evaluating HTE solely on the multiplicative odds ratio (OR) scale can obscure clinically decisive differences in absolute risk reduction among high-risk congested patients, as emphasized by the Predictive Approaches to Treatment effect Heterogeneity (PATH) Statement [34].')
    add_body_p(doc, 'To overcome these barriers, we developed and externally validated a missing-tolerant dynamic volume subtyping framework using an exact marginalized expectation-maximization Gaussian mixture model (EM-GMM) across 145,667 critically ill adults in MIMIC-IV and the multicenter eICU Collaborative Research Database (eICU-CRD). We tested four prespecified hypotheses: (1) missing-tolerant subtyping identifies reproducible volume phenotypes across institutions without refitting and without bias from informative missingness; (2) Day 1 to Day 2 phenotype transitions provide substantial incremental prognostic value over baseline severity; (3) subtypes exhibit distinct hemodynamic responsiveness to clean crystalloid boluses; and (4) active decongestion confers a substantially greater absolute survival benefit in the congested-cardiorenal subtype.')

    # ---------------- METHODS ----------------
    add_heading_cc(doc, 'Methods', level=1)
    add_heading_cc(doc, 'Study Design, Data Sources, and Reporting Standards', level=2)
    add_body_p(doc, 'We conducted a retrospective dual-database cohort study reported in accordance with the TRIPOD+AI [38] and STROBE [39] statements (completed checklists provided separately). The derivation cohort was drawn from the Medical Information Mart for Intensive Care IV (MIMIC-IV v3.1, Beth Israel Deaconess Medical Center, Boston, MA) [35]. External validation was performed in the multicenter eICU Collaborative Research Database (eICU-CRD v2.0, 208 US hospitals) [36]. Both databases are fully deidentified and exempt from institutional review board informed consent requirements; data access followed PhysioNet credentialed use agreements.')
    add_body_p(doc, 'We included all adult patients (age >= 18 years) during their first ICU admission with an ICU length of stay (LOS) >= 24 h. Patients with documented end-stage renal disease (ESRD) or chronic maintenance dialysis prior to ICU admission were excluded, as were eICU-CRD stays with fewer than three observed Day-1 volume indicators (yielding N = 50,255 in MIMIC-IV and N = 95,412 across 206 hospitals in eICU-CRD; total N = 145,667). For dynamic Day 1 to Day 2 transition and fluid HTE analyses, we defined a landmark-24 h cohort restricted to patients alive in the ICU for >= 48 h with >= 2 observed Day-2 volume indicators (MIMIC-IV N = 29,956; eICU-CRD N = 53,874).')

    add_heading_cc(doc, 'Variable Harmonization and Preprocessing', level=2)
    add_body_p(doc, 'Ten routinely collected indicators spanning five pathophysiological domains of volume status and organ congestion were extracted separately for Day 1 (0-24 h) and Day 2 (24-48 h): (1) central venous filling pressure (median CVP, mmHg); (2) atrial stretch (NT-proBNP in MIMIC-IV; BNP in eICU-CRD, aligned via database-specific log1p standardization); (3) systemic perfusion pressure (combined invasive and noninvasive median MAP, mmHg); (4) tissue hypoperfusion (maximum lactate, mmol/L); (5) renal congestion and filtration (maximum serum creatinine, mg/dL, and BUN/creatinine ratio); (6) hemodilution and capillary leak (minimum hematocrit, %, and minimum serum albumin, g/dL); and (7) renal output and net volume load (24-h urine/total output, mL/kg/h, and 24-h net fluid balance, mL/kg). Right-skewed biomarkers (NT-proBNP/BNP, lactate, creatinine, BUN/Cr, urine output) were log1p-transformed, winsorized at the 0.5th and 99.5th percentiles, and z-standardized using MIMIC-IV Day-1 parameters. Critically, eICU-CRD and Day-2 features were transformed strictly using fixed derivation-set scaling parameters (with database-specific natriuretic peptide z-alignment) and projected zero-refit.')

    add_heading_cc(doc, 'Exact Marginalized Missing-Tolerant EM-GMM Clustering', level=2)
    add_body_p(doc, 'To cluster patients directly in the presence of heterogeneous clinical missingness without complete-case deletion or imputation artifacts, we implemented an exact marginalized diagonal EM-GMM [37] (mathematical equations detailed in Additional File 1: Supplementary Methods). In the E-step, for each patient i with observed indicator subset O_i, the component log-likelihood is evaluated strictly over j in O_i by integrating out unobserved dimensions analytically under the diagonal Gaussian covariance assumption. In the M-step, component means and variances for feature j are updated solely across patients with observed j, weighted by posterior responsibilities. Models for K = 2 to 6 were fit in MIMIC-IV with multiple random initializations. Optimal K was selected jointly by Bayesian Information Criterion (BIC) elbow, normalized classification entropy, mean maximum posterior assignment probability, minimum cluster size (>= 10%), and 5x80% subsample bootstrap stability measured by adjusted Rand index (ARI). Fixed MIMIC-IV parameters were projected zero-refit onto eICU-CRD; external structural agreement was evaluated via mean posterior probability and 10-dimensional centroid cosine similarity.')

    add_heading_cc(doc, 'External Validation Endpoints, Dynamic Trajectories, and Fluid HTE', level=2)
    add_body_p(doc, 'Primary clinical endpoints were 28-day mortality in MIMIC-IV and in-hospital mortality in eICU-CRD. Secondary and independent external validation endpoints included radiographic pulmonary edema extracted via structured radiology report parsing in MIMIC-IV (N = 36,133 with Day-1 chest radiographs), 7-day KDIGO AKI [40] and renal replacement therapy (RRT) in MIMIC-IV, pulmonary artery diastolic pressure (PADP), PaO2/FiO2 ratio, APACHE IV score, and ICU LOS >= 7 days in eICU-CRD.')
    add_body_p(doc, 'In the landmark-24 h cohorts, patients were categorized into four clinically actionable Day 1 -> Day 2 trajectory phenotypes: Persistently Non-Congested (non-S3 -> non-S3, reference), Early-Resolved S3 (S3 -> non-S3), New-Onset S3 (non-S3 -> S3), and Persistent S3 (S3 -> S3). Multivariable logistic regression models adjusted for age, sex, ICU type, sepsis, baseline severity/comorbidities (APACHE IV in eICU-CRD; CHF, CKD, vasopressor use, invasive mechanical ventilation [IMV] in MIMIC-IV), with hospital-clustered robust standard errors in eICU-CRD. Incremental prognostic utility of Day-1 and Day-2 subtypes over baseline clinical models was evaluated by AUROC, Brier score, and category-free NRI.')
    add_body_p(doc, 'To evaluate fluid treatment heterogeneity (HTE) following PATH guidelines [34], we modeled subtype-by-exposure interactions across three post-24 h exposures in the landmark-24 h cohorts: (1) continuous net fluid balance (+1 L/day over 24-72 h in MIMIC-IV; +1 L over 24-48 h in eICU-CRD); (2) active decongestion / negative fluid balance (< -0.5 L/day); and (3) loop diuretic exposure (intravenous or oral furosemide during 24-48 h, unconditioned on achieved balance). We reported both multiplicative-scale odds ratios (and ratios of odds ratios [ROR] vs S0) and additive-scale marginal standardization absolute risk differences (ARD, with 95% CIs via delta-method variance) and implied numbers needed to treat (NNT = 100 / |ARD|).')
    add_body_p(doc, 'For clean crystalloid bolus responsiveness in MIMIC-IV, we identified first isotonic crystalloid boluses (250-1000 mL) administered without concurrent vasopressor initiation or dose escalation within +/- 1 h (N = 11,570) and modeled hemodynamic response (delta MAP >= 10% within 1 h post-bolus) adjusting for pre-bolus MAP and baseline covariates. Missingness robustness was audited via (1) CVP-observed versus CVP-unobserved stratification, (2) 6-feature core clustering ARI versus full 10-feature clustering, and (3) sensitivity models adjusting directly for observed-feature count and CVP measurement indicator.')

    # ---------------- RESULTS ----------------
    add_heading_cc(doc, 'Results', level=1)
    add_heading_cc(doc, 'Cohort Characteristics, Feature Coverage, and Optimal 4-Subtype Model', level=2)
    add_body_p(doc, 'A total of 145,667 critically ill adults met inclusion criteria: 50,255 in MIMIC-IV (derivation) and 95,412 across 206 US hospitals in eICU-CRD (external validation). Feature coverage reflected real-world ICU monitoring heterogeneity: core vital and laboratory parameters exceeded 85%-99% coverage in both databases (MAP 99.5%/98.5%, creatinine 99.7%/97.5%, hematocrit 98.7%/97.5%, urine output 93.6%/85.8%, 24-h net balance 93.5%/84.7%), whereas specialized congestion markers were selectively obtained (CVP 25.6% in MIMIC-IV vs 16.9% in eICU-CRD; NT-proBNP/BNP 5.4% vs 14.2%; albumin 35.7% vs 68.4%; lactate 65.8% vs 38.5%).')
    add_body_p(doc, 'Across K = 2 to 6 candidate models in MIMIC-IV (Additional File 1: Table S1 and Figure S1), K = 4 achieved the optimal balance of parsimony, separation, and stability (BIC 959,881.1; normalized entropy 0.638; mean maximum posterior probability 0.800; minimum subtype prevalence 13.3%), with the highest 5x80% bootstrap stability (ARI = 0.732 vs 0.686 for K = 3 and 0.610 for K = 5).')

    add_heading_cc(doc, 'Physiological Signatures and Zero-Refit Multicenter External Validation', level=2)
    add_body_p(doc, 'The four subtypes displayed sharply distinct, clinically recognizable physiological profiles that replicated with remarkable fidelity when projected zero-refit onto eICU-CRD (mean posterior probability 0.798; 10-dimensional centroid cosine similarities 0.982 [S0], 0.988 [S1], 0.974 [S2], and 0.934 [S3]; Table 1 and Figure 1):')
    add_body_p(doc, 'Comprising 31.0% of MIMIC-IV (n = 15,573) and 33.7% of eICU-CRD (n = 32,181), characterized by preserved MAP (median 85-88 mmHg), normal renal function (creatinine 0.9 mg/dL), preserved hematocrit (38.9%-39.8%) and albumin (3.7-3.9 g/dL), neutral-to-negative fluid balance, and the lowest mortality (MIMIC-IV 28-day: 7.4%; eICU-CRD hospital: 4.2%).', bold_prefix='• S0 (Normovolemic / Compensated): ')
    add_body_p(doc, 'Comprising 13.3% (n = 6,678) and 10.6% (n = 10,141), distinguished by vigorous urine output (1.92 mL/kg/h in MIMIC-IV; 3.58 mL/kg/h total output in eICU-CRD), deeply negative 24-h fluid balance (-26.3 and -49.4 mL/kg), low CVP (8-9 mmHg), and low mortality (8.0% and 5.9%).', bold_prefix='• S1 (High-Output / Decongesting): ')
    add_body_p(doc, 'Comprising 33.2% (n = 16,666) and 32.6% (n = 31,124), marked by hypotension (MAP 72-73 mmHg), elevated vasopressor use (45.3% in MIMIC-IV), hemodilution/hypoalbuminemia (hematocrit 30.2%-31.2%, albumin 2.8-3.0 g/dL), relatively low lactate (1.4-1.5 mmol/L), and intermediate mortality (11.1% and 9.3%).', bold_prefix='• S2 (Vasodilated / Hemodiluted): ')
    add_body_p(doc, 'Comprising 22.6% (n = 11,338) and 23.0% (n = 21,966), defined by severe multisystem congestion and hypoperfusion: highest CVP (median 12.0 mmHg, IQR 9.0-16.0), highest natriuretic peptides (NT-proBNP 7,057 pg/mL; BNP 1,080 pg/mL), hyperlactatemia (2.5-2.7 mmol/L), acute renal dysfunction (creatinine 1.7-2.4 mg/dL), and marked positive 24-h fluid balance (+26.1 and +29.3 mL/kg). On independent external validators excluded from clustering, S3 had the highest radiographic pulmonary edema (41.2% vs 23.5% in S0), 7-day KDIGO AKI (59.1% vs 21.1%), RRT (8.5% vs 0.2%), lowest PaO2/FiO2 (150.0 vs 187.5 mmHg), highest APACHE IV (69 vs 43), and highest mortality (MIMIC-IV 28-day: 27.5%; eICU-CRD hospital: 17.9%; Table 1 and Figure 1C).', bold_prefix='• S3 (Congested-Cardiorenal / Hypoperfused): ')

    add_heading_cc(doc, 'Dynamic Day 1 to Day 2 Transitions and Incremental Prognostic Value', level=2)
    add_body_p(doc, 'In the landmark-24 h cohorts (MIMIC-IV N = 29,956; eICU-CRD N = 53,874), subtype membership was highly dynamic between Day 1 and Day 2 (Figure 2A-B; full 4x4 transition mortality heatmaps in Additional File 1: Figure S2). Among patients presenting in S3 on Day 1, 44.2% (3,577/8,090) in MIMIC-IV and 38.0% (5,495/14,453) in eICU-CRD resolved to a non-S3 subtype by Day 2, while 55.8% and 62.0% remained persistently congested.')
    add_body_p(doc, 'Dynamic trajectory strongly governed survival in both cohorts (Table 2 and Figure 2C-D). Relative to Persistently Non-Congested patients (MIMIC-IV 28-day mortality 10.7%; eICU-CRD hospital mortality 8.6%), Early-Resolved S3 had only minimally elevated risk in MIMIC-IV (18.8%; adjusted OR 1.19 [95% CI 1.07-1.32], P = 0.0015) and returned statistically to baseline risk in eICU-CRD (13.8%; hospital-clustered OR 1.04 [0.94-1.15], P = 0.42). Conversely, both New-Onset S3 (MIMIC-IV 25.8%, OR 2.55 [2.24-2.92]; eICU-CRD 17.4%, OR 1.65 [1.45-1.89]) and Persistent S3 (MIMIC-IV 34.5%, OR 2.63 [2.39-2.90]; eICU-CRD 21.6%, OR 1.64 [1.50-1.79]) carried markedly higher mortality (all P < 0.0001). In direct head-to-head comparison, Persistent S3 conferred 2.21-fold higher odds of 28-day death in MIMIC-IV (95% CI 1.97-2.49, P < 0.0001) and 1.57-fold higher odds of hospital death in eICU-CRD (1.43-1.73, P < 0.0001) versus Early-Resolved S3. Adding Day-1 and Day-2 subtypes progressively improved discrimination and reclassification over baseline clinical models (MIMIC-IV AUROC 0.7588 -> 0.7636 -> 0.7734, Brier 0.1189 -> 0.1159, Day-2 incremental NRI +0.317; eICU-CRD AUROC 0.7605 -> 0.7641 -> 0.7676, Day-2 incremental NRI +0.244; Table 2).')

    add_heading_cc(doc, 'Dual-Scale Fluid Treatment Heterogeneity (OR and Marginal ARD)', level=2)
    add_body_p(doc, 'Evaluating post-24 h fluid balance and diuretic exposure revealed a striking divergence between multiplicative and absolute risk scales (Table 2 and Figure 3). First, incremental positive fluid balance (+1 L/day) was universally associated with higher mortality across all four subtypes in MIMIC-IV (ARD +3.59% to +5.33%, all P < 0.0001) and in S0, S2, and S3 in eICU-CRD (ARD +0.35% to +0.36%, all P < 0.001). Second, achieving active decongestion (negative fluid balance < -0.5 L/day) exhibited nearly identical multiplicative ORs in S0 and S3 in both databases (MIMIC-IV: S0 OR 0.452 [0.388-0.527] vs S3 OR 0.461 [0.409-0.520], interaction ROR 1.020, P = 0.843; eICU-CRD: S0 OR 0.723 [0.617-0.848] vs S3 OR 0.714 [0.624-0.818], ROR 0.987, P = 0.907). However, on the clinically decisive absolute risk scale, active decongestion yielded a 2.06-fold larger mortality reduction in S3 than S0 in MIMIC-IV (ARD -12.94% [-14.84% to -11.04%], implied NNT 8 vs -6.28% [-7.45% to -5.11%], implied NNT 16) and a 2.21-fold larger reduction in eICU-CRD (ARD -4.06% [-5.68% to -2.44%] vs -1.84% [-2.79% to -0.89%]; Figure 3B). Third, loop diuretic exposure (furosemide 24-48 h) unconditioned on achieved negative balance showed neutral associations across subtypes in both databases (MIMIC-IV S3 OR 1.000 [0.875-1.143], ARD -0.01%; eICU-CRD S3 OR 0.932 [0.753-1.154], ARD -0.86%; Figure 3C).')

    add_heading_cc(doc, 'Clean Crystalloid Bolus Responsiveness, Subgroups, and Missingness Robustness', level=2)
    add_body_p(doc, 'Among 11,570 MIMIC-IV patients receiving clean isotonic crystalloid boluses without concurrent vasopressor escalation, unadjusted delta MAP >= 10% rates were slightly higher in S2 (38.0%) and S3 (36.7%) than S0 (32.6%) solely due to lower pre-bolus MAP (70-71 vs 81 mmHg). After adjusting for pre-bolus MAP and baseline severity, hemodynamic responsiveness was significantly blunted in both S2 Vasodilated (OR 0.630 [0.560-0.708], P < 0.0001) and S3 Congested-Cardiorenal (OR 0.723 [0.633-0.827], P < 0.0001) compared with S0 (Figure 4A).')
    add_body_p(doc, 'Sensitivity analyses confirmed that subtypes were not artifacts of selective monitoring. Stratifying by CVP observation status preserved a steep S3-versus-S0 mortality gradient in patients without CVP monitoring (MIMIC-IV: 27.5% vs 8.2% [3.35x]; eICU-CRD: 15.3% vs 3.9% [3.92x]; Figure 4B). Restricting clustering to the 6 universally available core features reproduced the 10-feature assignments with ARI = 0.667, and directly adjusting regression models for observed-feature count and CVP measurement altered the S3-versus-S0 mortality OR by <1.6% in MIMIC-IV (2.238 -> 2.274) and <0.8% in eICU-CRD (1.825 -> 1.839). Finally, S3 predicted significantly higher mortality across all 22 clinical subgroups in both databases (all P < 0.0001), including sepsis (MIMIC-IV OR 2.12; eICU-CRD OR 2.24), cardiac ICU (4.04; 2.19), vasopressor-treated shock (2.06; 1.60), and mechanically ventilated patients (1.69; 1.44; Figure 4C).')

    # ---------------- DISCUSSION ----------------
    add_heading_cc(doc, 'Discussion', level=1)
    add_body_p(doc, 'In this dual-database investigation of 145,667 critically ill adults across 207 ICUs, we demonstrate that an exact marginalized EM-GMM resolves four reproducible, missing-tolerant volume subtypes directly from routine EHR data without requiring invasive monitoring or complete-case deletion. Three findings carry immediate translational relevance for critical care practice and clinical trial design.')
    add_body_p(doc, 'First, our study bridges the gap between bedside ultrasound congestion frameworks (such as VExUS) [22-25] and scalable EHR phenotyping. While VExUS and pulmonary ultrasound offer direct anatomical visualization of venous congestion, they are rarely documented in structured EHR fields. By jointly modeling central filling pressures, natriuretic stretch, perfusion pressure, lactate, renal filtration, hemodilution, urine output, and net balance while analytically marginalizing unobserved variables [37], our framework identifies the high-risk S3 Congested-Cardiorenal subtype with >93% centroid cosine fidelity across 206 external hospitals—even among the >75% of patients lacking CVP catheters. Crucially, S3 showed strong external biological convergence with radiographic pulmonary edema (41.2%), 7-day KDIGO AKI (59.1%), elevated PADP, and impaired oxygenation, aligning directly with cardiorenal congestion physiology [26-29].')
    add_body_p(doc, 'Second, our landmark-24 h dynamic transition analysis demonstrates that Day-1 volume status is modifiable and that Day-2 reassessment is the decisive prognostic inflection point. Nearly 38%-44% of Day-1 S3 patients transitioned out of the congested phenotype by 48 h, and their adjusted mortality normalized completely in eICU-CRD (OR 1.04) and fell sharply in MIMIC-IV (OR 1.19), whereas persistent or new-onset S3 doubled mortality risk. This mirrors dynamic trajectory insights in sepsis subphenotyping [33] and provides quantitative justification for the four-phase ROSE (Resuscitation, Optimization, Stabilization, Evacuation) stewardship model [14, 15], pinpointing the 24-48 h window as the critical checkpoint to pivot from resuscitation to active de-escalation.')
    add_body_p(doc, 'Third, our dual-scale HTE analysis reconciles a longstanding paradox in fluid management trials [2, 9-12, 31, 34]. When evaluated on the multiplicative OR scale alone, active decongestion (< -0.5 L/day) appeared homogeneous across subtypes (ROR ~1.0). Yet because baseline mortality in S3 is 3- to 4-fold higher than in S0, an identical relative risk reduction translates into a 2.1- to 2.2-fold larger absolute survival benefit in S3 (ARD -12.94% vs -6.28% in MIMIC-IV; -4.06% vs -1.84% in eICU-CRD). Equally important, unconditioned loop diuretic administration (furosemide 24-48 h) was neutral in both cohorts—indicating that prescribing a diuretic without achieving physiological negative fluid balance does not improve outcomes, likely reflecting diuretic resistance and confounding by indication. Together with our finding of blunted crystalloid bolus responsiveness in S2 and S3, these data explain why untargeted fluid restriction trials [9, 10] dilute benefit across heterogeneous populations: S2 vasodilated patients fail to respond to boluses due to vasoplegia (requiring earlier vasopressors), whereas S3 congested patients sit on the flat portion of the Frank-Starling curve and stand to gain the largest absolute survival benefit from protocolized decongestion—potentially requiring stepped diuretic combinations or ultrafiltration when loop diuretic monotherapy fails [12, 26].')
    add_body_p(doc, 'Our study has limitations. First, as an observational study, associations between negative fluid balance and survival remain susceptible to residual confounding by indication and immortal time bias, although landmark-24 h conditioning, adjustment for baseline severity/organ support, and replication across 206 hospitals mitigate these risks. Second, MIMIC-IV and eICU-CRD differ in natriuretic peptide assays (NT-proBNP vs BNP), fluid charting granularity, and mortality ascertainment (28-day vs in-hospital), which explains differences in absolute risk magnitudes while strengthening confidence in directional and relative replication. Third, we lacked prospective bedside echocardiography or VExUS Doppler measurements to correlate S3 directly with hepatic/portal/renal venous pulsatility; prospective validation pairing EHR-derived S3 probability with bedside VExUS and lung ultrasound is an immediate next step.')

    # ---------------- CONCLUSIONS ----------------
    add_heading_cc(doc, 'Conclusions', level=1)
    add_body_p(doc, 'Across 145,667 critically ill adults in two independent US ICU databases, missing-tolerant exact marginalized EM-GMM identifies four reproducible dynamic volume subtypes without complete-case deletion or imputation bias. Day-2 phenotype persistence—rather than Day-1 congestion alone—determines mortality, crystalloid bolus responsiveness is blunted in vasodilated (S2) and congested-cardiorenal (S3) states, and achieving active decongestion (< -0.5 L/day) confers a more than twofold greater absolute survival benefit in S3. Dynamic volume subtyping offers an immediately deployable, EHR-native tool for individualized fluid stewardship and predictive enrichment in future deresuscitation trials.')

    # ---------------- ABBREVIATIONS & DECLARATIONS ----------------
    add_heading_cc(doc, 'List of Abbreviations', level=1)
    add_body_p(doc, 'AKI: Acute kidney injury; APACHE IV: Acute Physiology and Chronic Health Evaluation IV; ARD: Absolute risk difference; ARI: Adjusted Rand index; AUROC: Area under the receiver operating characteristic curve; BIC: Bayesian information criterion; BNP: B-type natriuretic peptide; BUN: Blood urea nitrogen; CHF: Congestive heart failure; CI: Confidence interval; CKD: Chronic kidney disease; CVP: Central venous pressure; CXR: Chest radiograph; EHR: Electronic health record; EM-GMM: Expectation-maximization Gaussian mixture model; ESRD: End-stage renal disease; HTE: Heterogeneity of treatment effect; ICU: Intensive care unit; IMV: Invasive mechanical ventilation; KDIGO: Kidney Disease: Improving Global Outcomes; LOS: Length of stay; MAP: Mean arterial pressure; MNAR: Missing not at random; NNT: Number needed to treat; NRI: Net reclassification improvement; NT-proBNP: N-terminal pro-B-type natriuretic peptide; OR: Odds ratio; PADP: Pulmonary artery diastolic pressure; ROR: Ratio of odds ratios; RRT: Renal replacement therapy; VExUS: Venous Excess Ultrasound.')

    add_heading_cc(doc, 'Declarations', level=1)
    add_body_p(doc, 'Both MIMIC-IV v3.1 and eICU-CRD v2.0 are publicly available, deidentified critical care databases hosted on PhysioNet. Institutional review board approval and individual patient informed consent were waived by the respective host institutions (Beth Israel Deaconess Medical Center / MIT and Philips eICU Research Institute). All analyses complied with PhysioNet credentialed data use agreements.', bold_prefix='Ethics approval and consent to participate: ')
    add_body_p(doc, 'Not applicable (deidentified retrospective database study).', bold_prefix='Consent for publication: ')
    add_body_p(doc, 'The MIMIC-IV v3.1 and eICU-CRD v2.0 datasets are available to credentialed researchers via PhysioNet. All reproducible analysis code, model parameters, and aggregate summary tables are publicly available in the companion open-source repository.', bold_prefix='Availability of data and materials: ')
    add_body_p(doc, 'The authors declare that they have no competing interests.', bold_prefix='Competing interests: ')
    add_body_p(doc, '[Funding sources to be completed by the authors].', bold_prefix='Funding: ')
    add_body_p(doc, '[Author contributions to be completed by the authors].', bold_prefix='Authors\' contributions: ')
    add_body_p(doc, 'We thank the Laboratory for Computational Physiology at MIT and the Philips eICU Research Institute for maintaining the MIMIC-IV and eICU-CRD databases.', bold_prefix='Acknowledgements: ')

    # ---------------- REFERENCES (40 Verified) ----------------
    doc.add_page_break()
    add_heading_cc(doc, 'References', level=1)
    for ref in REFERENCES_40:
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
    style_three_line_table(tbl1, t1_headers, t1_rows, font_size=8.2)
    add_body_p(doc, 'Values are medians (full IQRs provided in Additional File 1 and Excel workbook). *NP: NT-proBNP in MIMIC-IV; BNP in eICU-CRD. †External validators excluded from clustering: Day-1 chest radiograph pulmonary edema and 7-day KDIGO AKI in MIMIC-IV; APACHE IV and PaO2/FiO2 ratio in eICU-CRD. ‡28-day mortality in MIMIC-IV; hospital mortality in eICU-CRD.', space_after=8, italic=True)

    # ---------------- MAIN TABLE 2 (Dynamic Trajectories + Dual-Scale Fluid HTE) ----------------
    add_heading_cc(doc, 'Table 2. Dynamic Day 1 → Day 2 Trajectory Phenotypes, Incremental Prognostic Value, and Dual-Scale Fluid Treatment Heterogeneity in Landmark-24 h Cohorts', level=2)
    t2_headers = ['Analysis / Exposure Stratum', 'MIMIC-IV (N = 29,956)\nAdj. OR (95% CI)', 'MIMIC-IV\nRate / Marginal ARD', 'eICU-CRD (N = 53,874)\nAdj. OR (95% CI)', 'eICU-CRD\nRate / Marginal ARD']
    md = m['dynamic_trajectories']['mimic_death28d']
    ed = m['dynamic_trajectories']['eicu_hosp_death']
    mpvr = m['dynamic_trajectories']['mimic_pers_vs_res_death28d']
    epvr = m['dynamic_trajectories']['eicu_pers_vs_res_death']
    im = m['dynamic_trajectories']['incremental_mimic']
    ie = m['dynamic_trajectories']['incremental_eicu']
    hte = m['fluid_hte']

    def fmt_or(d):
        return f"{d['or']:.2f} ({d['ci_lo']:.2f}–{d['ci_hi']:.2f})"

    t2_rows = [
        ['Panel A: Day 1 → Day 2 Dynamic Trajectories', '', '', '', ''],
        ['Persistently Non-Congested (Ref)', '1.00 (Ref)', f"{md[0]['Rate_pct']:.2f}% (n={md[0]['N']:,})", '1.00 (Ref)', f"{ed[0]['Rate_pct']:.2f}% (n={ed[0]['N']:,})"],
        ['Early-Resolved S3 (S3 → non-S3)', f"{md[1]['Adj_OR']:.2f} ({md[1]['CI_lo']:.2f}–{md[1]['CI_hi']:.2f})", f"{md[1]['Rate_pct']:.2f}% (n={md[1]['N']:,})", f"{ed[1]['Adj_OR']:.2f} ({ed[1]['CI_lo']:.2f}–{ed[1]['CI_hi']:.2f})", f"{ed[1]['Rate_pct']:.2f}% (n={ed[1]['N']:,})"],
        ['New-Onset S3 (non-S3 → S3)', f"{md[2]['Adj_OR']:.2f} ({md[2]['CI_lo']:.2f}–{md[2]['CI_hi']:.2f})", f"{md[2]['Rate_pct']:.2f}% (n={md[2]['N']:,})", f"{ed[2]['Adj_OR']:.2f} ({ed[2]['CI_lo']:.2f}–{ed[2]['CI_hi']:.2f})", f"{ed[2]['Rate_pct']:.2f}% (n={ed[2]['N']:,})"],
        ['Persistent S3 (S3 → S3)', f"{md[3]['Adj_OR']:.2f} ({md[3]['CI_lo']:.2f}–{md[3]['CI_hi']:.2f})", f"{md[3]['Rate_pct']:.2f}% (n={md[3]['N']:,})", f"{ed[3]['Adj_OR']:.2f} ({ed[3]['CI_lo']:.2f}–{ed[3]['CI_hi']:.2f})", f"{ed[3]['Rate_pct']:.2f}% (n={ed[3]['N']:,})"],
        ['Head-to-Head: Persistent vs Early-Resolved S3', fmt_or(mpvr), 'P < 0.0001', fmt_or(epvr), 'P < 0.0001'],
        ['Incremental AUROC (Base → +D1 → +D1+D2)', f"{im['M1_Baseline_AUROC']:.4f}→{im['M2_PlusD1_AUROC']:.4f}→{im['M3_PlusD1D2_AUROC']:.4f}", f"D2 NRI +{im['M3_vs_M2_NRI']:.3f}", f"{ie['M1_Baseline_AUROC']:.4f}→{ie['M2_PlusD1_AUROC']:.4f}→{ie['M3_PlusD1D2_AUROC']:.4f}", f"D2 NRI +{ie['M3_vs_M2_NRI']:.3f}"],
        ['Panel B: Dual-Scale Fluid HTE (S0 vs S3)', '', '', '', ''],
        ['Positive Balance (+1 L/day): S0 vs S3', f"S0 {fmt_or(hte['mimic_cont_death28d']['or_s0'])}\nS3 {fmt_or(hte['mimic_cont_death28d']['or_s3'])}", f"S0 +{hte['mimic_cont_death28d']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 +{hte['mimic_cont_death28d']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%", f"S0 {fmt_or(hte['eicu_cont_hosp_death']['or_s0'])}\nS3 {fmt_or(hte['eicu_cont_hosp_death']['or_s3'])}", f"S0 +{hte['eicu_cont_hosp_death']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 +{hte['eicu_cont_hosp_death']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%"],
        ['Active Decongestion (< −0.5 L/day): S0 vs S3', f"S0 {fmt_or(hte['mimic_negbal_death28d']['or_s0'])}\nS3 {fmt_or(hte['mimic_negbal_death28d']['or_s3'])}", f"S0 {hte['mimic_negbal_death28d']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}% (NNT 16)\nS3 {hte['mimic_negbal_death28d']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}% (NNT 8)", f"S0 {fmt_or(hte['eicu_negbal_hosp_death']['or_s0'])}\nS3 {fmt_or(hte['eicu_negbal_hosp_death']['or_s3'])}", f"S0 {hte['eicu_negbal_hosp_death']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 {hte['eicu_negbal_hosp_death']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%"],
        ['Furosemide (24–48 h, unconditioned): S0 vs S3', f"S0 {fmt_or(hte['mimic_furo_death28d']['or_s0'])}\nS3 {fmt_or(hte['mimic_furo_death28d']['or_s3'])}", f"S0 +{hte['mimic_furo_death28d']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 {hte['mimic_furo_death28d']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%", f"S0 {fmt_or(hte['eicu_furo_hosp_death']['or_s0'])}\nS3 {fmt_or(hte['eicu_furo_hosp_death']['or_s3'])}", f"S0 +{hte['eicu_furo_hosp_death']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 {hte['eicu_furo_hosp_death']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%"],
    ]
    tbl2 = doc.add_table(rows=1, cols=len(t2_headers))
    style_three_line_table(tbl2, t2_headers, t2_rows, font_size=8.2)
    add_body_p(doc, 'All eICU-CRD models incorporate hospital-clustered robust standard errors across 206 US hospitals. Full 4-subtype HTE estimates (S0-S3) and 95% CIs are provided in Additional File 1: Table S4.', space_after=8, italic=True)

    # ---------------- MAIN FIGURES 1-4 (Embedded) ----------------
    fig_specs = [
        ('Fig1_Subtype_Profiles_and_Validation.png',
         'Figure 1. Harmonized Physiological Profiles, Six-Domain Bedside Signatures, and External Validation of the Four Dynamic Volume Subtypes.',
         'A Standardized centroids across 10 volume/congestion indicators in MIMIC-IV derivation (solid lines, N = 50,255) and eICU-CRD zero-refit external projection (dashed lines, N = 95,412 across 206 hospitals; cosine similarities 0.934-0.988). B Six-domain polar signature highlighting the distinct physiological footprint of S3 Congested-Cardiorenal (crimson) versus S1 High-Output/Decongesting (teal). C Mortality, 7-day KDIGO AKI, and independent radiographic pulmonary edema prevalence across S0-S3.'),
        ('Fig2_Dynamic_Sankey_and_Trajectories.png',
         'Figure 2. Dynamic Day 1 → Day 2 Subtype Transitions (Alluvial Diagrams) and Adjusted Mortality Associations in Landmark-24 h Cohorts.',
         'A, B Alluvial transition flows from Day 1 (0-24 h) to Day 2 (24-48 h) in MIMIC-IV (N = 29,956) and eICU-CRD (N = 53,874), illustrating that 38.0%-44.2% of Day-1 S3 patients resolve by Day 2. C, D Adjusted mortality odds ratios (95% CI) for the four trajectory phenotypes relative to Persistently Non-Congested patients, with head-to-head Persistent versus Early-Resolved S3 comparisons.'),
        ('Fig3_DualScale_Fluid_HTE_and_NNT.png',
         'Figure 3. Dual-Scale Fluid Treatment Heterogeneity: Universal Harm of Positive Balance, 2.1×–2.2× Larger Absolute Benefit of Active Decongestion in S3, and Neutrality of Unconditioned Loop Diuretics.',
         'A Marginal absolute risk difference (ARD, %) per +1 L/day positive fluid balance across S0-S3. B Marginal ARD (%) and implied NNT for achieving active decongestion (< -0.5 L/day), showing >2-fold larger absolute survival benefit in S3 in both databases. C Multiplicative-scale adjusted odds ratios comparing S0 and S3 across positive balance, active decongestion, and unconditioned furosemide exposure (24-48 h).'),
        ('Fig4_Bolus_Subgroups_and_Robustness.png',
         'Figure 4. Clean Crystalloid Bolus Hemodynamic Responsiveness, Missingness Robustness Audit, and Dual-Database Clinical Subgroup Consistency.',
         'A Pre-bolus-MAP-adjusted odds ratios for hemodynamic response (delta MAP >= 10%) after clean crystalloid boluses without concurrent vasopressor escalation in MIMIC-IV (N = 11,570). B Mortality gradient across S0-S3 stratified by CVP observation status in MIMIC-IV and eICU-CRD. C Consistency of S3 versus S0 adjusted mortality risk across 20 clinical strata in both databases (all P < 0.0001).'),
    ]
    for fname, ftitle, fcap in fig_specs:
        doc.add_page_break()
        add_heading_cc(doc, ftitle, level=2)
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(FIG_DIR / fname), width=Inches(6.6))
        add_body_p(doc, fcap, space_after=6, italic=True)

    out_docx = OUT_DIR / '01_Manuscript_Dynamic_Volume_Subtypes_CriticalCare.docx'
    doc.save(out_docx)
    print(f"Saved upgraded Critical Care manuscript (4 Figs + 2 Tables = 6 display items, 40 refs): {out_docx}")


def build_cover_letter():
    doc = Document()
    set_doc_defaults(doc)
    add_body_p(doc, 'December 15, 2026', space_after=10)
    add_body_p(doc, 'Professor Jean-Louis Vincent\nEditor-in-Chief\nCritical Care', space_after=10)
    add_body_p(doc, 'Dear Professor Vincent,', space_after=8)
    add_body_p(doc, 'We are pleased to submit our original Research Article entitled "Missing-Tolerant Dynamic Volume Subtyping, Day-2 Phenotype Transitions, and Dual-Scale Fluid Treatment Heterogeneity Across 145,667 Critically Ill Adults: A Dual-Database Derivation and Multicenter External Validation Study" for consideration for publication in Critical Care.')
    add_body_p(doc, 'Despite overwhelming observational evidence linking positive fluid balance and venous congestion to organ failure and death, recent landmark randomized trials of uniform restrictive versus liberal fluid strategies (CLASSIC, CLOVERS) have been neutral. A key barrier to precision fluid stewardship—and to scaling emerging "fluid tolerance" concepts beyond specialized ultrasound cohorts—is that routine ICU volume indicators exhibit severe, informative missingness (central venous pressure is measured in only 17%–26% of ICU stays and natriuretic peptides in 5%–14%), causing complete-case clustering to discard most critically ill patients and imputation to distort unobserved extremes.')
    add_body_p(doc, 'In this study of 145,667 critically ill adults across MIMIC-IV v3.1 (derivation, N = 50,255) and eICU-CRD v2.0 (multicenter external validation across 206 US hospitals, N = 95,412), we address these gaps with four novel contributions directly aligned with the readership of Critical Care:')
    add_body_p(doc, '1. Missing-Tolerant EHR-Native Subtyping: Using an exact marginalized expectation-maximization Gaussian mixture model (EM-GMM), we derive four reproducible volume subtypes without complete-case deletion or imputation. Zero-refit projection onto 206 external hospitals yields centroid cosine similarities of 0.934–0.988, with <1.6% OR shift after adjusting for missingness and CVP availability.', space_after=4)
    add_body_p(doc, '2. Day-2 Reassessment as the Decisive Prognostic Window: Nearly 38%–44% of Day-1 S3 Congested-Cardiorenal patients resolve by Day 2 and return near baseline risk (eICU OR 1.04, P = 0.42), whereas Persistent S3 carries 1.57- to 2.21-fold higher mortality (both P < 0.0001; Day-2 incremental NRI +0.24 to +0.32).', space_after=4)
    add_body_p(doc, '3. Dual-Scale Fluid Treatment Heterogeneity (PATH Framework): Achieving active decongestion (< −0.5 L/day) shows similar multiplicative ORs across subtypes but produces a 2.1- to 2.2-fold larger absolute survival benefit in S3 (MIMIC-IV ARD −12.94% [NNT 8] vs −6.28% [NNT 16]; eICU-CRD ARD −4.06% vs −1.84%), whereas unconditioned furosemide exposure is neutral—highlighting that achieved physiological negative balance, not diuretic prescription alone, drives survival.', space_after=4)
    add_body_p(doc, '4. Blunted Crystalloid Bolus Responsiveness: Across 11,570 clean boluses without vasopressor escalation, pre-bolus-MAP-adjusted hemodynamic responsiveness is significantly impaired in both S2 Vasodilated (OR 0.63) and S3 Congested-Cardiorenal (OR 0.72) phenotypes.', space_after=8)
    add_body_p(doc, 'This manuscript is original, has not been published previously, and is not under consideration elsewhere. The main text adheres strictly to Critical Care formatting (6 main display items: 2 Tables and 4 Multi-Panel Figures, 40 references, Graphical Abstract, Electronic Supplementary Material, and TRIPOD+AI/STROBE checklists). All reproducible analysis scripts will be made openly available upon publication.')
    add_body_p(doc, 'Thank you for considering our manuscript. We look forward to your editorial evaluation.')
    add_body_p(doc, 'Sincerely,\n\n[Corresponding Author Name, MD/PhD]\nOn behalf of all co-authors\n[Department of Critical Care Medicine]\n[Institution, City, Country]\n[Email Address]', space_after=4)
    out_cl = OUT_DIR / '02_Cover_Letter_CriticalCare.docx'
    doc.save(out_cl)
    print(f"Saved Cover Letter: {out_cl}")


def build_supplementary_material():
    doc = Document()
    set_doc_defaults(doc)
    add_heading_cc(doc, 'Additional File 1: Electronic Supplementary Material', level=1)
    add_body_p(doc, 'Missing-Tolerant Dynamic Volume Subtyping, Day-2 Phenotype Transitions, and Dual-Scale Fluid Treatment Heterogeneity Across 145,667 Critically Ill Adults', italic=True)

    add_heading_cc(doc, 'Supplementary Methods: Exact Marginalized Diagonal EM-GMM', level=2)
    add_body_p(doc, 'Let x_i in R^D denote the D = 10 standardized physiological indicators for patient i, with observed index set O_i subseteq {1, ..., D}. Under a K-component diagonal Gaussian mixture model with mixing weights pi_k, component means mu_{k,j}, and component variances sigma^2_{k,j} (floored at 0.05 for numerical stability), the exact marginal log-likelihood for patient i in component k integrates analytically over missing dimensions:')
    add_body_p(doc, 'log p(x_{i, O_i} | z_i = k) = -0.5 * sum_{j in O_i} [ log(2 * pi * sigma^2_{k,j}) + (x_{i,j} - mu_{k,j})^2 / sigma^2_{k,j} ].', italic=True)
    add_body_p(doc, 'In the E-step, posterior responsibilities gamma_{i,k} are computed via log-sum-exp normalization of log(pi_k) + log p(x_{i, O_i} | z_i = k). In the M-step, each feature-specific parameter (mu_{k,j}, sigma^2_{k,j}) is updated using only patients with j in O_i weighted by gamma_{i,k}. This formulation requires zero imputation, avoids complete-case deletion bias, and allows seamless zero-refit external projection onto eICU-CRD and Day-2 observations.')

    for fname, ftitle in [
        ('FigS1_Model_Selection_BIC_ARI.png', 'Figure S1. EM-GMM Model Selection (BIC) and 5×80% Subsample Bootstrap Stability (ARI) in MIMIC-IV (K = 2–6).'),
        ('FigS2_4x4_Transition_Mortality_Heatmaps.png', 'Figure S2. Full 4×4 Day 1 → Day 2 Subtype Transition Mortality Heatmaps in MIMIC-IV (N = 29,956) and eICU-CRD (N = 53,874).'),
    ]:
        add_heading_cc(doc, ftitle, level=2)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(FIG_DIR / fname), width=Inches(6.3))

    supp_csvs = [
        ('TableS1_model_selection.csv', 'Table S1. Exact Marginalized EM-GMM Model Selection Criteria and Bootstrap Stability (K = 2–6).'),
        ('TableS2_missingness_cvp_stratified.csv', 'Table S2. Missingness Sensitivity Audit: Mortality Gradient Across S0–S3 Stratified by CVP Observation Status.'),
        ('TableS4_incremental_discrimination.csv', 'Table S3. Incremental Discrimination (AUROC), Calibration (Brier Score), and Net Reclassification Improvement (NRI).'),
        ('Table4_fluid_HTE_dualDB.csv', 'Table S4. Complete Dual-Scale Fluid Treatment Heterogeneity (OR, ROR, and Marginal ARD) Across All Four Subtypes.'),
        ('TableS6_bolus_responsiveness.csv', 'Table S5. Clean Crystalloid Bolus Hemodynamic Responsiveness (MIMIC-IV, N = 11,570).'),
        ('TableS7_subgroups_dualDB.csv', 'Table S6. Complete Clinical Subgroup Consistency Across 22 Strata in MIMIC-IV and eICU-CRD.'),
    ]
    for csv_name, title in supp_csvs:
        doc.add_page_break()
        add_heading_cc(doc, title, level=2)
        df = pd.read_csv(TAB_DIR / csv_name).fillna('—')
        tbl = doc.add_table(rows=1, cols=len(df.columns))
        style_three_line_table(tbl, list(df.columns), df.values.tolist(), font_size=7.5)

    out_supp = OUT_DIR / '03_Additional_File_1_Supplementary_Material.docx'
    doc.save(out_supp)
    print(f"Saved Additional File 1 Supplementary Material: {out_supp}")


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
        ['TRIPOD+AI 9 / STROBE 12c', 'Missing Data', 'Detail exact marginalized EM-GMM handling of missingness and MNAR sensitivity audits', 'Methods: Exact Marginalized EM-GMM; Additional File 1: Table S2; Fig 4B'],
        ['TRIPOD+AI 10–12 / STROBE 12', 'Model Building & Validation', 'Detail K selection (BIC, entropy, 5×80% Bootstrap ARI), zero-refit projection, clustered SEs', 'Methods: Exact Marginalized EM-GMM; Results; Additional File 1: Fig S1'],
        ['TRIPOD+AI 13–15 / STROBE 12e', 'Performance & HTE Evaluation', 'Report AUROC, Brier score, category-free NRI, dual-scale OR + marginal ARD, 22 subgroups', 'Methods; Results; Table 2; Figures 2–4; Additional File 1: Tables S3–S6'],
        ['TRIPOD+AI 18–21 / STROBE 13–17', 'Results Reporting', 'Report participant flow, subtype characteristics, external validation agreement, unadjusted & adjusted estimates', 'Results (Sections 1–5); Tables 1–2; Figures 1–4'],
        ['TRIPOD+AI 22–24 / STROBE 18–21', 'Discussion & Limitations', 'Interpret clinical implications, residual confounding, assay/charting differences, future VExUS validation', 'Discussion (Paragraphs 1–5); Conclusions'],
        ['TRIPOD+AI 25–27 / STROBE 22', 'Open Science & Ethics', 'Ethics waiver, data availability (PhysioNet), open-source code repository, funding, COI', 'Declarations; Companion GitHub Repository'],
    ]
    tbl = doc.add_table(rows=1, cols=4)
    style_three_line_table(tbl, headers, rows, font_size=8.5)
    out_chk = OUT_DIR / '04_TRIPOD_AI_and_STROBE_Checklist.docx'
    doc.save(out_chk)
    print(f"Saved TRIPOD+AI & STROBE Checklist: {out_chk}")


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
        ('06_generate_cc_figures_and_ga.py', '04_generate_figures_and_ga.py'),
        ('07_build_full_cc_submission_package.py', '05_build_submission_package.py'),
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

    shutil.copy2(OUT_DIR / 'master_results.json', REPO_DIR / 'results' / 'master_results.json')
    for csv_f in TAB_DIR.glob('*.csv'):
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
- **Key Findings**:
  - Four reproducible subtypes (`S0`–`S3`; zero-refit eICU centroid cosine similarities `0.934–0.988`).
  - `Early-Resolved S3` normalizes risk by Day 2 (`eICU OR 1.04, P = 0.42`), whereas `Persistent S3` carries `1.57x–2.21x` higher mortality (`P < 0.0001`).
  - Active decongestion (`< -0.5 L/day`) yields a **2.1x–2.2x larger absolute survival benefit in S3** (`MIMIC ARD -12.94% [NNT 8]` vs `-6.28% [NNT 16]`; `eICU ARD -4.06%` vs `-1.84%`), while unconditioned furosemide exposure is neutral.

## Repository Structure
```text
github_repo_dynamic_volume_subtypes/
├── README.md
├── LICENSE
├── CITATION.cff
├── requirements.txt
├── .gitignore
├── src/
│   ├── 01_extract_mimic_full.py          # MIMIC-IV 3.1 cohort & 10-indicator extraction
│   ├── 02_extract_eicu_full.py           # eICU-CRD 2.0 cohort & 10-indicator extraction
│   ├── 03_run_full_dualdb_analysis.py    # Exact Marginalized EM-GMM, trajectories, HTE, bolus, MNAR
│   ├── 04_generate_figures_and_ga.py     # 300-dpi Times New Roman figures & Graphical Abstract
│   └── 05_build_submission_package.py    # Manuscript, Cover Letter, Supplements & Checklists
├── results/                              # Aggregate summary tables (NO patient-level data)
└── figures/                              # Publication-ready PNG figures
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
python3 src/04_generate_figures_and_ga.py
```

## Data Governance
No patient-level data are stored in this repository. Access to MIMIC-IV v3.1 and eICU-CRD v2.0 requires PhysioNet credentialing and completion of CITI training.
"""
    (REPO_DIR / 'README.md').write_text(readme, encoding='utf-8')
    (REPO_DIR / 'requirements.txt').write_text("numpy>=1.24\npandas>=2.0\nscipy>=1.10\nscikit-learn>=1.3\nstatsmodels>=0.14\nmatplotlib>=3.7\npillow>=10.0\nopenpyxl>=3.1\npython-docx>=1.1\n", encoding='utf-8')
    (REPO_DIR / '.gitignore').write_text("data/\nwork/\n*.pkl\n*.parquet\n*.csv.gz\n__pycache__/\n.DS_Store\n._*\n", encoding='utf-8')
    (REPO_DIR / 'LICENSE').write_text("MIT License\n\nCopyright (c) 2026 Authors\n\nPermission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the \"Software\"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED.\n", encoding='utf-8')
    (REPO_DIR / 'CITATION.cff').write_text("cff-version: 1.2.0\nmessage: \"If you use this software, please cite the accompanying manuscript.\"\ntitle: \"Missing-Tolerant Dynamic Volume Subtyping in Critical Illness\"\nversion: \"1.0.0\"\ndate-released: \"2026-12-15\"\nlicense: \"MIT\"\n", encoding='utf-8')
    print(f"Built clean GitHub repository at: {REPO_DIR}")


def main():
    m = json.loads((OUT_DIR / 'master_results.json').read_text())
    build_main_manuscript(m)
    build_cover_letter()
    build_supplementary_material()
    build_checklists()
    build_github_repo()


if __name__ == '__main__':
    main()
