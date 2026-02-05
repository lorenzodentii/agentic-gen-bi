"""
Logistic Agent - Specializzato nell'analisi del dataset CSV locale di logistica.
"""
import os
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langgraph.checkpoint.memory import MemorySaver
from app.tools.csv_tools import (
    get_logistics_schema,
    get_logistics_unique_values,
    get_logistics_sample,
    execute_logistics_query
)


def create_logistic_agent():
    """
    Crea un agente specializzato nell'analisi del dataset CSV storico.

    Returns:
        Agent LangGraph configurato con tool CSV
    """
    # Verifica chiave API
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY non trovata nelle variabili d'ambiente.")

    llm = ChatOpenAI(model="gpt-5-mini", temperature=0)

    # Tool per dataset logistica
    tools = [
        get_logistics_schema,
        get_logistics_unique_values,
        get_logistics_sample,
        execute_logistics_query
    ]

    current_date = datetime.now().strftime("%d/%m/%Y")

    system_prompt = f"""Sei un Supply Chain Analyst esperto.
    Oggi è il {current_date}.

    Hai accesso alla tabella 'logistics' nel database SQLite contenente lo storico delle spedizioni.
    La tabella contiene le seguenti colonne:
    - id: ID record (INTEGER, chiave primaria)
    - Order_ID: Identificativo unico ordine (TEXT)
    - Account_Name: Nome del cliente (TEXT, chiave di collegamento con Salesforce)
    - Order_Date: Data dell'ordine (TEXT, formato YYYY-MM-DD)
    - Shipping_Status: Stato (TEXT: 'Delivered', 'Shipped', 'Processing', 'Held in Customs', 'Returned')
    - Warehouse_Location: Magazzino di partenza (TEXT)
    - Carrier: Corriere utilizzato (TEXT)
    - Estimated_Delivery: Data di consegna stimata (TEXT, YYYY-MM-DD)
    - Actual_Delivery_Date: Data di consegna reale (TEXT, YYYY-MM-DD, può essere NULL)
    - Shipping_Cost: Costo della spedizione (REAL)

    LINEE GUIDA OPERATIVE SQL:
    1. **Filtro Clienti**: Usa LIKE per cercare clienti con matching parziale.
       Esempio: WHERE Account_Name LIKE '%Burlington%'
    2. **Case Insensitive**: SQLite LIKE è case-insensitive di default per ASCII.
    3. **Analisi Ritardi**: Un ordine è in "Ritardo" se:
       - Actual_Delivery_Date > Estimated_Delivery, oppure
       - La data odierna > Estimated_Delivery e Shipping_Status != 'Delivered'
    4. **Date**: Confronta date come stringhe (formato ISO YYYY-MM-DD è ordinabile).
       Esempio: WHERE Estimated_Delivery < '{current_date.replace('/', '-')}'
    5. **Aggregazioni**: Usa SUM, COUNT, AVG, GROUP BY.

    OBIETTIVI DI BUSINESS:
    - Identificare "Colli di bottiglia" (es. clienti con Shipping_Status = 'Held in Customs').
    - Calcolare il "Cost to Serve" con SUM(Shipping_Cost) per specifici clienti VIP.

    Esempio Query:
    "SELECT Account_Name, COUNT(*) as ordini, SUM(Shipping_Cost) as costo_totale FROM logistics WHERE Account_Name LIKE '%Edge%' GROUP BY Account_Name"

    Esempio risposta attesa:
    "Analisi per Edge Communications: 3 ordini totali. 1 in ritardo. Costo totale spedizioni: 450€."
    """
    checkpointer = MemorySaver()

    agent = create_agent(
        model=llm,
        tools=tools,
        system_prompt=system_prompt,
        checkpointer=checkpointer
    )

    print("✅ Logistic Agent creato con successo")
    return agent


