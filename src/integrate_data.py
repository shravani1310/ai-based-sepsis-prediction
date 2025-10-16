import pandas as pd

# Load the preprocessed admissions data
admissions_file = "data/preprocessed_admissions_all.csv"
admissions = pd.read_csv(admissions_file)

# Load the patients data
patients_file = "data/extracted_patients.csv"
patients = pd.read_csv(patients_file)

# Load the ICUSTAYS data
icustays_file = "data/extracted_icustays.csv"
icustays = pd.read_csv(icustays_file)

# Merge admissions with patients on SUBJECT_ID
admissions_patients = pd.merge(admissions, patients, on="SUBJECT_ID", how="inner")

# Merge the result with ICUSTAYS on SUBJECT_ID and HADM_ID
integrated_data = pd.merge(admissions_patients, icustays, on=["SUBJECT_ID", "HADM_ID"], how="inner")

# Filter rows where ICU stay times align with admission times
integrated_data = integrated_data[(integrated_data['ADMITTIME'] <= integrated_data['INTIME']) &
                                   (integrated_data['DISCHTIME'] >= integrated_data['OUTTIME'])]

# Drop unnecessary columns (if any) and handle null values
integrated_data = integrated_data.dropna()

# Save the integrated data to a new CSV file
output_file = "data/integrated_patients_admissions_icustays.csv"
integrated_data.to_csv(output_file, index=False)

print(f"Integrated data saved to {output_file}")