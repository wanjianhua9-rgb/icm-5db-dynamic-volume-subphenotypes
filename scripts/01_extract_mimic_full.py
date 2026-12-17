import re
from pathlib import Path
import numpy as np
import pandas as pd

TMP_DIR = Path('/Volumes/万剑华硬盘/液体管理/tmp/Dynamic_Volume_Subtypes_DualDB_20261215')
TMP_DIR.mkdir(parents=True, exist_ok=True)
TMP_HF = Path('/Volumes/万剑华硬盘/液体管理/tmp/hidden_fluid_20261031/data')
TMP_CVP = Path('/Volumes/万剑华硬盘/液体管理/tmp/cvp_bolus_20261101/data')
RAW_MIMIC = Path('/Volumes/万剑华硬盘/数据库/项目20：公共数据库爬取/raw_data/mimiciv-3.1')
NOTE_DIR = Path('/Volumes/万剑华硬盘/数据库/mimic-iv-note-2.2/note')


def main():
    print("=== [1/2] Extracting Full Harmonized MIMIC-IV 3.1 Dataset (Day 1 + Day 2 + Validators) ===")
    use_cols = [
        'subject_id', 'hadm_id', 'stay_id', 'first_careunit', 'intime', 'outtime', 'los',
        'gender', 'age_at_intime', 'dod', 'deathtime', 'hosp_death', 'icu_death', 'esrd_kdigo',
        'invasive_vent_24h', 'niv_24h', 'vaso_any_24h', 'weight_final',
        'o24_urine', 'o2472_urine', 'balance_iv_0_24h', 'balance_iv_24_72h',
        'resuscitation_bolus_0_24h', 'resuscitation_bolus_24_72h',
        'continuous_crystalloid_0_24h', 'continuous_crystalloid_24_72h',
        'med_aqueous_0_24h', 'med_aqueous_24_72h',
        'creat_base_adj', 'bun_base', 'lactate_base', 'albumin_base', 'hct_base',
        'chf', 'ckd', 'liver', 'diabetes', 'sepsis', 'shock',
        'aki_7d', 'aki_48h', 'aki_stage_7d', 'rrt_7d', 'aki_24to7d_incident_kdigo'
    ]
    ad = pd.read_csv(TMP_HF / 'analysis_dataset.csv', usecols=use_cols, low_memory=False)
    ad['intime'] = pd.to_datetime(ad['intime'])
    ad['outtime'] = pd.to_datetime(ad['outtime'])
    ad['dod'] = pd.to_datetime(ad['dod'], errors='coerce')
    ad['deathtime'] = pd.to_datetime(ad['deathtime'], errors='coerce')
    ad = ad.sort_values(['subject_id', 'intime']).drop_duplicates('subject_id', keep='first').copy()
    ad = ad[(ad['los'] >= 1.0) & (ad['esrd_kdigo'] != 1)].copy()
    ad['male'] = (ad['gender'] == 'M').astype(int)
    ad['cvicu'] = ad['first_careunit'].astype(str).str.contains('CVICU|Cardiac Vascular', case=False, na=False).astype(int)
    ad['cardiac_icu'] = ad['first_careunit'].astype(str).str.contains('CVICU|Cardiac|CCU|Coronary', case=False, na=False).astype(int)
    death_eff = ad['deathtime'].combine_first(ad['dod'])
    ad['death_28d'] = ((death_eff.notna()) & ((death_eff - ad['intime']).dt.total_seconds() / 86400.0 <= 28.0)).astype(int)
    ad['death_post48h_28d'] = np.where(ad['los'] >= 2.0, ad['death_28d'], np.nan)
    ad['hosp_death'] = pd.to_numeric(ad['hosp_death'], errors='coerce').fillna(0).astype(int)
    ad['icu_los_7d'] = (ad['los'] >= 7.0).astype(int)

    stay_set = set(ad['stay_id'])
    hadm_set = set(ad['hadm_id'])
    intime_map = ad.set_index('stay_id')['intime'].to_dict()
    hadm_intime = ad.set_index('hadm_id')['intime'].to_dict()
    print(f"Base MIMIC-IV cohort (adult first ICU, LOS>=24h, non-ESRD): N = {len(ad):,}")

    # 1. CVP (0-24h and 24-48h)
    cvp = pd.read_csv(TMP_CVP / 'cvp_220074_raw.csv', usecols=['stay_id', 'charttime', 'valuenum'])
    cvp = cvp[cvp['stay_id'].isin(stay_set) & (cvp['valuenum'] >= 0) & (cvp['valuenum'] <= 40)].copy()
    cvp['charttime'] = pd.to_datetime(cvp['charttime'])
    cvp['h'] = (cvp['charttime'] - cvp['stay_id'].map(intime_map)).dt.total_seconds() / 3600.0
    cvp_d1 = cvp[(cvp['h'] >= 0) & (cvp['h'] <= 24)].groupby('stay_id')['valuenum'].median().rename('cvp_d1')
    cvp_d2 = cvp[(cvp['h'] > 24) & (cvp['h'] <= 48)].groupby('stay_id')['valuenum'].median().rename('cvp_d2')

    # 2. First crystalloid bolus (0-24h) + pre/post MAP & vasopressor escalation check
    bol = pd.read_csv(TMP_CVP / 'bolus_candidates_raw.csv', usecols=['stay_id', 'starttime', 'itemid', 'amount'])
    bol = bol[bol['stay_id'].isin(stay_set) & bol['itemid'].isin([225158, 225828]) & (bol['amount'] >= 250) & (bol['amount'] <= 1000)].copy()
    bol['starttime'] = pd.to_datetime(bol['starttime'])
    bol['h'] = (bol['starttime'] - bol['stay_id'].map(intime_map)).dt.total_seconds() / 3600.0
    first_bol = bol[(bol['h'] >= 0) & (bol['h'] <= 24)].sort_values(['stay_id', 'starttime']).drop_duplicates('stay_id', keep='first')
    bol_t_map = first_bol.set_index('stay_id')['starttime'].to_dict()

    # Check vasopressor initiation within [bolus_start, bolus_start + 90 min]
    vaso = pd.read_csv(TMP_CVP / 'vasopressor_raw.csv', usecols=['stay_id', 'starttime'])
    vaso = vaso[vaso['stay_id'].isin(bol_t_map)].copy()
    vaso['starttime'] = pd.to_datetime(vaso['starttime'])
    vdt = (vaso['starttime'] - vaso['stay_id'].map(bol_t_map)).dt.total_seconds() / 60.0
    vaso_new_after_bol = set(vaso.loc[(vdt >= 0) & (vdt <= 90), 'stay_id'].unique())

    map_d1_l, map_d2_l, pre_b_l, post_b_l = [], [], [], []
    for ch in pd.read_csv(TMP_CVP / 'map_height_raw.csv', usecols=['stay_id', 'charttime', 'itemid', 'valuenum'], chunksize=2_000_000):
        ch = ch[ch['stay_id'].isin(stay_set) & ch['itemid'].isin([220052, 220181, 225312]) & (ch['valuenum'] >= 25) & (ch['valuenum'] <= 180)].copy()
        if ch.empty: continue
        ch['charttime'] = pd.to_datetime(ch['charttime'])
        ch['h'] = (ch['charttime'] - ch['stay_id'].map(intime_map)).dt.total_seconds() / 3600.0
        d1 = ch[(ch['h'] >= 0) & (ch['h'] <= 24)]
        if not d1.empty: map_d1_l.append(d1.groupby('stay_id')['valuenum'].median())
        d2 = ch[(ch['h'] > 24) & (ch['h'] <= 48)]
        if not d2.empty: map_d2_l.append(d2.groupby('stay_id')['valuenum'].median())
        cb = ch[ch['stay_id'].isin(bol_t_map)].copy()
        if not cb.empty:
            dt = (cb['charttime'] - cb['stay_id'].map(bol_t_map)).dt.total_seconds() / 60.0
            pr = cb[(dt >= -60) & (dt <= 0)]
            po = cb[(dt >= 15) & (dt <= 90)]
            if not pr.empty: pre_b_l.append(pr.groupby('stay_id')['valuenum'].last())
            if not po.empty: post_b_l.append(po.groupby('stay_id')['valuenum'].max())
    map_d1 = pd.concat(map_d1_l).groupby(level=0).median().rename('map_d1')
    map_d2 = pd.concat(map_d2_l).groupby(level=0).median().rename('map_d2')
    map_pre_b = pd.concat(pre_b_l).groupby(level=0).last().rename('map_pre_bol')
    map_post_b = pd.concat(post_b_l).groupby(level=0).max().rename('map_post_bol')

    # 3. Raw labevents: NT-proBNP (50963) in [-24, +24h], plus Day-2 (24-48h) Creatinine (50912), BUN (51006), Lactate (50813), Hct (51221)
    lab_ids = {50963, 50912, 51006, 50813, 51221}
    bnp_l, d2_lab_l = [], []
    for ch in pd.read_csv(RAW_MIMIC / 'hosp/labevents.csv.gz', usecols=['hadm_id', 'itemid', 'charttime', 'valuenum'], chunksize=3_000_000):
        sub = ch[ch['itemid'].isin(lab_ids) & ch['hadm_id'].isin(hadm_set) & ch['valuenum'].notna() & (ch['valuenum'] > 0)].copy()
        if sub.empty: continue
        sub['charttime'] = pd.to_datetime(sub['charttime'])
        dh = (sub['charttime'] - sub['hadm_id'].map(hadm_intime)).dt.total_seconds() / 3600.0
        b = sub[(sub['itemid'] == 50963) & (dh >= -24) & (dh <= 24)]
        if not b.empty: bnp_l.append(b[['hadm_id', 'valuenum']])
        d2s = sub[(sub['itemid'] != 50963) & (dh > 24) & (dh <= 48)]
        if not d2s.empty: d2_lab_l.append(d2s[['hadm_id', 'itemid', 'valuenum']])
    bnp_s = pd.concat(bnp_l, ignore_index=True).groupby('hadm_id')['valuenum'].max().rename('ntprobnp')
    d2_labs = pd.concat(d2_lab_l, ignore_index=True).groupby(['hadm_id', 'itemid'])['valuenum'].median().unstack().rename(
        columns={50912: 'creat_d2', 51006: 'bun_d2', 50813: 'lactate_d2', 51221: 'hct_d2'}
    ).reset_index()

    # 4. Loop diuretic (Furosemide 221794, 228340) in 24-48h from raw inputevents.csv.gz
    furo_stays_24_48 = set()
    for ch in pd.read_csv(RAW_MIMIC / 'icu/inputevents.csv.gz', usecols=['stay_id', 'starttime', 'itemid', 'amount'], chunksize=2_000_000):
        sub = ch[ch['itemid'].isin([221794, 228340]) & ch['stay_id'].isin(stay_set) & (ch['amount'] > 0)].copy()
        if sub.empty: continue
        sub['starttime'] = pd.to_datetime(sub['starttime'])
        dh = (sub['starttime'] - sub['stay_id'].map(intime_map)).dt.total_seconds() / 3600.0
        furo_stays_24_48.update(sub.loc[(dh > 24) & (dh <= 48), 'stay_id'].unique())

    # 5. CXR pulmonary edema in 0-24h from MIMIC-IV-Note radiology.csv.gz (external physiological validator!)
    cxr_edema_hadms = set()
    cxr_note_hadms = set()
    edema_rx = re.compile(r'pulmonary\s+edema|pulmonary\s+vascular\s+congestion|interstitial\s+edema', re.I)
    neg_rx = re.compile(r'no\s+(?:evidence\s+of\s+)?(?:pulmonary\s+edema|vascular\s+congestion|interstitial\s+edema)|without\s+pulmonary\s+edema', re.I)
    for ch in pd.read_csv(NOTE_DIR / 'radiology.csv.gz', usecols=['hadm_id', 'charttime', 'text'], chunksize=50000):
        ch = ch[ch['hadm_id'].isin(hadm_set)].copy()
        if ch.empty: continue
        ch['charttime'] = pd.to_datetime(ch['charttime'], errors='coerce')
        dh = (ch['charttime'] - ch['hadm_id'].map(hadm_intime)).dt.total_seconds() / 3600.0
        ch = ch[(dh >= -12) & (dh <= 24)]
        if ch.empty: continue
        cxr_note_hadms.update(ch['hadm_id'].unique())
        txt = ch['text'].astype(str)
        pos = txt.str.contains(edema_rx, na=False) & ~txt.str.contains(neg_rx, na=False)
        cxr_edema_hadms.update(ch.loc[pos, 'hadm_id'].unique())

    # Merge all
    ad = ad.merge(cvp_d1, on='stay_id', how='left').merge(cvp_d2, on='stay_id', how='left')
    ad = ad.merge(map_d1, on='stay_id', how='left').merge(map_d2, on='stay_id', how='left')
    ad = ad.merge(map_pre_b, on='stay_id', how='left').merge(map_post_b, on='stay_id', how='left')
    ad = ad.merge(bnp_s, on='hadm_id', how='left').merge(d2_labs, on='hadm_id', how='left')
    ad['vaso_new_after_bol'] = ad['stay_id'].isin(vaso_new_after_bol).astype(int)
    ad['furosemide_24_48h'] = ad['stay_id'].isin(furo_stays_24_48).astype(int)
    ad['cxr_edema_d1'] = np.where(ad['hadm_id'].isin(cxr_note_hadms), ad['hadm_id'].isin(cxr_edema_hadms).astype(float), np.nan)

    # Harmonized derived features (Day 1 & Day 2)
    wt = ad['weight_final'].clip(35, 180)
    ad['uo_d1'] = (ad['o24_urine'] / wt) / 24.0
    ad.loc[(ad['uo_d1'] < 0) | (ad['uo_d1'] > 10), 'uo_d1'] = np.nan
    ad['uo_d2'] = (ad['o2472_urine'] / wt) / 48.0
    ad.loc[(ad['uo_d2'] < 0) | (ad['uo_d2'] > 10), 'uo_d2'] = np.nan
    ad['fb_d1'] = ad['balance_iv_0_24h'] / wt
    ad.loc[(ad['fb_d1'] < -150) | (ad['fb_d1'] > 250), 'fb_d1'] = np.nan
    ad['fb_d2'] = (ad['balance_iv_24_72h'] / wt) / 2.0
    ad.loc[(ad['fb_d2'] < -150) | (ad['fb_d2'] > 250), 'fb_d2'] = np.nan
    ad['fb24_72_L_day'] = (ad['balance_iv_24_72h'] / 1000.0) / 2.0
    ad['buncr_d1'] = ad['bun_base'] / ad['creat_base_adj'].clip(0.3, None)
    ad.loc[(ad['buncr_d1'] < 0) | (ad['buncr_d1'] > 100), 'buncr_d1'] = np.nan
    ad['buncr_d2'] = ad['bun_d2'] / ad['creat_d2'].clip(0.3, None)
    ad.loc[(ad['buncr_d2'] < 0) | (ad['buncr_d2'] > 100), 'buncr_d2'] = np.nan

    out_pkl = TMP_DIR / 'mimic_full.pkl'
    ad.to_pickle(out_pkl)
    print(f"Saved {out_pkl}: shape={ad.shape}, CXR edema coverage={ad['cxr_edema_d1'].notna().sum():,}, Furosemide 24-48h={ad['furosemide_24_48h'].sum():,}")


if __name__ == '__main__':
    main()
