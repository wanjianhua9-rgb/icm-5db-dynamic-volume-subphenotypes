from pathlib import Path
import numpy as np
import pandas as pd

TMP_DIR = Path('/Volumes/万剑华硬盘/液体管理/tmp/Dynamic_Volume_Subtypes_DualDB_20261215')
TMP_DIR.mkdir(parents=True, exist_ok=True)
E = Path('/Volumes/万剑华硬盘/数据库/项目20：公共数据库爬取/raw_data/eicu数据库/EICU 2.0数据')


def main():
    print("=== [2/2] Extracting Full Harmonized eICU-CRD 2.0 Dataset (Day 1 + Day 2 + Validators) ===")
    pat = pd.read_csv(E / 'patient.csv.gz', usecols=[
        'patientunitstayid', 'uniquepid', 'patienthealthsystemstayid', 'age', 'gender',
        'hospitalid', 'unittype', 'apacheadmissiondx', 'unitvisitnumber', 'admissionweight',
        'unitdischargeoffset', 'hospitaldischargestatus', 'unitdischargestatus'
    ], low_memory=False)
    pat['age_num'] = pd.to_numeric(pat['age'].astype(str).str.replace('> 89', '90', regex=False), errors='coerce')
    pat = pat[(pat['age_num'] >= 18) & (pat['unitvisitnumber'] == 1) & (pat['unitdischargeoffset'] >= 1440)].sort_values(
        ['uniquepid', 'patienthealthsystemstayid', 'patientunitstayid']
    ).drop_duplicates('uniquepid', keep='first').copy()
    pat['male'] = (pat['gender'] == 'Male').astype(int)
    pat['hosp_death'] = (pat['hospitaldischargestatus'] == 'Expired').astype(int)
    pat['icu_death'] = (pat['unitdischargestatus'] == 'Expired').astype(int)
    pat['icu_los_7d'] = (pat['unitdischargeoffset'] >= 10080).astype(int)
    pat['cardiac_icu'] = pat['unittype'].astype(str).str.contains('Cardiac|CSICU|CTICU|CCU', case=False, na=False).astype(int)
    pat['sepsis_dx'] = pat['apacheadmissiondx'].astype(str).str.contains('sepsis|septic', case=False, na=False).astype(int)
    pat['wt'] = pd.to_numeric(pat['admissionweight'], errors='coerce').clip(35, 180)

    ap = pd.read_csv(E / 'apachePatientResult.csv.gz', usecols=['patientunitstayid', 'apachescore', 'apacheversion'])
    ap = ap[ap['apacheversion'] == 'IV'].drop_duplicates('patientunitstayid')[['patientunitstayid', 'apachescore']]
    ap.loc[ap['apachescore'] < 0, 'apachescore'] = np.nan
    pat = pat.merge(ap, on='patientunitstayid', how='left')
    e_ids = set(pat['patientunitstayid'])
    print(f"Base eICU-CRD cohort (adult first ICU, LOS>=24h): N = {len(pat):,} across {pat['hospitalid'].nunique()} hospitals")

    # 1. vitalPeriodic (0-24h & 24-48h): CVP, PADP, invasive MAP, SaO2
    vp_d1_l, vp_d2_l = [], []
    for ch in pd.read_csv(E / 'vitalPeriodic.csv.gz', usecols=['patientunitstayid', 'observationoffset', 'cvp', 'padiastolic', 'systemicmean', 'sao2'], chunksize=3_000_000):
        sub = ch[ch['patientunitstayid'].isin(e_ids) & (ch['observationoffset'] >= 0) & (ch['observationoffset'] <= 2880)].copy()
        if sub.empty: continue
        sub.loc[(sub['cvp'] < 0) | (sub['cvp'] > 40), 'cvp'] = np.nan
        sub.loc[(sub['padiastolic'] < 0) | (sub['padiastolic'] > 80), 'padiastolic'] = np.nan
        sub.loc[(sub['systemicmean'] < 25) | (sub['systemicmean'] > 180), 'systemicmean'] = np.nan
        sub.loc[(sub['sao2'] < 50) | (sub['sao2'] > 100), 'sao2'] = np.nan
        d1 = sub[sub['observationoffset'] <= 1440]
        if not d1.empty:
            vp_d1_l.append(d1.groupby('patientunitstayid').agg(
                cvp_d1=('cvp', 'median'), padp_d1=('padiastolic', 'median'),
                map_inv_d1=('systemicmean', 'median'), sao2_min_d1=('sao2', 'min')
            ).reset_index())
        d2 = sub[sub['observationoffset'] > 1440]
        if not d2.empty:
            vp_d2_l.append(d2.groupby('patientunitstayid').agg(
                cvp_d2=('cvp', 'median'), map_inv_d2=('systemicmean', 'median')
            ).reset_index())
    vp_d1 = pd.concat(vp_d1_l, ignore_index=True).groupby('patientunitstayid').agg(
        cvp_d1=('cvp_d1', 'median'), padp_d1=('padp_d1', 'median'),
        map_inv_d1=('map_inv_d1', 'median'), sao2_min_d1=('sao2_min_d1', 'min')
    ).reset_index()
    vp_d2 = pd.concat(vp_d2_l, ignore_index=True).groupby('patientunitstayid').median().reset_index()

    # 2. vitalAperiodic (0-24h & 24-48h): Noninvasive MAP
    va_d1_l, va_d2_l = [], []
    for ch in pd.read_csv(E / 'vitalAperiodic.csv.gz', usecols=['patientunitstayid', 'observationoffset', 'noninvasivemean'], chunksize=2_000_000):
        sub = ch[ch['patientunitstayid'].isin(e_ids) & (ch['observationoffset'] >= 0) & (ch['observationoffset'] <= 2880) & (ch['noninvasivemean'] >= 25) & (ch['noninvasivemean'] <= 180)]
        if sub.empty: continue
        d1 = sub[sub['observationoffset'] <= 1440]
        if not d1.empty: va_d1_l.append(d1.groupby('patientunitstayid')['noninvasivemean'].median().rename('map_nib_d1').reset_index())
        d2 = sub[sub['observationoffset'] > 1440]
        if not d2.empty: va_d2_l.append(d2.groupby('patientunitstayid')['noninvasivemean'].median().rename('map_nib_d2').reset_index())
    va_d1 = pd.concat(va_d1_l, ignore_index=True).groupby('patientunitstayid')['map_nib_d1'].median().reset_index()
    va_d2 = pd.concat(va_d2_l, ignore_index=True).groupby('patientunitstayid')['map_nib_d2'].median().reset_index()

    # 3. lab.csv.gz: Day-1 ([-24h, +24h]) & Day-2 (24-48h) labs + PaO2/FiO2
    want = {'BNP', 'lactate', 'creatinine', 'BUN', 'Hct', 'albumin', 'paO2', 'FiO2'}
    l1_rows, l2_rows, pf_rows = [], [], []
    for ch in pd.read_csv(E / 'lab.csv.gz', usecols=['patientunitstayid', 'labresultoffset', 'labname', 'labresult'], chunksize=3_000_000):
        sub = ch[ch['patientunitstayid'].isin(e_ids) & ch['labname'].isin(want) & (ch['labresultoffset'] >= -1440) & (ch['labresultoffset'] <= 2880) & ch['labresult'].notna()]
        if sub.empty: continue
        d1 = sub[(sub['labresultoffset'] <= 1440) & ~sub['labname'].isin(['paO2', 'FiO2'])]
        if not d1.empty: l1_rows.append(d1[['patientunitstayid', 'labname', 'labresult']])
        d2 = sub[(sub['labresultoffset'] > 1440) & sub['labname'].isin(['lactate', 'creatinine', 'BUN', 'Hct'])]
        if not d2.empty: l2_rows.append(d2[['patientunitstayid', 'labname', 'labresult']])
        pf = sub[(sub['labresultoffset'] >= 0) & (sub['labresultoffset'] <= 1440) & sub['labname'].isin(['paO2', 'FiO2'])]
        if not pf.empty: pf_rows.append(pf[['patientunitstayid', 'labname', 'labresult']])

    labs_d1 = pd.concat(l1_rows, ignore_index=True).groupby(['patientunitstayid', 'labname'])['labresult'].median().unstack().rename(
        columns={'BNP': 'bnp', 'lactate': 'lactate_d1', 'creatinine': 'creat_d1', 'BUN': 'bun_d1', 'Hct': 'hct_d1', 'albumin': 'albumin_d1'}
    ).reset_index()
    labs_d2 = pd.concat(l2_rows, ignore_index=True).groupby(['patientunitstayid', 'labname'])['labresult'].median().unstack().rename(
        columns={'lactate': 'lactate_d2', 'creatinine': 'creat_d2', 'BUN': 'bun_d2', 'Hct': 'hct_d2'}
    ).reset_index()
    pf_all = pd.concat(pf_rows, ignore_index=True)
    pao2 = pf_all[pf_all['labname'] == 'paO2'].groupby('patientunitstayid')['labresult'].min().rename('pao2_min')
    fio2 = pf_all[pf_all['labname'] == 'FiO2'].groupby('patientunitstayid')['labresult'].max().rename('fio2_max')
    pf_df = pd.concat([pao2, fio2], axis=1).reset_index()
    pf_df['fio2_frac'] = np.where(pf_df['fio2_max'] > 1.0, pf_df['fio2_max'] / 100.0, pf_df['fio2_max'])
    pf_df.loc[(pf_df['fio2_frac'] < 0.21) | (pf_df['fio2_frac'] > 1.0), 'fio2_frac'] = np.nan
    pf_df['pf_ratio_d1'] = pf_df['pao2_min'] / pf_df['fio2_frac']

    # 4. intakeOutput.csv.gz: 0-24h & 24-48h net balance & output + furosemide 24-48h
    io_d1_l, io_d2_l = [], []
    furo_eicu = set()
    for ch in pd.read_csv(E / 'intakeOutput.csv.gz', usecols=['patientunitstayid', 'intakeoutputoffset', 'nettotal', 'outputtotal', 'celllabel'], chunksize=2_000_000, low_memory=False):
        sub = ch[ch['patientunitstayid'].isin(e_ids) & (ch['intakeoutputoffset'] >= 0) & (ch['intakeoutputoffset'] <= 2880)]
        if sub.empty: continue
        d1 = sub[sub['intakeoutputoffset'] <= 1440]
        if not d1.empty:
            io_d1_l.append(d1.groupby('patientunitstayid').agg(net_d1=('nettotal', 'sum'), out_d1=('outputtotal', 'sum')).reset_index())
        d2 = sub[sub['intakeoutputoffset'] > 1440]
        if not d2.empty:
            io_d2_l.append(d2.groupby('patientunitstayid').agg(net_d2=('nettotal', 'sum'), out_d2=('outputtotal', 'sum')).reset_index())
            fm = d2['celllabel'].astype(str).str.contains('furosemide|lasix', case=False, na=False)
            if fm.any():
                furo_eicu.update(d2.loc[fm, 'patientunitstayid'].unique())
    io_d1 = pd.concat(io_d1_l, ignore_index=True).groupby('patientunitstayid').sum().reset_index()
    io_d2 = pd.concat(io_d2_l, ignore_index=True).groupby('patientunitstayid').sum().reset_index()

    # Also check medication.csv.gz for furosemide in 24-48h
    for ch in pd.read_csv(E / 'medication.csv.gz', usecols=['patientunitstayid', 'drugstartoffset', 'drugname'], chunksize=2_000_000, low_memory=False):
        sub = ch[ch['patientunitstayid'].isin(e_ids) & (ch['drugstartoffset'] > 1440) & (ch['drugstartoffset'] <= 2880)]
        if sub.empty: continue
        fm = sub['drugname'].astype(str).str.contains('furosemide|lasix', case=False, na=False)
        if fm.any():
            furo_eicu.update(sub.loc[fm, 'patientunitstayid'].unique())

    # 5. Vasopressor in 0-24h from infusionDrug.csv.gz & IMV in 0-24h from respiratoryCare.csv.gz
    vaso_eicu = set()
    for ch in pd.read_csv(E / 'infusionDrug.csv.gz', usecols=['patientunitstayid', 'infusionoffset', 'drugname'], chunksize=2_000_000, low_memory=False):
        sub = ch[ch['patientunitstayid'].isin(e_ids) & (ch['infusionoffset'] >= 0) & (ch['infusionoffset'] <= 1440)]
        if sub.empty: continue
        vm = sub['drugname'].astype(str).str.contains('norepinephrine|epinephrine|vasopressin|phenylephrine|dopamine', case=False, na=False)
        if vm.any():
            vaso_eicu.update(sub.loc[vm, 'patientunitstayid'].unique())

    rc = pd.read_csv(E / 'respiratoryCare.csv.gz', usecols=['patientunitstayid', 'ventstartoffset'])
    imv_eicu = set(rc.loc[rc['patientunitstayid'].isin(e_ids) & rc['ventstartoffset'].notna() & (rc['ventstartoffset'] <= 1440), 'patientunitstayid'].unique())

    # Merge all
    df = pat.merge(vp_d1, on='patientunitstayid', how='left').merge(vp_d2, on='patientunitstayid', how='left')
    df = df.merge(va_d1, on='patientunitstayid', how='left').merge(va_d2, on='patientunitstayid', how='left')
    df = df.merge(labs_d1, on='patientunitstayid', how='left').merge(labs_d2, on='patientunitstayid', how='left')
    df = df.merge(pf_df[['patientunitstayid', 'pf_ratio_d1']], on='patientunitstayid', how='left')
    df = df.merge(io_d1, on='patientunitstayid', how='left').merge(io_d2, on='patientunitstayid', how='left')

    df['map_d1'] = df['map_inv_d1'].combine_first(df['map_nib_d1'])
    df['map_d2'] = df['map_inv_d2'].combine_first(df['map_nib_d2'])
    df['vaso_d1'] = df['patientunitstayid'].isin(vaso_eicu).astype(int)
    df['imv_d1'] = df['patientunitstayid'].isin(imv_eicu).astype(int)
    df['furosemide_24_48h'] = df['patientunitstayid'].isin(furo_eicu).astype(int)

    df['buncr_d1'] = df['bun_d1'] / df['creat_d1'].clip(0.3, None)
    df.loc[(df['buncr_d1'] < 0) | (df['buncr_d1'] > 100), 'buncr_d1'] = np.nan
    df['buncr_d2'] = df['bun_d2'] / df['creat_d2'].clip(0.3, None)
    df.loc[(df['buncr_d2'] < 0) | (df['buncr_d2'] > 100), 'buncr_d2'] = np.nan
    df['uo_d1'] = (df['out_d1'] / df['wt']) / 24.0
    df.loc[(df['uo_d1'] < 0) | (df['uo_d1'] > 10), 'uo_d1'] = np.nan
    df['uo_d2'] = (df['out_d2'] / df['wt']) / 24.0
    df.loc[(df['uo_d2'] < 0) | (df['uo_d2'] > 10), 'uo_d2'] = np.nan
    df['fb_d1'] = df['net_d1'] / df['wt']
    df.loc[(df['fb_d1'] < -150) | (df['fb_d1'] > 250), 'fb_d1'] = np.nan
    df['fb_d2'] = df['net_d2'] / df['wt']
    df.loc[(df['fb_d2'] < -150) | (df['fb_d2'] > 250), 'fb_d2'] = np.nan
    df['fb24_48_L'] = df['net_d2'] / 1000.0

    out_pkl = TMP_DIR / 'eicu_full.pkl'
    df.to_pickle(out_pkl)
    print(f"Saved {out_pkl}: shape={df.shape}, MAP_d1 coverage={100*df['map_d1'].notna().mean():.1f}%, Furosemide 24-48h={df['furosemide_24_48h'].sum():,}")


if __name__ == '__main__':
    main()
