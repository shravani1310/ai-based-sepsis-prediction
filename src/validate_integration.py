import pandas as pd

# Load the integrated dataset
integrated_file = "data/integrated_patients_admissions_icustays.csv"
integrated_data = pd.read_csv(integrated_file)

# Check time alignment
misaligned_rows = integrated_data[(integrated_data['ADMITTIME'] > integrated_data['INTIME']) |
                                   (integrated_data['DISCHTIME'] < integrated_data['OUTTIME'])]

# Check for missing values
missing_values = integrated_data.isnull().sum()

# Print validation results
if misaligned_rows.empty:
    print("All rows are correctly aligned in terms of time.")
else:
    print(f"Found {len(misaligned_rows)} rows with time misalignment.")

print("\nMissing values per column:")
print(missing_values)

# Save misaligned rows for review (if any)
if not misaligned_rows.empty:
    misaligned_file = "data/misaligned_rows.csv"
    misaligned_rows.to_csv(misaligned_file, index=False)
    print(f"Misaligned rows saved to {misaligned_file}")