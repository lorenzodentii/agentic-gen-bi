"""
Script per inizializzare il database SQLite e migrare i dati dai CSV.
Eseguire una volta per creare il database.
"""
import sqlite3
import pandas as pd
import os

# Percorsi
DATASET_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(DATASET_DIR, 'business_data.db')
LOGISTICS_CSV = os.path.join(DATASET_DIR, 'logistics_data_sf_linked.csv')
HISTORICAL_SALES_CSV = os.path.join(DATASET_DIR, 'historical_sales.csv')


def init_database():
    """Inizializza il database SQLite e migra i dati dai CSV."""
    
    # Rimuovi il database esistente se presente
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"Database esistente rimosso: {DB_PATH}")
    
    # Crea connessione
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    print("Creazione tabelle...")
    
    # =====================
    # TABELLA LOGISTICS
    # =====================
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS logistics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            Order_ID TEXT,
            Account_Name TEXT,
            Order_Date TEXT,
            Shipping_Status TEXT,
            Warehouse_Location TEXT,
            Carrier TEXT,
            Estimated_Delivery TEXT,
            Actual_Delivery_Date TEXT,
            Shipping_Cost REAL
        )
    ''')
    
    # =====================
    # TABELLA HISTORICAL SALES
    # =====================
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS historical_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            Date TEXT,
            Year INTEGER,
            Customer TEXT,
            Product TEXT,
            Category TEXT,
            Quantity INTEGER,
            Total_Amount REAL,
            Region TEXT,
            Sales_Rep TEXT
        )
    ''')
    
    conn.commit()
    print("Tabelle create con successo.")
    
    # =====================
    # MIGRAZIONE DATI LOGISTICS
    # =====================
    print(f"\nMigrazione dati da: {LOGISTICS_CSV}")
    df_logistics = pd.read_csv(LOGISTICS_CSV)
    
    # Inserisci i dati
    for _, row in df_logistics.iterrows():
        cursor.execute('''
            INSERT INTO logistics (
                Order_ID, Account_Name, Order_Date, Shipping_Status,
                Warehouse_Location, Carrier, Estimated_Delivery,
                Actual_Delivery_Date, Shipping_Cost
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            row['Order_ID'],
            row['Account_Name'],
            row['Order_Date'],
            row['Shipping_Status'],
            row['Warehouse_Location'],
            row['Carrier'],
            row['Estimated_Delivery'],
            row.get('Actual_Delivery_Date', None) if pd.notna(row.get('Actual_Delivery_Date')) else None,
            row['Shipping_Cost']
        ))
    
    conn.commit()
    print(f"✅ Migrati {len(df_logistics)} record in tabella 'logistics'")
    
    # =====================
    # MIGRAZIONE DATI HISTORICAL SALES
    # =====================
    print(f"\nMigrazione dati da: {HISTORICAL_SALES_CSV}")
    df_sales = pd.read_csv(HISTORICAL_SALES_CSV)
    
    for _, row in df_sales.iterrows():
        cursor.execute('''
            INSERT INTO historical_sales (
                Date, Year, Customer, Product, Category,
                Quantity, Total_Amount, Region, Sales_Rep
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            row['Date'],
            row['Year'],
            row['Customer'],
            row['Product'],
            row['Category'],
            row['Quantity'],
            row['Total_Amount'],
            row['Region'],
            row['Sales_Rep']
        ))
    
    conn.commit()
    print(f"✅ Migrati {len(df_sales)} record in tabella 'historical_sales'")
    
    # =====================
    # CREAZIONE INDICI
    # =====================
    print("\nCreazione indici per ottimizzare le query...")
    
    # Indici per logistics
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_logistics_account ON logistics(Account_Name)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_logistics_status ON logistics(Shipping_Status)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_logistics_order_date ON logistics(Order_Date)')
    
    # Indici per historical_sales
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sales_customer ON historical_sales(Customer)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sales_date ON historical_sales(Date)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sales_year ON historical_sales(Year)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sales_region ON historical_sales(Region)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sales_rep ON historical_sales(Sales_Rep)')
    
    conn.commit()
    print("✅ Indici creati con successo")
    
    # =====================
    # VERIFICA
    # =====================
    print("\n--- VERIFICA MIGRAZIONE ---")
    
    cursor.execute("SELECT COUNT(*) FROM logistics")
    logistics_count = cursor.fetchone()[0]
    print(f"Record in 'logistics': {logistics_count}")
    
    cursor.execute("SELECT COUNT(*) FROM historical_sales")
    sales_count = cursor.fetchone()[0]
    print(f"Record in 'historical_sales': {sales_count}")
    
    # Mostra schema
    print("\n--- SCHEMA TABELLE ---")
    cursor.execute("PRAGMA table_info(logistics)")
    print("\nLogistics:")
    for col in cursor.fetchall():
        print(f"  - {col[1]} ({col[2]})")
    
    cursor.execute("PRAGMA table_info(historical_sales)")
    print("\nHistorical Sales:")
    for col in cursor.fetchall():
        print(f"  - {col[1]} ({col[2]})")
    
    conn.close()
    print(f"\n✅ Database creato con successo: {DB_PATH}")


if __name__ == "__main__":
    init_database()
