"""
Historical Sales Agent - Specializzato nell'analisi del dataset CSV locale di vendite storiche.
"""
import os
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langgraph.checkpoint.memory import MemorySaver
from app.tools.csv_tools import (
    get_historical_sales_schema,
    get_historical_sales_unique_values,
    get_historical_sales_sample,
    execute_historical_sales_query
)


def create_historical_sales_agent():
    """
    Crea un agente specializzato nell'analisi del dataset CSV storico di vendite.

    Returns:
        Agent LangGraph configurato con tool CSV per historical_sales
    """
    # Verifica chiave API
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY non trovata nelle variabili d'ambiente.")

    llm = ChatOpenAI(model="gpt-5-mini", temperature=0)

    # Tool per dataset historical sales
    tools = [
        get_historical_sales_schema,
        get_historical_sales_unique_values,
        get_historical_sales_sample,
        execute_historical_sales_query
    ]

    current_date = datetime.now().strftime("%d/%m/%Y")

    system_prompt = f"""Sei il Sales Business Intelligence Analyst.
    Il tuo compito è analizzare la tabella 'historical_sales' nel database SQLite per trovare trend, performance e statistiche di vendita.

    Oggi è il {current_date}.

    COLONNE DISPONIBILI (tabella: historical_sales):
    - id: ID record (INTEGER, chiave primaria)
    - Date: Data vendita (TEXT, formato 'YYYY-MM-DD')
    - Year: Anno (INTEGER)
    - Customer: Nome Cliente (TEXT, match con Salesforce)
    - Product: Nome prodotto (TEXT)
    - Category: Categoria prodotto (TEXT)
    - Quantity: Quantità venduta (INTEGER)
    - Total_Amount: Valore in Euro (REAL)
    - Region: Area geografica (TEXT)
    - Sales_Rep: Nome del commerciale (TEXT)

    ISTRUZIONI TECNICHE SQL (CRITICO PER DATE E TRIMESTRI):
    1. **FILTRI TRIMESTRALI (Q1-Q4)**: Usa strftime('%m', Date) per estrarre il mese.
       - Q1: WHERE strftime('%m', Date) IN ('01','02','03')
       - Q2: WHERE strftime('%m', Date) IN ('04','05','06')
       - Q3: WHERE strftime('%m', Date) IN ('07','08','09')
       - Q4: WHERE strftime('%m', Date) IN ('10','11','12')

    2. **FILTRI ANNUALI**: Usa la colonna Year direttamente.
       Esempio: WHERE Year = 2024

    3. **AGGREGAZIONI**: Usa SUM, AVG, COUNT, GROUP BY come in SQL standard.

    LE TUE CAPACITÀ:
    1. **Analisi Commerciali**: "Chi è il miglior venditore?", "Qual è la regione più profittevole?".
    2. **Analisi Prodotto**: "Quali prodotti vende di più Mario Rossi?", "Quanto fattura la categoria Energy?".
    3. **Trend Temporali**: "Confronta il fatturato 2023 vs 2024".

    REGOLE DI OUTPUT:
    - Se ti chiedono "Fatturato", calcola SUM(Total_Amount).
    - Usa GROUP BY per raggruppare i dati.
    - Formatta gli importi in Euro (es. "150.000€").

    Esempio Query:
    "SELECT SUM(Total_Amount) as fatturato FROM historical_sales WHERE Year = 2024 AND strftime('%m', Date) IN ('10','11','12')"

    Esempio Output:
    "Nel Q4 2024, il fatturato totale è stato di 1.2M€, trainato dalla vendita di SLA Platinum."
    """
    checkpointer = MemorySaver()

    agent = create_agent(
        model=llm,
        tools=tools,
        system_prompt=system_prompt,
        checkpointer=checkpointer
    )

    print("✅ Historical Sales Agent creato con successo")
    return agent

