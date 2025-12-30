import pandas as pd
from langchain.tools import tool
import os

# Percorso del dataset
DATASET_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'Dataset', 'rec_corp_extended.csv')

class SalesDataManager:
    _instance = None
    df = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SalesDataManager, cls).__new__(cls)
            cls._instance._load_data()
        return cls._instance

    def _load_data(self):
        try:
            print(f"Caricamento dataset da: {DATASET_PATH}")
            self.df = pd.read_csv(DATASET_PATH)
            # Convertiamo la data per facilitare le operazioni
            if 'Date' in self.df.columns:
                self.df['Date'] = pd.to_datetime(self.df['Date'], format='%d-%m-%Y', errors='coerce')
            print("Dataset caricato con successo.")
        except Exception as e:
            print(f"Errore nel caricamento del dataset: {e}")
            self.df = pd.DataFrame()

    def get_df(self):
        return self.df

# Inizializza il manager
data_manager = SalesDataManager()

@tool
def get_dataset_schema():
    """
    Restituisce lo schema del dataset, inclusi i nomi delle colonne e i tipi di dati.
    Utile per capire come è strutturato il dataset prima di eseguire query.
    """
    print("\n[TOOL LOG] Fetching dataset schema...")
    df = data_manager.get_df()
    if df.empty:
        return "Il dataset è vuoto o non è stato caricato correttamente."

    buffer = []
    buffer.append("Colonne del dataset:")
    for col in df.columns:
        buffer.append(f"- {col} ({df[col].dtype})")

    buffer.append(f"\nNumero totale di righe: {len(df)}")
    print(f"[TOOL LOG] Schema fetched. Rows: {len(df)}, Columns: {len(df.columns)}\n")
    return "\n".join(buffer)

@tool
def get_unique_values(column_name: str):
    """
    Restituisce i valori unici per una specifica colonna categorica (es. 'Regione', 'Cliente').
    Non usare per colonne numeriche o date.
    """
    print(f"\n[TOOL LOG] Fetching unique values for column: {column_name}")
    df = data_manager.get_df()
    if column_name not in df.columns:
        print(f"[TOOL LOG] Error: Column '{column_name}' not found.\n")
        return f"Errore: La colonna '{column_name}' non esiste nel dataset."

    unique_vals = df[column_name].unique().tolist()
    print(f"[TOOL LOG] Found {len(unique_vals)} unique values.\n")
    return f"Valori unici per '{column_name}': {unique_vals}"

@tool
def get_sample_data(n_rows: int = 5):
    """
    Restituisce un campione di righe dal dataset per ispezionare i dati.
    """
    print(f"\n[TOOL LOG] Fetching sample data ({n_rows} rows)...")
    df = data_manager.get_df()
    print("[TOOL LOG] Sample data fetched.\n")
    return df.head(n_rows).to_markdown()

@tool
def execute_pandas_query(python_code: str):
    """
    Esegue codice Python/Pandas arbitrario sul dataframe 'df'.
    Il codice deve assumere che esista una variabile 'df' che è il pandas DataFrame.
    Il codice deve restituire il risultato (es. non usare print, ma l'ultima espressione viene valutata,
    oppure assegnare il risultato a una variabile 'result').

    Esempio di codice:
    "result = df[df['Regione'] == 'Nord Italia']['S-P1'].sum()"

    ATTENZIONE: Scrivi solo il codice, niente markdown o commenti.
    """
    print(f"\n[TOOL LOG] Executing Pandas Query:\n{python_code}")
    df = data_manager.get_df()
    local_vars = {'df': df, 'pd': pd, 'result': None}

    try:
        # Eseguiamo il codice in un ambiente controllato
        exec(python_code, {}, local_vars)
        result = local_vars.get('result')
        print(f"[TOOL LOG] Result: {result}\n")
        return f"Risultato: {result}"
    except Exception as e:
        print(f"[TOOL LOG] Error: {e}\n")
        return f"Errore nell'esecuzione della query: {e}"

