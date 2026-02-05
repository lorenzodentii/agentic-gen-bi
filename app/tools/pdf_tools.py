import pandas as pd
import os
import uuid
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from langchain.tools import tool

# Cartella per i file statici (assicurati che sia esposta dal tuo server web)
# Calcoliamo il percorso assoluto della root del progetto
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUTPUT_REL_DIR = "static/reports"
OUTPUT_DIR = os.path.join(BASE_DIR, OUTPUT_REL_DIR)
os.makedirs(OUTPUT_DIR, exist_ok=True)

@tool
def generate_pdf_report(pandas_code: str, title: str = "Report Dati") -> str:
    """
    Genera un PDF scaricabile eseguendo codice pandas.
    IMPORTANTE: Il codice deve importare il dataset necessario all'inizio.

    Args:
        pandas_code: Codice Python/Pandas che deve:
                     1. Importare il data manager necessario (es: from app.tools.csv_tools import logistics_data_manager)
                     2. Ottenere il dataframe (es: df = logistics_data_manager.get_df())
                     3. Assegnare il risultato finale (DataFrame) alla variabile 'data'
        title: Il titolo da dare al documento PDF.

    Returns:
        Un link HTML <a> al file generato.

    Esempio di codice:
        from app.tools.csv_tools import logistics_data_manager
        df = logistics_data_manager.get_df()
        data = df[df['Shipping_Status'] == 'Delivered']
    """
    local_vars = {"pd": pd}

    try:
        # Esegue il codice per ottenere i dati completi
        exec(pandas_code, {"__builtins__": __builtins__}, local_vars)

        if "data" not in local_vars or not isinstance(local_vars["data"], pd.DataFrame):
            return "Errore: Il codice pandas deve assegnare un DataFrame alla variabile 'data'."

        data_df = local_vars["data"]

        # Se il dataframe è vuoto
        if data_df.empty:
            return "Il report è vuoto (nessun dato trovato con i filtri correnti)."

        # Genera nome file univoco
        filename = f"report_{uuid.uuid4().hex[:8]}.pdf"
        filepath = os.path.join(OUTPUT_DIR, filename)

        # Setup PDF (Landscape se ci sono molte colonne)
        page_size = landscape(letter) if len(data_df.columns) > 5 else letter
        doc = SimpleDocTemplate(filepath, pagesize=page_size)
        elements = []
        styles = getSampleStyleSheet()

        # Titolo
        elements.append(Paragraph(title, styles['Title']))
        elements.append(Spacer(1, 12))

        # Preparazione dati tabella
        # Tronchiamo le stringhe troppo lunghe per evitare rotture del layout
        display_df = data_df.astype(str).apply(lambda x: x.str.slice(0, 50))

        table_data = [display_df.columns.tolist()] + display_df.values.tolist()

        # Stile Tabella
        t = Table(table_data)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
        ]))
        elements.append(t)

        doc.build(elements)

        # Costruiamo l'URL relativo per il web (usando sempre forward slash)
        # Usiamo /downloads/reports/ invece di /static/reports/ per forzare l'uso della nostra route Flask custom
        web_path = f"/downloads/reports/{filename}".replace("\\", "/")

        # Restituiamo un bottone HTML stilizzato
        return f'''
<div class="pdf-download-container" style="margin: 16px 0;">
    <a href="{web_path}" download target="_blank" style="
        display: inline-flex;
        align-items: center;
        gap: 10px;
        background-color: #f3f4f6;
        color: #1f2937;
        padding: 12px 20px;
        border-radius: 12px;
        text-decoration: none;
        font-weight: 600;
        border: 1px solid #e5e7eb;
        box-shadow: 0 1px 2px rgba(0,0,0,0.05);
        font-family: sans-serif;
    " onmouseover="this.style.backgroundColor='#e5e7eb'" onmouseout="this.style.backgroundColor='#f3f4f6'">
        <span style="font-size: 20px;">📄</span>
        <span style="font-size: 14px;">Scarica Report PDF ({len(data_df)} righe)</span>
    </a>
</div>
'''

    except Exception as e:
        return f"Errore nella generazione del PDF: {str(e)}"

