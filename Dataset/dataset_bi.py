import pandas as pd
import random
import numpy as np
from datetime import datetime, timedelta


def generate_sales_history_final(num_rows=3000):
    print("Generazione storico vendite (BI Data) - FIX FORMATO DATE...")

    # Clienti Salesforce
    customers = [
        'Edge Communications', 'Burlington Textiles Corp of America',
        'Grand Hotels & Resorts Ltd', 'United Oil & Gas Corp.',
        'Pyramid Construction Inc.', 'GenePoint',
        'Express Logistics and Transport', 'Dickenson plc'
    ]

    sales_reps = ['Mario Rossi', 'Luca Bianchi', 'Giulia Verdi', 'Elena Neri']

    products = {
        'GenWatt Diesel 1000kW': {'cat': 'Energy', 'price': 25000},
        'GenWatt Gasoline 2000kW': {'cat': 'Energy', 'price': 35000},
        'SLA: Silver': {'cat': 'Service', 'price': 5000},
        'SLA: Platinum': {'cat': 'Service', 'price': 12000},
        'Installation': {'cat': 'Service', 'price': 2500},
        'Spare Parts Kit': {'cat': 'Parts', 'price': 800}
    }

    regions = ['Nord Italia', 'Centro Italia', 'Sud Italia', 'Estero']

    data = []
    # Copriamo sicuramente il 2023, 2024 e tutto il 2025
    start_date = datetime(2023, 1, 1)
    end_date = datetime(2025, 12, 31)
    delta_days = (end_date - start_date).days

    for _ in range(num_rows):
        # Data random
        random_days = random.randint(0, delta_days)
        date = start_date + timedelta(days=random_days)

        prod_name = random.choice(list(products.keys()))
        prod_info = products[prod_name]
        qty = np.random.poisson(2) + 1
        amount = qty * prod_info['price'] * random.uniform(0.9, 1.0)

        row = {
            # FORMATO ISO STANDARD YYYY-MM-DD (IL MIGLIORE PER PANDAS)
            'Date': date.strftime('%Y-%m-%d'),
            'Year': date.year,
            'Customer': random.choice(customers),
            'Product': prod_name,
            'Category': prod_info['cat'],
            'Quantity': qty,
            'Total_Amount': round(amount, 2),
            'Region': random.choice(regions),
            'Sales_Rep': random.choice(sales_reps)
        }
        data.append(row)

    df = pd.DataFrame(data)
    # Salvataggio standard
    df.to_csv('historical_sales.csv', index=False)
    print("✅ historical_sales.csv rigenerato correttamente (YYYY-MM-DD).")


if __name__ == "__main__":
    generate_sales_history_final()