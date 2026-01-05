"""
Script di test per verificare la generazione del PDF
"""
import os
import sys

# Aggiungi la root del progetto al path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)

from app.tools.pdf_tools import generate_pdf_report

# Test 1: Genera un report semplice con tutti i dati
print("Test 1: Generazione report completo...")
pandas_code = """
data = df.head(20)  # Prendiamo le prime 20 righe come test
"""
result = generate_pdf_report(pandas_code, title="Report di Test - Prime 20 Vendite")
print(result)
print("\n" + "="*80 + "\n")

# Test 2: Genera un report filtrato per cliente
print("Test 2: Generazione report filtrato...")
pandas_code2 = """
filtered = df[df['Cliente'].str.contains('Global', case=False, na=False)]
data = filtered[['Data', 'Cliente', 'Regione', 'Prodotto', 'Q_Quantità', 'S_Spesa']]
"""
result2 = generate_pdf_report(pandas_code2, title="Report Vendite - Cliente Global")
print(result2)
print("\n" + "="*80 + "\n")

print("✅ Test completato! Se vedi i tag HTML sopra, la generazione funziona correttamente.")
print("I file PDF dovrebbero essere stati creati nella cartella 'static/reports/'")

