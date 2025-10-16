import pandas as pd
from sqlalchemy import create_engine

# Database connection URL
DATABASE_URL = "postgresql://localhost/mimic"
engine = create_engine(DATABASE_URL)

def extract_table_to_csv(query, output_file):
    """Extract data from a SQL query and save it to a CSV file."""
    df = pd.read_sql(query, engine)
    df.to_csv(output_file, index=False)

# Queries to extract relevant data
queries = {
    "patients": """
        SELECT "SUBJECT_ID", "GENDER", "DOB"
        FROM patients;
    """,
    "admissions": """
        SELECT "HADM_ID", "SUBJECT_ID", "ADMITTIME", "DISCHTIME", "DIAGNOSIS"
        FROM admissions;
    """,
    "icustays": """
        SELECT "ICUSTAY_ID", "SUBJECT_ID", "HADM_ID", "INTIME", "OUTTIME"
        FROM icustays;
    """,
    "d_items": """
        SELECT "ITEMID", "LABEL"
        FROM d_items;
    """,
    "d_labitems": """
        SELECT "ITEMID", "LABEL"
        FROM d_labitems;
    """
}

# Output file paths
output_files = {
    "patients": "data/extracted_patients.csv",
    "admissions": "data/extracted_admissions.csv",
    "icustays": "data/extracted_icustays.csv",
    "d_items": "data/extracted_d_items.csv",
    "d_labitems": "data/extracted_d_labitems.csv"
}

# Extract and save each table
for table, query in queries.items():
    print(f"Extracting {table}...")
    extract_table_to_csv(query, output_files[table])
    print(f"Saved {table} to {output_files[table]}.")