import sqlite3
from langchain.tools import tool
import os
import json

# Percorso del database SQLite
DATASET_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'Dataset')
DB_PATH = os.path.join(DATASET_DIR, 'business_data.db')


class DatabaseManager:
    """Manager per gestire connessioni al database SQLite"""
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabaseManager, cls).__new__(cls)
            cls._instance.db_path = DB_PATH
            cls._instance._verify_db()
        return cls._instance
    
    def _verify_db(self):
        """Verifica che il database esista"""
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(
                f"Database non trovato: {self.db_path}. "
                "Esegui 'python Dataset/init_database.py' per crearlo."
            )
        print(f"Database connesso: {self.db_path}")
    
    def get_connection(self):
        """Ritorna una nuova connessione al database"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Per accedere alle colonne per nome
        return conn
    
    def execute_query(self, query: str, params: tuple = None):
        """Esegue una query e ritorna i risultati"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            # Se è una SELECT, ritorna i risultati
            if query.strip().upper().startswith('SELECT'):
                columns = [description[0] for description in cursor.description]
                rows = cursor.fetchall()
                return columns, [dict(row) for row in rows]
            else:
                conn.commit()
                return None, None
        finally:
            conn.close()


# Inizializza il manager del database
db_manager = DatabaseManager()


def create_dataset_tools(table_name: str, dataset_name: str):
    """
    Crea un set di tool specifici per una tabella del database.

    Args:
        table_name: Nome della tabella nel database SQLite
        dataset_name: Nome identificativo del dataset (per logging)

    Returns:
        Tuple di 4 tool (get_schema, get_unique, get_sample, execute_query)
    """

    @tool
    def get_dataset_schema():
        """
        Restituisce lo schema del dataset, inclusi i nomi delle colonne e i tipi di dati.
        Utile per capire come è strutturato il dataset prima di eseguire query.
        """
        print(f"\n[TOOL LOG] Fetching {dataset_name} schema...")
        try:
            conn = db_manager.get_connection()
            cursor = conn.cursor()
            
            # Ottieni info sulle colonne
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            
            # Conta le righe
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            row_count = cursor.fetchone()[0]
            
            conn.close()
            
            buffer = []
            buffer.append(f"Colonne del dataset {dataset_name} (tabella: {table_name}):")
            for col in columns:
                col_name = col[1]
                col_type = col[2]
                buffer.append(f"- {col_name} ({col_type})")
            
            buffer.append(f"\nNumero totale di righe: {row_count}")
            print(f"[TOOL LOG] Schema fetched. Rows: {row_count}, Columns: {len(columns)}\n")
            return "\n".join(buffer)
        except Exception as e:
            print(f"[TOOL LOG] Error: {e}\n")
            return f"Errore nel recupero dello schema: {e}"

    @tool
    def get_unique_values(column_name: str):
        """
        Restituisce i valori unici per una specifica colonna categorica nel dataset.
        Non usare per colonne numeriche o date.
        """
        print(f"\n[TOOL LOG] Fetching unique values for column: {column_name} in {dataset_name}")
        try:
            conn = db_manager.get_connection()
            cursor = conn.cursor()
            
            # Verifica che la colonna esista
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = [col[1] for col in cursor.fetchall()]
            
            if column_name not in columns:
                conn.close()
                print(f"[TOOL LOG] Error: Column '{column_name}' not found.\n")
                return f"Errore: La colonna '{column_name}' non esiste nel dataset."
            
            cursor.execute(f"SELECT DISTINCT {column_name} FROM {table_name}")
            unique_vals = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            print(f"[TOOL LOG] Found {len(unique_vals)} unique values.\n")
            return f"Valori unici per '{column_name}': {unique_vals}"
        except Exception as e:
            print(f"[TOOL LOG] Error: {e}\n")
            return f"Errore nel recupero dei valori unici: {e}"

    @tool
    def get_sample_data(n_rows: int = 5):
        """
        Restituisce un campione di righe dal dataset per ispezionare i dati.
        """
        print(f"\n[TOOL LOG] Fetching sample data ({n_rows} rows) from {dataset_name}...")
        try:
            conn = db_manager.get_connection()
            cursor = conn.cursor()
            
            cursor.execute(f"SELECT * FROM {table_name} LIMIT ?", (n_rows,))
            rows = cursor.fetchall()
            
            # Ottieni nomi colonne
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = [col[1] for col in cursor.fetchall()]
            
            conn.close()
            
            # Formatta come tabella markdown
            if not rows:
                return "Nessun dato trovato."
            
            # Header
            result = "| " + " | ".join(columns) + " |\n"
            result += "| " + " | ".join(["---"] * len(columns)) + " |\n"
            
            # Righe
            for row in rows:
                result += "| " + " | ".join(str(v) if v is not None else "" for v in row) + " |\n"
            
            print("[TOOL LOG] Sample data fetched.\n")
            return result
        except Exception as e:
            print(f"[TOOL LOG] Error: {e}\n")
            return f"Errore nel recupero dei dati di esempio: {e}"

    @tool
    def execute_sql_query(sql_query: str):
        """
        Esegue una query SQL sulla tabella del dataset.
        La query deve essere una SELECT valida.
        
        Usa get_dataset_schema per scoprire il nome della tabella e le colonne disponibili.
        
        Esempi di query:
        - "SELECT SUM(Total_Amount) as totale FROM <tabella> WHERE Region = 'Nord Italia'"
        - "SELECT Customer, COUNT(*) as ordini FROM <tabella> GROUP BY Customer"
        - "SELECT * FROM <tabella> WHERE Year = 2024 LIMIT 10"

        Per filtri su date, le date sono in formato 'YYYY-MM-DD' (testo).
        Usa: WHERE Date >= '2024-01-01' AND Date <= '2024-03-31'
        
        Per estrarre trimestri, usa:
        - Q1: WHERE strftime('%m', Date) IN ('01','02','03')
        - Q2: WHERE strftime('%m', Date) IN ('04','05','06')
        - Q3: WHERE strftime('%m', Date) IN ('07','08','09')
        - Q4: WHERE strftime('%m', Date) IN ('10','11','12')

        ATTENZIONE: Scrivi solo la query SQL, niente markdown o commenti.
        """
        print(f"\n[TOOL LOG] Executing SQL Query on {dataset_name} (table: {table_name}):\n{sql_query}")
        try:
            conn = db_manager.get_connection()
            cursor = conn.cursor()
            
            cursor.execute(sql_query)
            
            # Ottieni risultati
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()
            
            conn.close()
            
            # Formatta risultato
            if len(rows) == 0:
                result = "Nessun risultato trovato."
            elif len(rows) == 1 and len(columns) == 1:
                # Singolo valore
                result = rows[0][0]
            elif len(rows) == 1:
                # Singola riga, mostra come dizionario
                result = dict(zip(columns, rows[0]))
            else:
                # Multiple righe, mostra come lista di dizionari
                result = [dict(zip(columns, row)) for row in rows]
            
            print(f"[TOOL LOG] Result: {result}\n")
            return f"Risultato: {result}"
        except Exception as e:
            print(f"[TOOL LOG] Error: {e}\n")
            return f"Errore nell'esecuzione della query: {e}"

    return get_dataset_schema, get_unique_values, get_sample_data, execute_sql_query


# Crea i tool per logistics dataset (tabella: logistics)
logistics_tools = create_dataset_tools("logistics", "logistics")
get_logistics_schema, get_logistics_unique_values, get_logistics_sample, execute_logistics_query = logistics_tools

# Crea i tool per historical sales dataset (tabella: historical_sales)
historical_sales_tools = create_dataset_tools("historical_sales", "historical_sales")
get_historical_sales_schema, get_historical_sales_unique_values, get_historical_sales_sample, execute_historical_sales_query = historical_sales_tools

# Mantieni i tool originali per retrocompatibilità (puntano al logistics)
get_dataset_schema = get_logistics_schema
get_unique_values = get_logistics_unique_values
get_sample_data = get_logistics_sample
execute_pandas_query = execute_logistics_query  # Alias per retrocompatibilità



