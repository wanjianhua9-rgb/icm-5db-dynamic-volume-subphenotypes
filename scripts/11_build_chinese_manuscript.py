import json
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from _paths import FIGURE_DIR, MANUSCRIPT_DIR, RESULTS_DIR

OUT_DIR = RESULTS_DIR
FIG_DIR = FIGURE_DIR

NAVY = RGBColor(0x1B, 0x4F, 0x72)
DARK = RGBColor(0x22, 0x22, 0x22)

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


def set_doc_defaults(doc):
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


def style_three_line_table_zh(table, headers, rows, font_size=8.0):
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
        set_run_font_zh(r, size_pt=font_size, bold=True, color=NAVY)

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
                'S3' in s_val or s_val.startswith('持续') or s_val.startswith('部分') or
                s_val.startswith('头对头') or s_val.startswith('重叠加权')
            ))
            set_run_font_zh(r, size_pt=font_size, bold=is_b, color=DARK)


def build_chinese_manuscript(m, s):
    doc = Document()
    set_doc_defaults(doc)

    # ---------------- 标题页 ----------------
    p_cat = doc.add_paragraph()
    r_cat = p_cat.add_run('研究论著（RESEARCH ARTICLE）  |  Critical Care 中文译稿')
    set_run_font_zh(r_cat, size_pt=10, bold=True, color=NAVY)

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(8)
    rt = p_title.add_run('145,667 例危重症成人患者的缺失容忍动态容量亚型分型、第 2 天表型演变与双尺度液体治疗异质性：一项双数据库构建与多中心外部验证研究')
    set_run_font_zh(rt, size_pt=15.5, bold=True, color=NAVY)

    add_body_zh(doc, '危重症患者缺失容忍动态容量亚型研究', bold_prefix='简短标题：')
    add_body_zh(doc, '[作者列表待通讯作者补充]', bold_prefix='作者：')
    add_body_zh(doc, '[重症医学科 / 所属机构待补充]', bold_prefix='单位：')
    add_body_zh(doc, '[姓名、电子邮箱、ORCID 待补充]', bold_prefix='通讯作者：')
    add_body_zh(doc, '6 项正文展示项（2 张主表、4 幅多面板主图）；42 篇参考文献；图文摘要（Graphical Abstract）；电子补充材料（Additional File 1：补充方法、附图 S1–S4、附表 S1–S15）。', bold_prefix='展示项与补充材料：')
    add_body_zh(doc, '液体管理；静脉淤血；液体耐受；动态亚表型；高斯混合模型；治疗效应异质性；倾向评分重叠加权；去复苏；重症医学。', bold_prefix='关键词：')

    doc.add_page_break()

    # ---------------- 结构化摘要 ----------------
    add_heading_zh(doc, '摘要', level=1)
    add_body_zh(doc, '危重症领域统一采用限制性与开放性液体策略的大型随机对照试验均呈中性结果，其主要原因在于中心静脉压（CVP）与利钠肽等关键淤血指标在床旁呈选择性监测，严重阻碍了常规分型。本研究旨在构建并外部验证缺失容忍动态容量亚型，并系统评估其第 2 天表型演变、晶体推注（bolus）反应性及液体治疗异质性。', bold_prefix='背景：')
    add_body_zh(doc, '我们纳入了来自 MIMIC-IV v3.1（构建队列，N = 50,255）和 eICU-CRD v2.0（美国 206 家医院多中心外部验证，N = 95,412）共计 145,667 例首次入 ICU 成人患者（ICU 住院时间 ≥ 24 h，排除终末期肾病）。基于 10 项标准化容量与淤血指标，采用精确边缘化对角期望最大化高斯混合模型（EM-GMM）在无需数据填补的情况下完成聚类，并将固定参数零重拟合（zero-refit）外推至 eICU-CRD 以及 Landmark-24 h 队列（N = 29,956；N = 53,874）的第 2 天（24–48 h）特征。随后系统评估了增量预后价值（AUROC、NRI）、清洁晶体推注反应性（N = 11,570），以及在比值比（OR）、边缘标准化与倾向评分重叠加权（OW）绝对风险差（ARD）双尺度上的液体治疗异质性，并完成 10 大维度方法学与因果敏感性分析。', bold_prefix='方法：')
    add_body_zh(doc, '4 亚型方案表现最优（自助法 ARI 0.732；平均后验概率 0.800）：S0 正常容量/代偿型（31.0%）、S1 高排/去淤血型（13.3%）、S2 血管舒张/血液稀释型（33.2%）和 S3 淤血-心肾/低灌注型（22.6%），并在 eICU-CRD 零重拟合验证中高度复现（质心余弦相似度 0.934–0.988）。S3 具有最高的胸片肺水肿发生率（41.2%）、重度 AKI 风险（OR 5.79）、7 天 RRT 风险（OR 13.36）与死亡率（MIMIC-IV 28 天死亡：27.5% vs 7.4%，OR 2.24 [95% CI 2.05–2.44]，E-value 2.36；eICU-CRD 院内死亡：17.9% vs 4.2%，OR 1.83 [1.63–2.04]），且在 10/11 类 ICU 专科单元及 10 项逐一剔除特征消融（OR 1.96–2.43）中保持稳健。至第 2 天，38.0%–44.2% 的 S3 患者发生缓解；与早期缓解型 S3 相比，持续型 S3 死亡风险显著升高（MIMIC-IV OR 2.21；eICU-CRD OR 1.57；均 P < 0.0001；第 2 天增量 NRI +0.32/+0.24）。S2（OR 0.63）与 S3（OR 0.72）的清洁晶体推注血流动力学反应性显著钝化。实现主动去充血（< −0.5 L/day）在各亚型间呈现相近的 OR，但在 S3 中带来 2.1–2.4 倍更大的因果重叠加权绝对生存获益（协变量精确平衡 SMD = 0.000；MIMIC-IV OW ARD −13.22% [NNT 8] vs −5.53% [NNT 18]；eICU-CRD −3.83% vs −1.81%），而未以负平衡为条件的呋塞米暴露呈中性关联。', bold_prefix='结果：')
    add_body_zh(doc, '缺失容忍动态容量亚型分型无需普遍有创监测即可稳定识别四种可复现表型。第 2 天表型持续状态而非基线状态主导死亡风险，且主动去充血在 S3 亚型中带来超过两倍的因果绝对生存获益，为未来去复苏临床试验提供了可直接落地的电子病历（EHR）原生富集框架。', bold_prefix='结论：')

    # ---------------- 背景 ----------------
    add_heading_zh(doc, '背景', level=1)
    add_body_zh(doc, '静脉液体治疗是重症医学科最常见的干预措施之一，但其治疗窗极为狭窄。近二十年的观察性队列研究一致表明，累积正液体平衡与急性肾损伤（AKI）、机械通气时间延长及超额死亡密切相关[1-8]。然而，尽管流行病学信号十分稳健，比较感染性休克中统一限制性与标准/开放性液体策略的里程碑式多中心随机对照试验（RCT）——包括 CLASSIC 与 CLOVERS 试验——均未显示总体死亡率获益[9, 10]；急性肺损伤保守液体管理试验（FACTT）虽缩短了无呼吸机天数，但并未降低 60 天死亡率[2]。同样，系统评价与 RADAR-2 先导试验证实主动去复苏可有效降低累积液体平衡，却凸显了精准识别真正从主动脱水获益人群的临床难题[11-16]。')
    add_body_zh(doc, '“一刀切”试验呈现中性结果的核心原因在于危重症人群存在深刻的生理异质性。经典血流动力学范式强调“液体反应性”（即增加前负荷后每搏输出量是否上升），并证实静态中心静脉压（CVP）预测液体反应性的能力有限[17-20]。近年来，临床理念正逐步转向“液体耐受（fluid tolerance）”与静脉淤血——即使患者仍具有前负荷反应性，静脉充盈压升高依然会阻碍肾脏与内脏灌注并导致器官损伤[21-29]。床旁超声框架如静脉过负荷超声评分（VExUS）可在床旁定量评估全身静脉淤血[22-24]，前瞻性概念验证研究亦证实液体反应性与静脉淤血常同时并存[25]。然而，结构化多普勒超声指标在常规电子病历（EHR）中极少记录，限制了其在全人群表型分型与临床试验富集中的规模化应用。')
    add_body_zh(doc, '无监督亚表型分型已在急性呼吸窘迫综合征（ARDS）与脓毒症中成功发掘出具有显著治疗效应异质性（HTE）的可复现生物学及临床亚型[30-33]，包括 FACTT 试验中对随机液体策略的差异化死亡反应[31]。但将传统聚类算法（如 k-means 或完全病例潜类别分析）直接应用于常规 ICU 容量数据时面临两大根本障碍：（1）关键淤血标志物存在高度选择性、非随机缺失（例如 CVP 仅在 17%–26% 的 ICU 住院中测量，利钠肽仅在 5%–14% 中测量），导致完全病例剔除法丢失超过 75% 的重症患者，而数据填补会扭曲未观测极值分布；（2）静态单时间点聚类忽略了患者从复苏期（第 1 天）向稳定与去复苏期（第 2 天）的动态演进[14, 15, 33]。此外，正如《预测性治疗效应异质性方法声明》（PATH Statement）[34]所强调的，仅在乘性比值比（OR）尺度上评估 HTE 往往会掩盖高危淤血患者在绝对风险降低上的临床决定性差异。')
    add_body_zh(doc, '为克服上述障碍，我们基于 MIMIC-IV 与多中心 eICU 协作研究数据库（eICU-CRD）共计 145,667 例危重症成人患者，开发并外部验证了基于精确边缘化期望最大化高斯混合模型（EM-GMM）的缺失容忍动态容量亚型框架，并检验了四项预设假设：（1）缺失容忍分型可在不重拟合且不受信息性缺失偏倚影响的前提下跨机构复现容量表型；（2）第 1 天至第 2 天表型演变较基线病情严重度提供显著增量预后价值；（3）不同亚型对清洁晶体液推注表现出截然不同的血流动力学反应性；（4）主动去充血在淤血-心肾亚型中带来显著更大的因果绝对生存获益。')

    # ---------------- 方法 ----------------
    add_heading_zh(doc, '方法', level=1)
    add_heading_zh(doc, '研究设计、数据来源与报告规范', level=2)
    add_body_zh(doc, '本研究为回顾性双数据库队列研究，严格遵循 TRIPOD+AI[38]与 STROBE[39]报告规范（完整自查清单见独立附件）。构建队列源自美国麻省理工学院与贝斯以色列女执事医疗中心的 MIMIC-IV v3.1 数据库[35]；外部验证队列源自覆盖美国 208 家医院的多中心 eICU-CRD v2.0 数据库[36]。两个数据库均已完成彻底去标识化处理，豁免机构伦理审查及患者知情同意，数据使用遵循 PhysioNet 认证数据使用协议。')
    add_body_zh(doc, '纳入标准为所有首次入 ICU 的成人患者（年龄 ≥ 18 岁）且 ICU 住院时间 ≥ 24 h。排除入 ICU 前合并终末期肾病（ESRD）或长期维持性透析者，以及 eICU-CRD 中第 1 天观测容量指标少于 3 项的住院记录（最终纳入 MIMIC-IV N = 50,255；eICU-CRD 206 家医院 N = 95,412；总计 N = 145,667）。针对第 1 天至第 2 天动态演变及液体 HTE 分析，构建 Landmark-24 h 队列，限定为入 ICU 后存活且在院 ≥ 48 h 且具备 ≥ 2 项第 2 天容量指标者（MIMIC-IV N = 29,956；eICU-CRD N = 53,874）。')

    add_heading_zh(doc, '变量标准化与预处理', level=2)
    add_body_zh(doc, '分别提取第 1 天（0–24 h）与第 2 天（24–48 h）覆盖五大容量与器官淤血病理生理维度的 10 项常规临床指标：（1）中心静脉充盈压（中位 CVP，mmHg）；（2）心房牵张标志物（MIMIC-IV 为 NT-proBNP，eICU-CRD 为 BNP，经数据库特异性 log1p 标准化对齐）；（3）全身灌注压（有创与无创合并中位 MAP，mmHg）；（4）组织低灌注（最高乳酸，mmol/L）；（5）肾淤血与滤过功能（最高血肌酐，mg/dL，及 BUN/肌酐比值）；（6）血液稀释与毛细血管渗漏（最低血细胞比容，%，及最低血清白蛋白，g/dL）；（7）肾脏排泄与净容量负荷（24 h 尿量/总出量，mL/kg/h，及 24 h 净液体平衡，mL/kg）。右偏态指标（NT-proBNP/BNP、乳酸、肌酐、BUN/Cr、尿量）经 log1p 变换并在第 0.5 与 99.5 百分位缩尾处理，随后使用 MIMIC-IV 第 1 天参数进行 Z 标准化。关键在于，eICU-CRD 及第 2 天特征严格沿用固定构建集缩放参数（仅利钠肽按数据库 Z 对齐）进行零重拟合投影。')

    add_heading_zh(doc, '精确边缘化缺失容忍 EM-GMM 聚类', level=2)
    add_body_zh(doc, '为在不剔除缺失病例且不引入填补伪影的前提下直接对异质性缺失临床数据进行聚类，我们构建了精确边缘化对角 EM-GMM[37]（完整数学推导见电子补充材料 Additional File 1）。在 E 步中，针对具有观测特征子集 O_i 的患者 i，在对角高斯协方差假设下解析积分消去未观测维度，仅在 j ∈ O_i 上精确计算各组分对数边缘似然；在 M 步中，特征 j 的组分均值与方差仅基于观测到特征 j 的患者按后验归属概率加权更新。在 MIMIC-IV 中拟合 K = 2 至 6 的候选模型并进行多次随机初始化，综合贝叶斯信息准则（BIC）拐点、标准化分类熵、平均最大后验概率、最小亚型占比（≥ 10%）以及 5×80% 子抽样自助法调整兰德指数（ARI）确定最优 K。将固定 MIMIC-IV 模型参数零重拟合投影至 eICU-CRD，通过平均最大后验概率与 10 维质心余弦相似度评估外部结构一致性，并借助主成分分析（PCA）及 1.5-SD 置信椭圆可视化潜空间分离度。')

    add_heading_zh(doc, '外部验证结局、动态演变轨迹与液体治疗异质性', level=2)
    add_body_zh(doc, '主要临床结局为 MIMIC-IV 28 天全因死亡率与 eICU-CRD 院内死亡率。独立于聚类之外的次要与外部生物学验证指标包括：MIMIC-IV 经结构化放射报告解析提取的第 1 天胸片肺水肿（N = 36,133）、7 天 KDIGO AKI[40]（总体及 2–3 期重度 AKI）与 7 天肾脏替代治疗（RRT），以及 eICU-CRD 的肺动脉舒张压（PADP）、PaO2/FiO2 氧合指数、APACHE IV 评分和 ICU 住院 ≥ 7 天。')
    add_body_zh(doc, '在 Landmark-24 h 队列中，将患者划分为四种具有明确临床决策意义的 Day 1 → Day 2 轨迹表型：持续非淤血型（non-S3 → non-S3，参照组）、早期缓解型 S3（S3 → non-S3）、新发 S3 型（non-S3 → S3）及持续 S3 型（S3 → S3）。多因素 Logistic 回归校正年龄、性别、ICU 类型、脓毒症及基线严重度/合并症（eICU-CRD 校正 APACHE IV；MIMIC-IV 校正心衰、CKD、升压药及有创机械通气），eICU-CRD 采用医院聚类稳健标准误。通过 AUROC、Brier 评分与无分类净重分类改善指数（NRI）量化第 1 天及第 2 天亚型对基线模型的增量预后价值。')
    add_body_zh(doc, '依据 PATH 指南[34]，我们在 Landmark-24 h 队列中通过“亚型 × 暴露”交互项评估三种 24 h 后液体暴露的 HTE：（1）连续净液体平衡（MIMIC-IV 24–72 h 每增加 +1 L/day；eICU-CRD 24–48 h 每增加 +1 L，并拟合 −2.5 至 +4.0 L/day 非线性限制性立方样条剂量-反应曲线）；（2）主动去充血/负液体平衡（< −0.5 L/day）；（3）袢利尿剂暴露（24–48 h 静脉或口服呋塞米，不以达到负平衡为条件）。同时报告乘性尺度 OR（及相对 S0 的比值比之比 ROR）、加性尺度边缘标准化 ARD（delta 法 95% CI）与推算需治数（NNT = 100 / |ARD|），以及因果倾向评分重叠加权（OW）ARD[41]。针对 MIMIC-IV 清洁晶体推注反应性，筛选首次等渗晶体推注（250–1000 mL）且前后 ±1 h 内无升压药启动或加量的纯净事件（N = 11,570），校正推注前 MAP 及基线协变量后建模评估推注后 1 h 内 ΔMAP ≥ 10% 的反应概率。')

    add_heading_zh(doc, '10 大维度方法学与因果敏感性分析体系', level=2)
    add_body_zh(doc, '为全面压力测试内部效度、因果稳健性与跨专科可迁移性，我们预设并执行了 10 项系统敏感性分析（见电子补充材料附图 S3–S4 及附表 S8–S15）：（1）双库后验归属置信度递增分层（P_max ≥ 0.70、≥ 0.80、≥ 0.90）；（2）替代聚类算法与模型设定（中位数填补 k-means [K = 4]、高完整度 ≥ 8 指标子集、EM-GMM K = 3 与 K = 5）；（3）替代硬器官结局与人群排除（院内死亡、KDIGO 2–3 期重度 AKI、7 天 RRT、ICU 住院 ≥ 7 天、排除基线 CKD、排除心脏/CVICU）；（4）10 指标逐一剔除消融（LOFO），评估逐一剔除单项指标后的 ARI 与 S3 死亡 OR；（5）非线性液体平衡剂量-反应曲线及四个负平衡阈值（< 0.0、< −0.5、< −1.0、< −1.5 L/day）；（6）各亚型内针对主动去充血（< −0.5 L/day）实施倾向评分重叠加权（OW）[41]，以标准化均数差（SMD）验证协变量平衡；（7）Landmark-72 h 存活者限定（排除 72 h 内死亡者）以排除永生时间偏倚；（8）跨 11 类 ICU 专科单元外部可迁移性（MIMIC-IV 6 类，eICU-CRD 5 类）；（9）VanderWeele & Ding E-value[42]量化推翻主关联所需的最小未测量混杂强度；（10）三种清洁晶体推注反应性定义（ΔMAP ≥ 5 mmHg、≥ 10%、≥ 15%）。')

    # ---------------- 结果 ----------------
    add_heading_zh(doc, '结果', level=1)
    add_heading_zh(doc, '队列特征、指标覆盖率与最优 4 亚型模型', level=2)
    add_body_zh(doc, '共纳入 145,667 例危重症成人患者：MIMIC-IV 构建队列 50,255 例，eICU-CRD 多中心外部验证队列 95,412 例（覆盖美国 206 家医院）。特征覆盖率真实反映了临床监测异质性：核心生命体征与常规化验在双库覆盖率均达 85%–99%（MAP 99.5%/98.5%、肌酐 99.7%/97.5%、血细胞比容 98.7%/97.5%、尿量 93.6%/85.8%、24 h 净液体平衡 93.5%/84.7%），而专科淤血指标呈高度选择性监测（CVP 25.6% vs 16.9%；NT-proBNP/BNP 5.4% vs 14.2%；白蛋白 35.7% vs 68.4%；乳酸 65.8% vs 38.5%）。')
    add_body_zh(doc, '在 MIMIC-IV 中评估 K = 2 至 6 候选模型（附表 S1 与附图 S1），K = 4 在简约性、分离度与稳定性间达到最佳平衡（BIC 959,881.1；标准化熵 0.638；平均最大后验概率 0.800；最小亚型占比 13.3%），且 5×80% 自助法稳定性最高（ARI = 0.732，高于 K = 3 的 0.686 与 K = 5 的 0.610）。')

    add_heading_zh(doc, '生理学特征图谱与多中心零重拟合外部验证', level=2)
    add_body_zh(doc, '四种亚型在二维 PCA 潜空间中形成清晰分离的区域（PC1 解释方差 23.0%，PC2 17.1%；图 1A），且零重拟合外推至 eICU-CRD 后高度复现（平均最大后验概率 0.798；10 维质心余弦相似度分别为 S0 0.982、S1 0.988、S2 0.974、S3 0.934；表 1 与图 1B–D）：')
    add_body_zh(doc, '占 MIMIC-IV 的 31.0%（n = 15,573）与 eICU-CRD 的 33.7%（n = 32,181），表现为血压维持良好（中位 MAP 85–88 mmHg）、肾功能正常（肌酐 0.9 mg/dL）、血细胞比容（38.9%–39.8%）与白蛋白（3.7–3.9 g/dL）保留、液体呈中性至轻度负平衡，死亡率最低（MIMIC-IV 28 天 7.4%；eICU-CRD 院内 4.2%）。', bold_prefix='• S0（正常容量/代偿型）：')
    add_body_zh(doc, '占 13.3%（n = 6,678）与 10.6%（n = 10,141），突出表现为旺盛利尿/高排（MIMIC-IV 尿量 1.92 mL/kg/h；eICU-CRD 总出量 3.58 mL/kg/h）、显著 24 h 负液体平衡（−26.3 与 −49.4 mL/kg）、低 CVP（8–9 mmHg）及低死亡率（8.0% 与 5.9%）。', bold_prefix='• S1（高排/去淤血型）：')
    add_body_zh(doc, '占 33.2%（n = 16,666）与 32.6%（n = 31,124），以低血压（MAP 72–73 mmHg）、高升压药需求（MIMIC-IV 45.3%）、血液稀释与低白蛋白血症（血细胞比容 30.2%–31.2%，白蛋白 2.8–3.0 g/dL）为特征，乳酸相对偏低（1.4–1.5 mmol/L），死亡率居中（11.1% 与 9.3%）。', bold_prefix='• S2（血管舒张/血液稀释型）：')
    add_body_zh(doc, '占 22.6%（n = 11,338）与 23.0%（n = 21,966），表现为严重多系统淤血与低灌注：最高 CVP（中位 12.0 mmHg，IQR 9.0–16.0）、最高利钠肽（NT-proBNP 7,057 pg/mL；BNP 1,080 pg/mL）、高乳酸血症（2.5–2.7 mmol/L）、急性肾功能障碍（肌酐 1.7–2.4 mg/dL）及显著 24 h 正液体平衡（+26.1 与 +29.3 mL/kg）。在未参与聚类的独立外部验证指标上，S3 具有最高的胸片肺水肿发生率（41.2% vs S0 23.5%）、7 天 KDIGO AKI（59.1% vs 21.1%；重度 2–3 期 AKI 调整 OR 5.79 [5.15–6.52]）、7 天 RRT（8.5% vs 0.2%；OR 13.36 [9.31–19.18]）、最低 PaO2/FiO2（150.0 vs 187.5 mmHg）、最高 APACHE IV（69 vs 43）以及最高死亡率（MIMIC-IV 28 天 27.5%，调整 OR 2.24 [2.05–2.44]；eICU-CRD 院内 17.9%，医院聚类调整 OR 1.83 [1.63–2.04]；表 1 与图 1D）。', bold_prefix='• S3（淤血-心肾/低灌注型）：')

    add_heading_zh(doc, '第 1 天至第 2 天动态演变与增量预后价值', level=2)
    add_body_zh(doc, '在 Landmark-24 h 队列（MIMIC-IV N = 29,956；eICU-CRD N = 53,874）中，亚型归属在第 1 天至第 2 天呈现高度动态变化（图 2A–B；完整 4×4 转移死亡热图见附图 S2）。在第 1 天归属 S3 的患者中，MIMIC-IV 有 44.2%（3,577/8,090）、eICU-CRD 有 38.0%（5,495/14,453）在第 2 天缓解至非 S3 亚型，而 55.8% 与 62.0% 仍呈持续淤血。')
    add_body_zh(doc, '动态演变轨迹在双库中均强烈主导生存结局（表 2 与图 2C–D）。以持续非淤血型为参照（MIMIC-IV 28 天死亡率 10.7%；eICU-CRD 院内死亡率 8.6%），早期缓解型 S3 在 MIMIC-IV 中仅呈轻度风险升高（18.8%，调整 OR 1.19 [95% CI 1.07–1.32]，P = 0.0015），而在 eICU-CRD 中统计学上完全回归基线风险（13.8%，医院聚类 OR 1.04 [0.94–1.15]，P = 0.42）。相反，新发 S3 型（MIMIC-IV 25.8%，OR 2.55 [2.24–2.92]；eICU-CRD 17.4%，OR 1.65 [1.45–1.89]）与持续 S3 型（MIMIC-IV 34.5%，OR 2.63 [2.39–2.90]；eICU-CRD 21.6%，OR 1.64 [1.50–1.79]）死亡风险显著升高（均 P < 0.0001）。在直接头对头比较中，持续 S3 相对早期缓解型 S3 死亡比值比升高 2.21 倍（MIMIC-IV 95% CI 1.97–2.49，E-value 2.34）与 1.57 倍（eICU-CRD 1.43–1.73，E-value 1.82；均 P < 0.0001）。在基线临床模型中依次加入第 1 天与第 2 天亚型后，区分度与重分类能力逐步提升（MIMIC-IV AUROC 0.7588 → 0.7636 → 0.7734，Brier 0.1189 → 0.1159，第 2 天增量 NRI +0.317；eICU-CRD AUROC 0.7605 → 0.7641 → 0.7676，第 2 天增量 NRI +0.244；表 2 与图 2D）。')

    add_heading_zh(doc, '双尺度液体治疗异质性、非线性剂量-反应与因果重叠加权验证', level=2)
    add_body_zh(doc, '连续液体平衡在双库所有亚型中均呈现陡峭且单调递增的调整后死亡风险曲线（图 3A–B）。MIMIC-IV 中 S3 调整后 28 天死亡率由 −2.5 L/day 时的 16.68% 升至 0.0 L/day 时的 25.85% 及 +4.0 L/day 时的 43.06%（S0 对应 4.84% → 10.28% → 34.28%）；eICU-CRD 中 S3 院内死亡率由 0.0 L/day 时的 18.57% 降至 −2.5 L/day 时的 13.76%。每增加 +1 L/day 正液体平衡在各亚型中均普遍增加死亡风险（表 2）。')
    add_body_zh(doc, '评估主动去充血（< −0.5 L/day）揭示了乘性与加性尺度间的关键分离（表 2 与图 3C–D）。在乘性尺度上，S0 与 S3 的 OR 几乎完全一致（MIMIC-IV：0.452 vs 0.461，ROR 1.020，P = 0.843；eICU-CRD：0.723 vs 0.714，ROR 0.987，P = 0.907）；但在边缘标准化绝对风险尺度上，主动去充血在 S3 中带来的绝对死亡降幅是 S0 的 2.06–2.21 倍（MIMIC-IV ARD −12.94% [NNT 8] vs −6.28% [NNT 16]；eICU-CRD ARD −4.06% vs −1.84%）。倾向评分重叠加权在 MIMIC-IV 10 项与 eICU-CRD 7 项协变量上均实现了精确平衡（加权后所有 SMD = 0.000；附图 S3B–C 与附表 S12），进一步证实 MIMIC-IV S3 的因果绝对生存获益达 S0 的 2.39 倍（OW ARD −13.22% [−15.24% 至 −11.20%]，OW OR 0.488 [0.434–0.548]，NNT 8 vs S0 −5.53% [−6.76% 至 −4.30%]，NNT 18；E-value 2.31），eICU-CRD S3 达 S0 的 2.12 倍（OW ARD −3.83% [−6.06% 至 −1.60%]，NNT 26 vs S0 −1.81% [−3.09% 至 −0.54%]，NNT 55；E-value 1.65；图 3C）。S3 的超额绝对获益在四个负平衡阈值（< 0.0 至 < −1.5 L/day；图 3D 与附表 S11）以及排除永生时间偏倚的 Landmark-72 h 存活者分析（MIMIC-IV S3 ARD −11.04% vs S0 −5.21%；eICU-CRD S3 −3.82% vs S0 −2.12%）中均保持稳健。相反，未以负平衡为条件的袢利尿剂暴露（24–48 h 呋塞米）在双库均呈中性（MIMIC-IV S3 OR 1.000 [0.875–1.143]；eICU-CRD S3 OR 0.932 [0.753–1.154]）。')

    add_heading_zh(doc, '清洁晶体推注反应性、亚组一致性与 10 大敏感性审计', level=2)
    add_body_zh(doc, '在 11,570 例无同期升压药加量的 MIMIC-IV 清洁等渗晶体推注事件中，校正推注前 MAP 及基线协变量后，S2 血管舒张型与 S3 淤血-心肾型在全部三种反应性定义下均表现出一致的血流动力学反应钝化（图 4A 与附表 S15）：主要定义 ΔMAP ≥ 10%（S2 OR 0.630 [0.560–0.708]；S3 OR 0.723 [0.633–0.827]）、ΔMAP ≥ 5 mmHg（S2 OR 0.648；S3 OR 0.745）及 ΔMAP ≥ 15%（S2 OR 0.569；S3 OR 0.689；均 P < 0.0001）。')
    add_body_zh(doc, '全部 10 项方法学、缺失性与可迁移性敏感性分析均高度支持主结论（图 4B–D、附图 S3–S4 与附表 S8–S14）：（1）按 CVP 观测状态分层后，无 CVP 监测患者仍保留陡峭的 S3 相对 S0 死亡梯度（MIMIC-IV 27.5% vs 8.2%；eICU-CRD 15.3% vs 3.9%；附图 S3A），且直接校正观测指标数与 CVP 可及性后 S3 OR 偏移 < 1.6%（MIMIC-IV 2.238 → 2.274；eICU-CRD 1.825 → 1.839）；（2）在 10 指标 LOFO 消融中，剔除 CVP（ARI 0.673，OR 2.275）或 NT-proBNP（ARI 0.656，OR 2.274）几乎不改变 S3 风险，全部 10 次单特征剔除中 S3 OR 始终紧缩在 1.964–2.430（图 4B）；（3）随最大后验概率阈值提高，MIMIC-IV S3 风险单调增强（全队列 2.238 → P_max ≥ 0.70 [70.3%] 2.460 → ≥ 0.80 [57.1%] 2.481 → ≥ 0.90 [40.3%] 2.664；eICU-CRD 1.825 → 1.916；附表 S8）；（4）替代算法与人群排除——包括中位数填补 k-means（OR 2.293）、高完整度 ≥ 8 指标（OR 3.337）、EM-GMM K = 3（2.259）与 K = 5（2.571）、院内死亡（2.111）、Landmark-72 h 存活者（1.677）、排除基线 CKD（2.429）及排除心脏/CVICU（1.978）——均一致证实 S3 超额死亡风险（图 4C 与附表 S9）；（5）跨 ICU 单元可迁移性显示，11 类 ICU 专科单元中有 10 类显著复现 S3 死亡风险升高（MIMIC-IV OR 1.49 [SICU] 至 6.22 [CVICU]；eICU-CRD OR 1.81 [MICU] 至 2.38 [SICU]；神经 ICU 1.15 [0.90–1.46]；附图 S4 与附表 S13）；（6）双库全部 20 个临床亚组中 S3 均显著预测更高死亡率（均 P < 0.0001；图 4D）。核心关联的 VanderWeele & Ding E-value 介于 1.65–2.36（CI 下限 1.45–2.22；附表 S14）。')

    # ---------------- 讨论 ----------------
    add_heading_zh(doc, '讨论', level=1)
    add_body_zh(doc, '在这项覆盖 207 家 ICU 共计 145,667 例危重症成人患者的双数据库研究中，我们证实精确边缘化 EM-GMM 可直接利用常规 EHR 数据识别四种可复现、缺失容忍的动态容量亚型，既无需普遍有创监测，也不受完全病例剔除或填补偏倚干扰。本研究的三项核心发现对重症临床实践与未来临床试验设计具有直接转化价值。')
    add_body_zh(doc, '第一，本研究架起了床旁超声淤血框架（如 VExUS）[22-25]与规模化 EHR 表型分型之间的桥梁。尽管 VExUS 与肺超声可直观显示静脉淤血解剖征象，但在常规结构化 EHR 中极少记录。通过联合建模中心充盈压、利钠肽牵张、灌注压、乳酸、肾脏滤过、血液稀释、尿量与净液体平衡并对缺失变量进行解析边缘化[37]，本模型在 206 家外部医院以 > 93% 的质心余弦相似度精准复现高危 S3 淤血-心肾亚型——即便在超过 75% 未留置中心静脉导管的患者中亦然。更重要的是，S3 与胸片肺水肿（41.2%）、重度 KDIGO 2–3 期 AKI（OR 5.79）、7 天 RRT（OR 13.36）、PADP 升高及氧合恶化高度契合，直接印证了心肾淤血的病理生理机制[26-29]，且在 LOFO 消融中对剔除任何单一指标均保持稳健。')
    add_body_zh(doc, '第二，Landmark-24 h 动态轨迹分析表明，第 1 天容量状态具有高度可塑性，而第 2 天（24–48 h）再评估是决定预后的关键拐点。近 38%–44% 的第 1 天 S3 患者在 48 h 内脱离淤血表型，其校正死亡风险在 eICU-CRD 中完全回归基线（OR 1.04）、在 MIMIC-IV 中显著下降（OR 1.19），而持续或新发 S3 使死亡风险翻倍。这一发现与脓毒症动态轨迹表型研究[33]高度呼应，为四阶段 ROSE（复苏、优化、稳定、清除）液体管理理念[14, 15]提供了大样本定量依据，明确将 24–48 h 定位为由液体复苏转向主动降阶梯治疗的决策窗口。')
    add_body_zh(doc, '第三，双尺度与倾向评分重叠加权 HTE 分析破解了长期困扰液体管理试验的悖论[2, 9-12, 31, 34, 41]。仅从乘性 OR 尺度观察，主动去充血（< −0.5 L/day）在各亚型间看似同质（ROR ≈ 1.0）；然而由于 S3 的基线死亡率是 S0 的 3–4 倍，在精确协变量平衡（SMD = 0.000）下，相同的相对风险降幅在 S3 中转化为 2.1–2.4 倍更大的因果绝对生存获益（MIMIC-IV OW ARD −13.22% [NNT 8] vs −5.53% [NNT 18]；eICU-CRD OW ARD −3.83% vs −1.81%），且经 Landmark-72 h 永生时间检验与四阈值分析均稳健不变。同样重要的是，未以负平衡为条件的呋塞米暴露在双库均呈中性，提示单纯处方利尿剂而未实现生理性负液体平衡并不能改善预后，可能反映了利尿剂抵抗与指征混杂。结合 S2 与 S3 在三种定义下均呈现晶体推注反应钝化的发现，本研究清晰解释了为何非靶向限制液体试验[9, 10]会在异质性人群中稀释获益：S2 血管舒张型因血管麻痹对补液无反应（应更早启用血管活性药），而 S3 淤血型处于 Frank-Starling 曲线平台期，是规范化去充血方案（必要时联合序贯利尿或超滤[12, 26]）绝对获益最大的靶向富集人群。')
    add_body_zh(doc, '本研究存在若干局限性。首先，作为观察性研究，负液体平衡与生存率之间的关联仍可能受未测量混杂因素影响；但精确倾向评分重叠加权（SMD = 0.000）、Landmark-72 h 存活者限定、1.65–2.36 的 E-value[42]以及 206 家外部医院的一致复现显著增强了因果推断的可信度。其次，MIMIC-IV 与 eICU-CRD 在利钠肽检测类型（NT-proBNP vs BNP）、液体记录精细度及死亡终点定义（28 天 vs 院内）上存在差异，这解释了绝对风险幅度的不同，但进一步强化了方向与相对效应的跨中心稳健性。第三，受限于数据库特征，本研究缺乏前瞻性床旁超声心动图或 VExUS 多普勒血流指标以直接关联肝/门/肾静脉搏动性；将 EHR 原生 S3 概率与床旁 VExUS 及肺超声联合进行前瞻性验证是下一步关键方向。')

    # ---------------- 结论 ----------------
    add_heading_zh(doc, '结论', level=1)
    add_body_zh(doc, '在覆盖两个独立美国重症数据库共计 145,667 例危重症成人患者中，缺失容忍精确边缘化 EM-GMM 在无需完全病例剔除或填补偏倚的前提下，稳定识别出四种可复现动态容量亚型。第 2 天表型持续状态而非单纯第 1 天淤血主导死亡结局，血管舒张型（S2）与淤血-心肾型（S3）均表现为晶体推注反应钝化，而实现主动去充血（< −0.5 L/day）在 S3 亚型中带来超过两倍的因果绝对生存获益。动态容量亚型分型为个体化液体管理与未来去复苏随机对照试验的预测性富集提供了可立即部署的 EHR 原生工具。')

    # ---------------- 缩略语与声明 ----------------
    add_heading_zh(doc, '缩略语表', level=1)
    add_body_zh(doc, 'AKI：急性肾损伤；APACHE IV：急性生理与慢性健康评分 IV；ARD：绝对风险差；ARI：调整兰德指数；AUROC：受试者工作特征曲线下面积；BIC：贝叶斯信息准则；BNP：B 型利钠肽；BUN：血尿素氮；CHF：充血性心力衰竭；CI：置信区间；CKD：慢性肾脏病；CVP：中心静脉压；CXR：胸部 X 线片；EHR：电子健康记录；EM-GMM：期望最大化高斯混合模型；ESRD：终末期肾病；HTE：治疗效应异质性；ICU：重症监护病房；IMV：有创机械通气；KDIGO：改善全球肾脏病预后组织；LOFO：逐一剔除特征消融；LOS：住院时间；MAP：平均动脉压；MNAR：非随机缺失；NNT：需治数；NRI：净重分类改善指数；NT-proBNP：N 末端 B 型利钠肽原；OR：比值比；OW：倾向评分重叠加权；PADP：肺动脉舒张压；PCA：主成分分析；ROR：比值比之比；RRT：肾脏替代治疗；SMD：标准化均数差；VExUS：静脉过负荷超声评分。')

    add_heading_zh(doc, '伦理与利益声明', level=1)
    add_body_zh(doc, 'MIMIC-IV v3.1 与 eICU-CRD v2.0 均为托管于 PhysioNet 的公开去标识化重症数据库，相关宿主机构（贝斯以色列女执事医疗中心/麻省理工学院及飞利浦 eICU 研究所）已豁免伦理审批及个人知情同意。全部研究严格遵循 PhysioNet 认证数据使用协议。', bold_prefix='伦理审批与知情同意：')
    add_body_zh(doc, '不适用（去标识化回顾性数据库研究）。', bold_prefix='发表同意：')
    add_body_zh(doc, 'MIMIC-IV v3.1 与 eICU-CRD v2.0 原始数据可通过 PhysioNet 经认证申请获取；本研究全部可复现分析代码、模型参数与汇总统计表已整理至配套开源代码仓库。', bold_prefix='数据与材料可用性：')
    add_body_zh(doc, '所有作者声明无任何利益冲突。', bold_prefix='利益冲突：')
    add_body_zh(doc, '[基金资助信息待作者补充]。', bold_prefix='基金资助：')
    add_body_zh(doc, '[作者具体贡献待作者补充]。', bold_prefix='作者贡献：')
    add_body_zh(doc, '感谢麻省理工学院计算生理学实验室与飞利浦 eICU 研究所对 MIMIC-IV 及 eICU-CRD 数据库的持续维护与开放共享。', bold_prefix='致谢：')

    # ---------------- 参考文献（保留 42 篇标准英文温哥华格式） ----------------
    doc.add_page_break()
    add_heading_zh(doc, '参考文献（42 篇）', level=1)
    for ref in REFERENCES_42:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2.5)
        p.paragraph_format.left_indent = Inches(0.28)
        p.paragraph_format.first_line_indent = Inches(-0.28)
        r = p.add_run(ref)
        set_run_font_zh(r, size_pt=9.0, color=DARK)

    # ---------------- 表 1 ----------------
    doc.add_page_break()
    add_heading_zh(doc, '表 1. MIMIC-IV 构建队列（N = 50,255）与 eICU-CRD 零重拟合外部验证队列（N = 95,412）四大容量亚型基线生理特征、外部验证指标与临床结局', level=2)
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
    style_three_line_table_zh(tbl1, t1_headers, t1_rows, font_size=7.8)
    add_body_zh(doc, '表中数值为中位数（完整四分位距见电子补充材料与 Excel 汇总表）。*利钠肽：MIMIC-IV 为 NT-proBNP，eICU-CRD 为 BNP。†未参与聚类的独立外部验证指标：MIMIC-IV 为第 1 天胸片肺水肿与 7 天 KDIGO AKI；eICU-CRD 为 APACHE IV 评分与 PaO2/FiO2 氧合指数。‡MIMIC-IV 为 28 天死亡率，eICU-CRD 为院内死亡率。', space_after=8, italic=True)

    # ---------------- 表 2 ----------------
    add_heading_zh(doc, '表 2. Landmark-24 h 队列第 1 天→第 2 天动态轨迹表型、增量预后价值及双尺度/倾向评分重叠加权液体治疗异质性', level=2)
    t2_headers = ['分析维度 / 暴露分层', 'MIMIC-IV (N = 29,956)\n调整 OR (95% CI)', 'MIMIC-IV\n死亡率 / 边缘或 OW ARD', 'eICU-CRD (N = 53,874)\n调整 OR (95% CI)', 'eICU-CRD\n死亡率 / 边缘或 OW ARD']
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
        ['部分 A：第 1 天 → 第 2 天动态轨迹表型', '', '', '', ''],
        ['持续非淤血型（参照组）', '1.00 (Ref)', f"{md[0]['Rate_pct']:.2f}% (n={md[0]['N']:,})", '1.00 (Ref)', f"{ed[0]['Rate_pct']:.2f}% (n={ed[0]['N']:,})"],
        ['早期缓解型 S3（S3 → 非 S3）', f"{md[1]['Adj_OR']:.2f} ({md[1]['CI_lo']:.2f}–{md[1]['CI_hi']:.2f})", f"{md[1]['Rate_pct']:.2f}% (n={md[1]['N']:,})", f"{ed[1]['Adj_OR']:.2f} ({ed[1]['CI_lo']:.2f}–{ed[1]['CI_hi']:.2f})", f"{ed[1]['Rate_pct']:.2f}% (n={ed[1]['N']:,})"],
        ['新发 S3 型（非 S3 → S3）', f"{md[2]['Adj_OR']:.2f} ({md[2]['CI_lo']:.2f}–{md[2]['CI_hi']:.2f})", f"{md[2]['Rate_pct']:.2f}% (n={md[2]['N']:,})", f"{ed[2]['Adj_OR']:.2f} ({ed[2]['CI_lo']:.2f}–{ed[2]['CI_hi']:.2f})", f"{ed[2]['Rate_pct']:.2f}% (n={ed[2]['N']:,})"],
        ['持续 S3 型（S3 → S3）', f"{md[3]['Adj_OR']:.2f} ({md[3]['CI_lo']:.2f}–{md[3]['CI_hi']:.2f})", f"{md[3]['Rate_pct']:.2f}% (n={md[3]['N']:,})", f"{ed[3]['Adj_OR']:.2f} ({ed[3]['CI_lo']:.2f}–{ed[3]['CI_hi']:.2f})", f"{ed[3]['Rate_pct']:.2f}% (n={ed[3]['N']:,})"],
        ['头对头比较：持续 S3 vs 早期缓解 S3', fmt_or(mpvr), 'P < 0.0001 (E = 2.34)', fmt_or(epvr), 'P < 0.0001 (E = 1.82)'],
        ['增量 AUROC（基线 → +D1 → +D1+D2）', f"{im['M1_Baseline_AUROC']:.4f}→{im['M2_PlusD1_AUROC']:.4f}→{im['M3_PlusD1D2_AUROC']:.4f}", f"第 2 天 NRI +{im['M3_vs_M2_NRI']:.3f}", f"{ie['M1_Baseline_AUROC']:.4f}→{ie['M2_PlusD1_AUROC']:.4f}→{ie['M3_PlusD1D2_AUROC']:.4f}", f"第 2 天 NRI +{ie['M3_vs_M2_NRI']:.3f}"],
        ['部分 B：双尺度与重叠加权液体治疗异质性（S0 vs S3）', '', '', '', ''],
        ['正液体平衡（+1 L/day）：S0 vs S3', f"S0 {fmt_or(hte['mimic_cont_death28d']['or_s0'])}\nS3 {fmt_or(hte['mimic_cont_death28d']['or_s3'])}", f"S0 +{hte['mimic_cont_death28d']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 +{hte['mimic_cont_death28d']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%", f"S0 {fmt_or(hte['eicu_cont_hosp_death']['or_s0'])}\nS3 {fmt_or(hte['eicu_cont_hosp_death']['or_s3'])}", f"S0 +{hte['eicu_cont_hosp_death']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 +{hte['eicu_cont_hosp_death']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%"],
        ['主动去充血（< −0.5 L/day）：边缘标准化', f"S0 {fmt_or(hte['mimic_negbal_death28d']['or_s0'])}\nS3 {fmt_or(hte['mimic_negbal_death28d']['or_s3'])}", f"S0 {hte['mimic_negbal_death28d']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}% (NNT 16)\nS3 {hte['mimic_negbal_death28d']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}% (NNT 8)", f"S0 {fmt_or(hte['eicu_negbal_hosp_death']['or_s0'])}\nS3 {fmt_or(hte['eicu_negbal_hosp_death']['or_s3'])}", f"S0 {hte['eicu_negbal_hosp_death']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 {hte['eicu_negbal_hosp_death']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%"],
        ['重叠加权 OW（< −0.5 L/day，SMD = 0.000）', f"S0 {ow_m['S0']['OW_OR']:.2f} ({ow_m['S0']['OW_OR_CI_lo']:.2f}–{ow_m['S0']['OW_OR_CI_hi']:.2f})\nS3 {ow_m['S3']['OW_OR']:.2f} ({ow_m['S3']['OW_OR_CI_lo']:.2f}–{ow_m['S3']['OW_OR_CI_hi']:.2f})", f"S0 {ow_m['S0']['OW_ARD_pct']:.2f}% (NNT 18)\nS3 {ow_m['S3']['OW_ARD_pct']:.2f}% (NNT 8, 2.39×)", f"S0 {ow_e['S0']['OW_OR']:.2f} ({ow_e['S0']['OW_OR_CI_lo']:.2f}–{ow_e['S0']['OW_OR_CI_hi']:.2f})\nS3 {ow_e['S3']['OW_OR']:.2f} ({ow_e['S3']['OW_OR_CI_lo']:.2f}–{ow_e['S3']['OW_OR_CI_hi']:.2f})", f"S0 {ow_e['S0']['OW_ARD_pct']:.2f}% (NNT 55)\nS3 {ow_e['S3']['OW_ARD_pct']:.2f}% (NNT 26, 2.12×)"],
        ['呋塞米暴露（24–48 h，未限定负平衡）', f"S0 {fmt_or(hte['mimic_furo_death28d']['or_s0'])}\nS3 {fmt_or(hte['mimic_furo_death28d']['or_s3'])}", f"S0 +{hte['mimic_furo_death28d']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 {hte['mimic_furo_death28d']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%", f"S0 {fmt_or(hte['eicu_furo_hosp_death']['or_s0'])}\nS3 {fmt_or(hte['eicu_furo_hosp_death']['or_s3'])}", f"S0 +{hte['eicu_furo_hosp_death']['marginal_ard_0_to_1']['S0']['ard_pct']:.2f}%\nS3 {hte['eicu_furo_hosp_death']['marginal_ard_0_to_1']['S3']['ard_pct']:.2f}%"],
    ]
    tbl2 = doc.add_table(rows=1, cols=len(t2_headers))
    style_three_line_table_zh(tbl2, t2_headers, t2_rows, font_size=7.8)
    add_body_zh(doc, '所有 eICU-CRD 模型均采用跨 206 家美国医院的聚类稳健标准误。倾向评分重叠加权在全部协变量上实现精确平衡（加权后 SMD = 0.000）。完整四亚型 HTE、OW 及全部敏感性分析结果详见电子补充材料附表 S4 及 S8–S15。', space_after=8, italic=True)

    # ---------------- 4 幅主图（嵌入高清 PNG + 中文详注） ----------------
    fig_specs_zh = [
        ('Fig1_Subtype_Profiles_and_Validation.png',
         '图 1. 四大动态容量亚型的潜空间流形、10 指标标准化特征谱、六维雷达图与外部临床验证。',
         'A MIMIC-IV 构建队列（N = 8,000 分层抽样）二维 PCA 潜空间分布（PC1 23.0%，PC2 17.1%）及各亚型 1.5-SD 置信椭圆与质心；B MIMIC-IV（N = 50,255）10 项指标 Z-score 热图及其在 eICU-CRD 206 家医院（N = 95,412）零重拟合投影的质心余弦相似度（0.934–0.988）；C 六维床旁极坐标雷达图，直观对比 S3 淤血-心肾型（深红）与 S0–S2；D 独立于聚类之外的外部临床验证指标（28 天及院内死亡率、7 天 KDIGO AKI 与第 1 天胸片肺水肿）Cleveland 棒棒糖图。'),
        ('Fig2_Dynamic_Sankey_and_Trajectories.png',
         '图 2. Landmark-24 h 队列第 1 天→第 2 天动态表型演变（桑基流图）、多因素调整轨迹死亡风险与增量预后价值。',
         'A、B MIMIC-IV（N = 29,956）与 eICU-CRD（N = 53,874）第 1 天（0–24 h）至第 2 天（24–48 h）亚型演变桑基图，显示 44.2% 与 38.0% 的第 1 天 S3 患者在第 2 天发生缓解；C 双库四种轨迹表型相对持续非淤血型的多因素调整死亡 OR（95% CI），并标注持续 S3 vs 早期缓解 S3 头对头比较（MIMIC-IV OR 2.21，eICU-CRD OR 1.57，均 P < 0.0001）；D 逐步加入第 1 天与第 2 天亚型后的增量 AUROC 与第 2 天无分类 NRI（MIMIC-IV +0.317；eICU-CRD +0.244）。'),
        ('Fig3_DualScale_Fluid_HTE_and_NNT.png',
         '图 3. 双库非线性液体平衡剂量-反应曲线、倾向评分重叠加权因果去充血获益（ARD 与 NNT）及多阈值/Landmark-72 h 敏感性验证。',
         'A、B MIMIC-IV（28 天死亡）与 eICU-CRD（院内死亡）中 S0–S3 在 −2.5 至 +4.0 L/day 液体平衡区间的调整后非线性剂量-反应曲线及 95% CI 带；C 针对主动去充血（< −0.5 L/day）的因果倾向评分重叠加权绝对风险差（OW ARD，精确协变量平衡 SMD = 0.000）与推算 NNT，证实 S3 获益为 S0 的 2.39 倍（MIMIC-IV NNT 8 vs 18）与 2.12 倍（eICU-CRD NNT 26 vs 55）；D 四个负平衡阈值（< 0.0 至 < −1.5 L/day）的多阈值敏感性、Landmark-72 h 永生时间检验与呋塞米中性对照。'),
        ('Fig4_Bolus_Subgroups_and_Robustness.png',
         '图 4. 三种定义的清洁晶体推注反应性、10 指标 LOFO 消融、12 项方法学与硬终点敏感性森林图及双库 20 亚组一致性。',
         'A MIMIC-IV 清洁晶体推注（N = 11,570）校正推注前 MAP 后在三种 ΔMAP 阈值（≥ 5 mmHg、≥ 10%、≥ 15%）下的反应性 OR，显示 S2 与 S3 反应一致钝化；B 10 指标逐一剔除消融（LOFO）证实即使剔除 CVP 或 NT-proBNP，S3 死亡 OR 仍紧缩于 1.96–2.43 且 ARI 稳定；C 12 项方法学、替代硬结局与人群排除敏感性森林图（含重度 AKI OR 5.79、7 天 RRT OR 13.36、k-means、K=3/K=5 及 E-value 2.36）；D MIMIC-IV 与 eICU-CRD 共 20 个临床亚组中 S3 相对 S0 调整死亡风险的一致性（均 P < 0.0001）。'),
    ]
    for fname, ftitle, fcap in fig_specs_zh:
        doc.add_page_break()
        add_heading_zh(doc, ftitle, level=2)
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(FIG_DIR / fname), width=Inches(6.7))
        add_body_zh(doc, fcap, space_after=6, italic=True)

    out_zh = MANUSCRIPT_DIR / '01_手稿中文版_动态容量亚型与液体治疗异质性_CriticalCare.docx'
    doc.save(out_zh)
    print(f"Saved full Chinese manuscript: {out_zh}")


def main():
    m = json.loads((OUT_DIR / 'master_results.json').read_text())
    s = json.loads((OUT_DIR / 'sensitivity_results.json').read_text())
    build_chinese_manuscript(m, s)


if __name__ == '__main__':
    main()
