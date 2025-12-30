import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta


def generate_rec_corp_data(num_rows=1500):
    # --- 1. CONFIGURAZIONE ---
    print(f"Generazione di {num_rows} righe di dati...")

    # Prodotti e Prezzi Base (simulati per coerenza tra Q e S)
    products = {
        'P1': {'price': 5.0, 'volatility': 0.2},
        'P2': {'price': 15.0, 'volatility': 0.15},
        'P3': {'price': 45.0, 'volatility': 0.3},  # Prodotto premium
        'P4': {'price': 8.5, 'volatility': 0.1}
    }

    # Dimensioni "Agentiche" (per abilitare le domande del PDF)
    regions = ['Nord Italia', 'Centro Italia', 'Sud Italia', 'Isole', 'Estero']

    customers = [
        'Tech Solutions SRL', 'Mario Rossi & Co.', 'Global Services SpA',
        'Innovate PMI', 'Alpha Trade', 'Beta Logistics',
        'Omega Retail', 'Green Energy Corp', 'Studio Legale Bianchi', 'Farmacia Centrale'
    ]

    # Date: Ultimi 2 anni per avere storico e trend
    end_date = datetime.now()
    start_date = end_date - timedelta(days=730)

    # --- 2. GENERAZIONE DATI ---
    data = []

    for _ in range(num_rows):
        # Data casuale
        random_days = random.randint(0, 730)
        date = start_date + timedelta(days=random_days)

        # Scegli dimensioni
        region = random.choice(regions)
        customer = random.choice(customers)

        # Logica di business simulata (es. il Nord compra più P3)
        boost = 1.0
        if region == 'Nord Italia': boost = 1.2
        if customer == 'Global Services SpA': boost = 1.5

        row = {
            'Date': date.strftime('%d-%m-%Y'),
            'Regione': region,
            'Cliente': customer
        }

        # Genera Quantità (Q) e Fatturato (S) per ogni prodotto
        for p_name, p_info in products.items():
            # Quantità casuale ma realistica (tra 0 e 100 unità)
            qty = int(np.random.poisson(20) * boost * (1 + np.random.normal(0, p_info['volatility'])))
            qty = max(0, qty)  # No quantità negative

            # Fatturato = Quantità * Prezzo * (variazione casuale es. sconto)
            sales = qty * p_info['price'] * random.uniform(0.9, 1.1)

            row[f'Q-{p_name}'] = qty
            row[f'S-{p_name}'] = round(sales, 2)

        data.append(row)

    # --- 3. CREAZIONE DATAFRAME ---
    df = pd.DataFrame(data)

    # Ordina per data
    df['Date_obj'] = pd.to_datetime(df['Date'], format='%d-%m-%Y')
    df = df.sort_values('Date_obj').drop('Date_obj', axis=1)

    # Salva CSV
    filename = 'rec_corp_extended.csv'
    df.to_csv(filename, index=False)
    print(f"✅ Fatto! File salvato come: {filename}")
    print(df.head())


if __name__ == "__main__":
    generate_rec_corp_data()