import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import os
import time
from langchain.tools import tool
from app.tools.csv_tools import data_manager

# Directory per salvare i grafici
CHARTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'charts')
if not os.path.exists(CHARTS_DIR):
    os.makedirs(CHARTS_DIR)

@tool
def generate_sales_chart(python_code: str, chart_type: str, title: str, x_label: str = None, y_label: str = None):
    """
    Genera un grafico basato sui dati di vendita e restituisce un tag HTML <img>.

    Args:
        python_code: Codice Python per preparare i dati. Deve assegnare il risultato (DataFrame o Series) alla variabile 'data'.
                     Esempio: "data = df.groupby('Regione')['S-P1'].sum()"
        chart_type: Tipo di grafico ('bar', 'line', 'pie', 'scatter').
        title: Titolo del grafico.
        x_label: Etichetta asse X (opzionale).
        y_label: Etichetta asse Y (opzionale).
    """
    print(f"\n[TOOL LOG] Generating chart: {title} ({chart_type})")
    df = data_manager.get_df()
    local_vars = {'df': df, 'pd': pd, 'data': None}

    try:
        # Esegui il codice per ottenere i dati
        exec(python_code, {}, local_vars)
        data = local_vars.get('data')

        # Fallback: se 'data' non esiste, controlla se è stato usato 'result'
        if data is None:
            data = local_vars.get('result')

        if data is None:
            return "Errore: Il codice Python non ha prodotto una variabile 'data' (o 'result')."

        if isinstance(data, (pd.Series, pd.DataFrame)) and data.empty:
             return "Errore: I dati per il grafico sono vuoti."

        # FIX: Converti PeriodIndex in stringhe per evitare errori di plotting con Seaborn/Matplotlib
        # Questo risolve l'errore "Invalid object type at position 0" quando si usa dt.to_period('M')
        if hasattr(data, 'index') and (isinstance(data.index, pd.PeriodIndex) or pd.api.types.is_period_dtype(data.index)):
            data.index = data.index.astype(str)

        # Configura lo stile
        sns.set_theme(style="whitegrid")
        plt.figure(figsize=(10, 6))

        # Genera il grafico
        if chart_type == 'bar':
            if isinstance(data, pd.Series):
                sns.barplot(x=data.index, y=data.values)
            else:
                # Se è un DataFrame, prova a usare le prime due colonne o indovina
                sns.barplot(data=data)
        elif chart_type == 'line':
            if isinstance(data, pd.Series):
                sns.lineplot(x=data.index, y=data.values)
            else:
                sns.lineplot(data=data)
        elif chart_type == 'pie':
            if isinstance(data, pd.Series):
                plt.pie(data.values, labels=data.index, autopct='%1.1f%%')
            else:
                return "Errore: Per i grafici a torta, 'data' deve essere una Series."
        elif chart_type == 'scatter':
             if isinstance(data, pd.DataFrame) and data.shape[1] >= 2:
                sns.scatterplot(x=data.iloc[:, 0], y=data.iloc[:, 1])
             else:
                 return "Errore: Scatter plot richiede un DataFrame con almeno 2 colonne."
        else:
            return f"Errore: Tipo di grafico '{chart_type}' non supportato."

        plt.title(title)
        if x_label:
            plt.xlabel(x_label)
        if y_label:
            plt.ylabel(y_label)

        # Ruota le etichette dell'asse x se necessario
        plt.xticks(rotation=45)
        plt.tight_layout()

        # Salva il grafico
        timestamp = int(time.time())
        filename = f"chart_{timestamp}.png"
        filepath = os.path.join(CHARTS_DIR, filename)
        plt.savefig(filepath)
        plt.close()

        print(f"[TOOL LOG] Chart saved to: {filepath}")

        # Restituisci il tag HTML
        # Aggiungiamo un timestamp alla query string per evitare caching
        img_tag = f'<img src="/charts/{filename}?t={timestamp}" alt="{title}" class="chart-image" />'
        return f"Grafico generato correttamente. DEVI includere questo tag HTML nella tua risposta finale per mostrarlo all'utente: {img_tag}"

    except Exception as e:
        print(f"[TOOL LOG] Error generating chart: {e}")
        return f"Errore nella generazione del grafico: {e}"

