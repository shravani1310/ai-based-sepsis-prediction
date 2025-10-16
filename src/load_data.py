import gzip
import pandas as pd
from sqlalchemy import create_engine

# Database connection URL
DATABASE_URL = "postgresql://localhost/mimic"
engine = create_engine(DATABASE_URL)

def load_csv_to_postgres(file_path, table_name):
    """Load a CSV file into a PostgreSQL table."""
    with gzip.open(file_path, 'rt') as f:
        df = pd.read_csv(f)
        df.to_sql(table_name, engine, if_exists='replace', index=False)

# File paths and table names
files_to_load = {
    'data/PATIENTS.csv.gz': 'patients',
    'data/ADMISSIONS.csv.gz': 'admissions',
    'data/ICUSTAYS.csv.gz': 'icustays',
    'data/D_ITEMS.csv.gz': 'd_items',
    'data/D_LABITEMS.csv.gz': 'd_labitems'
}

# Load each file into the database
for file_path, table_name in files_to_load.items():
    print(f"Loading {file_path} into {table_name}...")
    load_csv_to_postgres(file_path, table_name)
    print(f"Finished loading {table_name}.")