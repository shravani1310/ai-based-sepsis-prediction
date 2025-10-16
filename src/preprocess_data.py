import pandas as pd

# Load the extracted admissions data
admissions_file = "data/extracted_admissions.csv"
admissions = pd.read_csv(admissions_file)

# Convert ADMITTIME and DISCHTIME to datetime format for all records
admissions['ADMITTIME'] = pd.to_datetime(admissions['ADMITTIME'])
admissions['DISCHTIME'] = pd.to_datetime(admissions['DISCHTIME'])

# Save the preprocessed data to a new CSV file
output_file = "data/preprocessed_admissions_all.csv"
admissions.to_csv(output_file, index=False)

print(f"Preprocessed data saved to {output_file}")