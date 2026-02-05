import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta


def generate_logistics_data(num_rows=200):
    # --- 1. CONFIGURAZIONE ---
    print(f"Generazione di {num_rows} record logistici...")

    # Nomi ESATTI dei clienti Default Salesforce (Case Sensitive)
    sf_accounts = [
        'Edge Communications',
        'Burlington Textiles Corp of America',
        'Grand Hotels & Resorts Ltd',
        'United Oil & Gas Corp.',
        'Express Logistics and Transport',
        'Pyramid Construction Inc.',
        'GenePoint',
        'Dickenson plc'
    ]

    # Configurazioni logistiche
    warehouses = ['Hamburg (DE)', 'Chicago (US)', 'Singapore (SG)', 'Milan (IT)', 'London (UK)']
    carriers = ['DHL Express', 'FedEx', 'Maersk Line', 'UPS']

    # Stati possibili della spedizione
    statuses = ['Delivered', 'Shipped', 'Processing', 'Held in Customs', 'Returned']

    # Date: Ultimi 6 mesi
    end_date = datetime.now()
    start_date = end_date - timedelta(days=180)

    data = []

    for _ in range(num_rows):
        # Scelta casuale del cliente
        customer = random.choice(sf_accounts)

        # --- LOGICA DI BUSINESS PER LA DEMO AI ---
        # Qui "trucco" i dati affinché l'AI trovi dei pattern interessanti

        # CASO 1: Pyramid Construction ha problemi doganali (Scenario "Bloccato in Dogana")
        if customer == 'Pyramid Construction Inc.':
            # 40% probabilità di blocco doganale
            status = np.random.choice(statuses, p=[0.1, 0.2, 0.1, 0.4, 0.2])
            warehouse = 'Hamburg (DE)'  # Spesso compra dall'Europa

        # CASO 2: United Oil è un cliente perfetto (Scenario "Efficienza")
        elif customer == 'United Oil & Gas Corp.':
            status = 'Delivered'
            warehouse = 'Chicago (US)'

        # CASO 3: GenePoint (Biotech) usa spedizioni delicate
        elif customer == 'GenePoint':
            status = np.random.choice(['Delivered', 'Processing'], p=[0.7, 0.3])
            warehouse = 'Singapore (SG)'

        # Default per gli altri
        else:
            status = np.random.choice(statuses, p=[0.5, 0.3, 0.1, 0.05, 0.05])
            warehouse = random.choice(warehouses)

        # Generazione Date
        random_days = random.randint(0, 180)
        order_date = start_date + timedelta(days=random_days)

        # La data di consegna stimata è 5-15 giorni dopo l'ordine
        delivery_days = random.randint(5, 15)
        est_delivery = order_date + timedelta(days=delivery_days)

        # Se è "Delivered", aggiungiamo la data reale di consegna
        actual_delivery = None
        if status == 'Delivered':
            # A volte in ritardo, a volte in anticipo
            variance = random.randint(-2, 5)
            actual_delivery = est_delivery + timedelta(days=variance)
            actual_delivery_str = actual_delivery.strftime('%Y-%m-%d')
        else:
            actual_delivery_str = ""  # Vuoto se non consegnato

        # ID Ordine simulato (es. ORD-2024-8392)
        order_id = f"ORD-{order_date.year}-{random.randint(1000, 9999)}"

        row = {
            'Order_ID': order_id,
            'Account_Name': customer,  # CHIAVE DI JOIN CON SALESFORCE
            'Order_Date': order_date.strftime('%Y-%m-%d'),
            'Shipping_Status': status,
            'Warehouse_Location': warehouse,
            'Carrier': random.choice(carriers),
            'Estimated_Delivery': est_delivery.strftime('%Y-%m-%d'),
            'Actual_Delivery_Date': actual_delivery_str,
            'Shipping_Cost': round(random.uniform(50.0, 500.0), 2)
        }

        data.append(row)

    # --- 3. CREAZIONE DATAFRAME ---
    df = pd.DataFrame(data)

    # Ordina per data ordine decrescente (più recenti prima)
    df = df.sort_values('Order_Date', ascending=False)

    # Salva CSV
    filename = 'logistics_data_sf_linked.csv'
    df.to_csv(filename, index=False)

    print(f"✅ Fatto! File generato: {filename}")
    print(f"   Record generati: {len(df)}")
    print("-" * 30)
    print("Anteprima Dati:")
    print(df[['Account_Name', 'Shipping_Status', 'Warehouse_Location']].head(10))


if __name__ == "__main__":
    generate_logistics_data()