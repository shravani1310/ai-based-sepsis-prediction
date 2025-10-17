import pandas as pd

# Load the dataset
df = pd.read_csv("integrated_patients_admissions_icustays.csv", parse_dates=['intime', 'outtime'])

# Filter ICU stays where outtime - intime >= 6 hours
df = df[df['outtime'] - df['intime'] >= pd.Timedelta(hours=6)]

# Save the filtered dataset
df.to_csv("filtered_icustays.csv", index=False)

print("Filtered cohort saved to 'filtered_icustays.csv'")