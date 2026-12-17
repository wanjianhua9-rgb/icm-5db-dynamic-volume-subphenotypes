# 危重症患者动态容量亚表型与主动去充血治疗效应异质性（五库跨大西洋验证开源仓库）

> ***Intensive Care Medicine* 原创论著配套可复现代码与汇总结果仓库**
> **英文题目**：*Dynamic volume subphenotypes and heterogeneity of response to active decongestion in critically ill patients: a multicenter validation study*
> **中文题目**：危重症患者动态容量亚表型与主动去充血治疗效应异质性：一项多中心验证研究
> *(English documentation: [README.md](README.md))*

## 研究概述

针对危重症非分层液体管理随机对照试验（CLASSIC、CLOVERS）屡呈中性结果，以及中心静脉压（CVP）和利钠肽存在严重选择性缺失这一临床转化瓶颈，本研究构建了**精确边缘化期望最大化高斯混合模型（EM-GMM）**，基于覆盖五大生理维度的 10 项常规电子病历（EHR）指标，在美国 **MIMIC-IV v3.1** 中推导四种动态容量亚表型，并将固定模型参数**零重拟合**外推至北美与欧洲 4 个独立数据库（**eICU-CRD v2.0**、**NWICU v0.1.0**、**SICdb v1.0.8**、**HiRID v1.1.1**；总分析例数 **N = 194,044**，Landmark-24 h 队列 **N = 111,512**）。

### 核心验证结论

1. **跨大西洋零重拟合复现**：四种亚表型（S0 正常容量型、S1 高排/去淤血型、S2 血管舒张型、S3 淤血-心肾型）在完整 10 指标外部队列中质心余弦相似度达 `0.934–0.988`；在结构性缺失 CVP、尿量与液体平衡的 NWICU（7/10 指标）中仍以 `0.945–0.993` 的余弦相似度稳定保留 S0/S2/S3。
2. **五库一致的预后分层与器官淤血验证**：S3 在全部 5 个数据库中均对应最高校正死亡风险（**5 库随机效应汇总调整 OR 2.20 [95% CI 1.54–3.15]，P < 0.0001**），并与胸片肺水肿（`41.2%` vs `23.5%`）、7 天 AKI（`59.1%` vs `21.1%`）、奥地利 SICdb 17.7 倍 CRRT 需求（`16.9%` vs `1.0%`）及升高有创肺动脉舒张压（`20.9` vs `17.6 mmHg`）高度一致。
3. **第 2 天动态演进关键预后节点（N = 111,512）**：持续型 S3 相对早期缓解型 S3 在全部 5 个数据库中均使校正死亡风险升至两倍以上（**5 库汇总 OR 2.07 [1.70–2.50]，P < 0.0001**；第 2 天无分类 NRI `+0.244` 至 `+0.431`）。
4. **欧美四库因果重叠加权主动去充血异质性**：在全部 4 个含液体平衡记录的数据库中实现精确协变量平衡（加权后全部 SMD = 0.000）后，主动去充血（`< −0.5 L/day`）在 **S3 中带来的汇总因果绝对生存获益达 S0 的 2.91 倍**（**−8.51% [−13.31% 至 −3.71%]，NNT 12** vs **−2.92% [−5.77% 至 −0.08%]，NNT 34**）；清洁晶体推注反应性（N = 11,570）则在 S2（`OR 0.63`）与 S3（`OR 0.72`）显著钝化。

## 脚本管线说明（`scripts/01`–`16`）

| 阶段 | 脚本文件 | 核心功能 |
| :--- | :--- | :--- |
| **路径配置** | `_paths.py` | 统一解析全部输入与输出目录（环境变量优先，缺省回落到仓库相对路径），因此任何脚本源码均无需修改 |
| **数据提取** | `01_extract_mimic_full.py` | MIMIC-IV v3.1 队列、第 1/2 天 10 项指标、清洁晶体推注与外部器官验证指标提取 |
| **数据提取** | `02_extract_eicu_full.py` | eICU-CRD v2.0（美国 206 家医院）队列、第 1/2 天特征与 APACHE IV 提取 |
| **双库核心分析** | `03_run_full_dualdb_analysis.py` | 精确边缘化 EM-GMM 构建、eICU 零重拟合验证、动态轨迹、液体 HTE 与推注分析 |
| **历史版本归档** | `04`–`07`, `10`–`12` | *Critical Care* 初版、双库同步版与双库 ICM 版本的图表与投稿包构建脚本 |
| **10 维敏感性** | `08_run_comprehensive_sensitivity_analyses.py` | 后验阈值、替代算法、10 指标 LOFO 消融、重叠加权、跨 11 类 ICU 与 E-value |
| **双库高精图表** | `09_generate_top_journal_figures.py` | 生成主图 Fig. 4 及电子补充材料附图 Fig. E1–E4（300 DPI） |
| **三新库审计** | `13_audit_three_new_icu_dbs.py` | NWICU v0.1.0、SICdb v1.0.8、HiRID v1.1.1 指标提取、欧洲单位换算与零重拟合审计 |
| **五库核心汇总** | `14_run_5db_master_analysis.py` | 补齐 SICdb/HiRID 混杂校正（升压药、有创机械通气、呋塞米）与五库随机效应荟萃分析 |
| **五库顶刊图表** | `15_generate_5db_icm_figures.py` | 重绘 300 DPI 五库跨大西洋主图 Fig. 1–3 |
| **ICM 投稿包** | `16_build_icm_5db_submission_package.py` | 一键生成五库 ICM 中英文手稿、Cover Letter、ESM 并执行字数与学术用语自动校验 |

## 环境变量与路径配置

全部输入与输出目录由 `scripts/_paths.py` 从环境变量解析，未设置时回落到仓库内相对路径，因此**无需修改任何脚本源码**。复制模板并按需填写后导出即可：

```bash
cp config/paths.example.env config/paths.env
# 填写 5 个 PhysioNet 数据库路径与 2 个预抽取输入目录
set -a; source config/paths.env; set +a
```

| 环境变量 | 默认值 | 使用脚本 | 内容 |
| :--- | :--- | :--- | :--- |
| `MIMIC_IV_DIR` | `data/mimiciv-3.1` | 01 | MIMIC-IV v3.1 `hosp/`、`icu/` 原始表 |
| `EICU_CRD_DIR` | `data/eicu-crd-2.0` | 02 | eICU-CRD v2.0 原始表 |
| `NWICU_DIR` | `data/nwicu-0.1.0` | 13 | NWICU v0.1.0 原始表 |
| `SICDB_DIR` | `data/sicdb-1.0.8` | 13, 14 | SICdb v1.0.8 原始表 |
| `HIRID_DIR` | `data/hirid-1.1.1` | 13, 14 | HiRID v1.1.1 parquet 表 |
| `MIMIC_NOTE_DIR` | `data/mimic-iv-note-2.2/note` | 01 | MIMIC-IV-Note 影像报告 |
| `HIDDEN_FLUID_DIR` | `data/precomputed/hidden_fluid` | 01 | 预抽取隐藏液体数据集 |
| `CVP_BOLUS_DIR` | `data/precomputed/cvp_bolus` | 01 | 预抽取 CVP / 推注 / 升压药 / MAP-身高表 |
| `WORK_DIR` | `work` | 01–15 | 中间 pickle 与缓存 |
| `RESULTS_DIR` | `results` | 03–16 | 汇总 JSON（CSV 位于 `results/tables`） |
| `FIGURE_DIR` | `figures` | 04, 06, 09, 15, 16 | 300 DPI 图件 |
| `MANUSCRIPT_DIR` | `manuscript` | 05, 07, 10, 11, 12, 16 | 生成的 .docx 投稿文件与 .xlsx 审计表 |

## 快速运行

```bash
conda env create -f environment.yml
conda activate icm-volume-subphenotypes
bash run_pipeline.sh --stage all
```

> **数据合规声明**：本仓库仅包含可复现分析代码、固定衍生模型质心与去标识化汇总结果，不含任何患者个体级数据。原始数据库须通过 PhysioNet 认证协议申请获取。
