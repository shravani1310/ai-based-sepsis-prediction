import pandas as pd
import numpy as np

# ======================================================
# STEP 1: Safe CSV reading & lowercase normalization
# ======================================================
def safe_read_csv(file_path):
    df = pd.read_csv(file_path, engine='python')
    # Remove duplicate headers inside CSV
    header = df.columns[0]
    df = df[df[df.columns[0]] != header]
    # Normalize columns to lowercase
    df.columns = df.columns.str.lower()
    return df

print("📥 Loading data...")
diag = safe_read_csv("/Users/khushboogolampalle/Desktop/Shanu/ai-based-sepsis-prediction/src/DIAGNOSES_ICD.csv")
proc = safe_read_csv("/Users/khushboogolampalle/Desktop/Shanu/ai-based-sepsis-prediction/src/PROCEDURES_ICD.csv")
cohort = safe_read_csv("/Users/khushboogolampalle/Desktop/Shanu/ai-based-sepsis-prediction/src/integrated_patients_admissions_icustays.csv")
measurements = safe_read_csv("/Users/khushboogolampalle/Desktop/Shanu/ai-based-sepsis-prediction/src/bquxjob_1369a702_199f38e0103.csv")

# Ensure IDs are integers
for df in [diag, proc, cohort]:
    df['subject_id'] = df['subject_id'].astype(int)
    df['hadm_id'] = df['hadm_id'].astype(int)

# ======================================================
# STEP 2: Normalize ICD codes (strip spaces, pad zeros)
# ======================================================
diag['icd9_code'] = diag['icd9_code'].astype(str).str.strip().str.zfill(5)
proc['icd9_code'] = proc['icd9_code'].astype(str).str.strip().str.zfill(5)

# ======================================================
# STEP 3: Angus sepsis labeling
# ======================================================
print("🧠 Applying Angus sepsis labeling...")

# Infection ICD prefixes
infection_prefixes_3 = ['001','002','003','004','005','008','009','010','011','012','013','014','015','016','017','018',
                        '020','021','022','023','024','025','026','027','030','031','032','033','034','035','036','037',
                        '038','039','040','041','090','091','092','093','094','095','096','097','098','100','101','102',
                        '103','104','110','111','112','114','115','116','117','118','320','322','324','325','420','421',
                        '451','461','462','463','464','465','481','482','485','486','494','510','513','540','541','542',
                        '566','567','590','597','601','614','615','616','681','682','683','686','730']
infection_prefixes_4 = ['5695','5720','5721','5750','5990','7110','7907','9966','9985','9993']
infection_prefixes_5 = ['49121','56201','56203','56211','56213','56983']

diag['infection'] = diag['icd9_code'].apply(
    lambda x: 1 if (x[:3] in infection_prefixes_3 or x[:4] in infection_prefixes_4 or x[:5] in infection_prefixes_5) else 0
)

# Organ dysfunction / explicit sepsis
def organ_flags(code):
    code = str(code)
    organ = 0
    explicit = 0
    if code[:3] in ['458','293','570','584']: organ = 1
    if code[:4] in ['7855','3483','3481','2874','2875','2869','2866','5734']: organ = 1
    if code[:5] in ['99592','78552']: explicit = 1
    return pd.Series({'organ_dysfunction': organ, 'explicit_sepsis': explicit})

organ_df = diag.apply(lambda row: organ_flags(row['icd9_code']), axis=1)
diag = pd.concat([diag, organ_df], axis=1)

# Mechanical ventilation
proc['mech_vent'] = proc['icd9_code'].apply(lambda x: 1 if x in ['9670','9671','9672'] else 0)

# Aggregate per admission
infection_group = diag.groupby(['subject_id','hadm_id'])['infection'].max().reset_index()
organ_group = diag.groupby(['subject_id','hadm_id'])[['organ_dysfunction','explicit_sepsis']].max().reset_index()
vent_group = proc.groupby(['subject_id','hadm_id'])['mech_vent'].max().reset_index()

merged = infection_group.merge(organ_group, on=['subject_id','hadm_id'], how='outer')
merged = merged.merge(vent_group, on=['subject_id','hadm_id'], how='outer').fillna(0)

# Compute ANGUS_LABEL
merged['angus_label'] = merged.apply(
    lambda row: 1 if (row['explicit_sepsis']==1 or
                      (row['infection']==1 and row['organ_dysfunction']==1) or
                      (row['infection']==1 and row['mech_vent']==1)) else 0, axis=1)

print("✅ Angus labels computed:")
print(merged['angus_label'].value_counts())

# ======================================================
# STEP 4: Merge Angus label with ICU cohort
# ======================================================
cohort = cohort.merge(merged, on=['subject_id','hadm_id'], how='left').fillna(0)
cohort['angus_label'] = cohort['angus_label'].astype(int)

# Filter ICU stays ≥ 6 hours
cohort['intime'] = pd.to_datetime(cohort['intime'])
cohort['outtime'] = pd.to_datetime(cohort['outtime'])
cohort = cohort[cohort['outtime'] - cohort['intime'] >= pd.Timedelta(hours=6)]
print(f"✅ Valid ICU stays: {len(cohort)}")

# ======================================================
# STEP 5: Map measurements to ICU stays via time-overlap
# ======================================================
measurements['charttime'] = pd.to_datetime(measurements['charttime'])
measurements['measurement_name'] = measurements['measurement_name'].str.lower().str.strip()
measurements = measurements.dropna(subset=['measurement_value'])
measurements['icustay_id'] = np.nan

for subj_id, group in measurements.groupby('subject_id'):
    subj_cohort = cohort[cohort['subject_id']==subj_id]
    for i, row in group.iterrows():
        match = subj_cohort[(row['charttime'] >= subj_cohort['intime']) &
                            (row['charttime'] <= subj_cohort['outtime'])]
        if not match.empty:
            measurements.at[i, 'icustay_id'] = match['icustay_id'].iloc[0]

measurements = measurements.dropna(subset=['icustay_id'])
measurements['icustay_id'] = measurements['icustay_id'].astype(int)
measurements = measurements[['subject_id','icustay_id','charttime','measurement_name','measurement_value']]
print(f"✅ Measurements mapped to ICU stays: {len(measurements)}")

# ======================================================
# STEP 6: Pivot & hourly resample
# ======================================================
wide = measurements.pivot_table(index=['icustay_id','charttime'],
                                columns='measurement_name',
                                values='measurement_value',
                                aggfunc='mean').reset_index()

wide = wide.merge(cohort[['icustay_id','intime','outtime','angus_label']], on='icustay_id', how='left')

hourly = []
for icu_id, group in wide.groupby('icustay_id'):
    g = group.set_index('charttime').sort_index()
    g = g.resample('1H').mean().interpolate(limit_direction='both')
    g['icustay_id'] = icu_id
    g['intime'] = group['intime'].iloc[0]
    g['outtime'] = group['outtime'].iloc[0]
    g['angus_label'] = group['angus_label'].iloc[0]
    hourly.append(g.reset_index())

hourly = pd.concat(hourly, ignore_index=True)
print(f"✅ Hourly time series shape: {hourly.shape}")

# ======================================================
# STEP 7: Create non-overlapping 6-hour windows
# ======================================================
def make_6h_windows(df):
    episodes = []
    for icu_id, group in df.groupby('icustay_id'):
        label = group['angus_label'].iloc[0]  # Use admission-level Angus label
        intime = group['intime'].iloc[0]
        outtime = group['outtime'].iloc[0]
        times = pd.date_range(intime, outtime, freq='6H')
        for start in times[:-1]:
            end = start + pd.Timedelta(hours=6)
            window = group[(group['charttime'] >= start) & (group['charttime'] < end)]
            if not window.empty:
                stats = window.describe().T[['mean','min','max']].rename(
                    columns={'mean':'_mean','min':'_min','max':'_max'}
                )
                last = window.iloc[-1:].drop(columns=['icustay_id','charttime','intime','outtime','angus_label'])
                last.columns = [f"{c}_last" for c in last.columns]
                combined = stats.T.iloc[:,0].to_dict()
                combined.update(last.iloc[0].to_dict())
                combined['icustay_id'] = icu_id
                combined['start'] = start
                combined['end'] = end
                combined['angus_label'] = label
                episodes.append(combined)
    return pd.DataFrame(episodes)

episodes = make_6h_windows(hourly)
print(f"✅ 6-hour episodes created: {len(episodes)}")

# ======================================================
# STEP 8: Save final dataset
# ======================================================
episodes.to_csv("mimic_6h_episodes_angus.csv", index=False)
print("💾 Saved 6-hour episodes with Angus labels → mimic_6h_episodes_angus.csv")
# How many windows have sepsis
print(episodes['angus_label'].value_counts())
