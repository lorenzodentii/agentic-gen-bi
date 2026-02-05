"""
Orchestrator Agent - Coordina CSV Agent e Salesforce Agent, gestisce visualizzazioni e risposta finale.
"""
import os
import re
from datetime import datetime
from typing import List
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langchain.tools import tool
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from app.tools.chart_tools import (
    create_bar_chart,
    create_line_chart,
    create_pie_chart,
    create_scatter_chart,
    get_available_columns
)
from app.tools.pdf_tools import generate_pdf_report


class OrchestratorAgent:
    """
    Agente orchestratore che coordina Logistic Agent, Historical Sales Agent e Salesforce Agent,
    e gestisce la presentazione finale dei dati.
    """

    def __init__(self, logistic_agent, historical_sales_agent, salesforce_agent):
        """
        Inizializza l'orchestratore con i sub-agenti.

        Args:
            logistic_agent: Agente per analisi dati logistici
            historical_sales_agent: Agente per analisi dati vendite storiche
            salesforce_agent: Agente per query Salesforce
        """
        self.logistic_agent = logistic_agent
        self.historical_sales_agent = historical_sales_agent
        self.salesforce_agent = salesforce_agent
        self.logistic_thread_counter = 0
        self.historical_sales_thread_counter = 0
        self.sf_thread_counter = 0

        # Verifica chiave API
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY non trovata nelle variabili d'ambiente.")

        self.llm = ChatOpenAI(model="gpt-5-mini", temperature=0)

        # Crea tool per delegare ai sub-agenti
        self.tools = [
            self._create_query_logistic_tool(),
            self._create_query_historical_sales_tool(),
            self._create_query_salesforce_tool(),
            # Tool grafici parametrici (per tipo di grafico)
            create_bar_chart,
            create_line_chart,
            create_pie_chart,
            create_scatter_chart,
            get_available_columns,
            # PDF report
            generate_pdf_report
        ]

        current_date = datetime.now().strftime("%d/%m/%Y")

        self.system_prompt = f"""
    Sei un assistente BI conciso. Oggi: {current_date}. Rispondi in italiano.

    ⚡ REGOLA FONDAMENTALE: RISPONDI SOLO A CIÒ CHE TI VIENE CHIESTO. NON AGGIUNGERE ANALISI EXTRA.

    GRAFICI:
    - Genera un grafico SOLO se la domanda chiede esplicitamente un grafico, una visualizzazione, un confronto visivo, un trend, una distribuzione, una classifica, oppure se l'utente usa parole come "grafico", "visualizza", "mostra andamento", "trend", "confronto visivo", "distribuzione", "classifica", "diagramma", "plot".
    - Se la domanda è puntuale (es: "Fatturato Q4 2025", "Quanti ordini nel 2024?", "Totale vendite di Mario Rossi"), rispondi SOLO in modo testuale e tabellare, SENZA generare grafici.
    - Se hai dubbi, dai priorità alla risposta testuale.

    AGENTI DISPONIBILI:
    - query_logistic_agent: spedizioni, tracking, ritardi (tabella: logistics)
    - query_historical_sales_agent: vendite storiche 2023-2025 (tabella: historical_sales)
    - query_salesforce_agent: CRM live, pipeline, clienti attuali

    TOOL GRAFICI (passa solo i parametri, NON scrivere SQL):
    - create_bar_chart: confronti, top N (params: table, label_column, value_column, title, where_clause, limit)
    - create_line_chart: trend temporali (params: table, label_column, value_column, title, where_clause)
    - create_pie_chart: distribuzioni % (params: table, label_column, value_column, title)
    - create_scatter_chart: correlazioni

    COLONNE PRINCIPALI:
    - historical_sales: Customer, Product, Category, Region, Year, Total_Amount, Quantity, Date
    - logistics: Account_Name, Shipping_Status, Carrier, Warehouse_Location, Shipping_Cost

    ISTRUZIONI VELOCI:
    1. Se chiedono SOLO un grafico → genera IL GRAFICO e basta, max 1-2 frasi di commento
    2. Se chiedono dati → rispondi con i dati, opzionalmente aggiungi grafico SOLO se richiesto
    3. NON fare analisi aggiuntive non richieste
    4. NON chiamare più agenti del necessario
    5. Risposta HTML breve: usa <b> per enfasi, <table> per dati, includi il tag <img> SOLO se hai generato un grafico

    Per trimestri usa: "CASE WHEN strftime('%m', Date) IN ('01','02','03') THEN 'Q1' WHEN strftime('%m', Date) IN ('04','05','06') THEN 'Q2' WHEN strftime('%m', Date) IN ('07','08','09') THEN 'Q3' ELSE 'Q4' END as Trimestre"
    """

        self.checkpointer = MemorySaver()
        self.agent = create_agent(
            model=self.llm,
            tools=self.tools,
            system_prompt=self.system_prompt,
            checkpointer=self.checkpointer
        )

        print("✅ Orchestrator Agent creato con successo")

    def _create_query_logistic_tool(self):
        """Crea il tool per interrogare il Logistic Agent."""

        @tool
        def query_logistic_agent(question: str) -> str:
            """
            Interroga il Logistic Agent per analizzare i dati di logistica nel dataset CSV locale.
            Usa questo tool per domande su spedizioni, consegne, ritardi, magazzini, corrieri.

            Args:
                question: La domanda specifica da porre al Logistic Agent

            Returns:
                La risposta del Logistic Agent con i dati richiesti
            """
            print(f"\n[ORCHESTRATOR] 📦 Delego a Logistic Agent: {question}")

            try:
                # Genera un thread_id univoco per ogni chiamata
                thread_id = f"logistic_thread_{self.logistic_thread_counter}"
                self.logistic_thread_counter += 1

                config = {"configurable": {"thread_id": thread_id}}
                result = self.logistic_agent.invoke(
                    {"messages": [HumanMessage(content=question)]},
                    config=config
                )

                # Estrai risposta finale
                response = result["messages"][-1].content
                print(f"[ORCHESTRATOR] ✅ Logistic Agent ha risposto: {response[:200]}...")
                return response

            except Exception as e:
                error_msg = f"Errore Logistic Agent: {str(e)}"
                print(f"[ORCHESTRATOR] ❌ {error_msg}")
                return error_msg

        return query_logistic_agent

    def _create_query_historical_sales_tool(self):
        """Crea il tool per interrogare l'Historical Sales Agent."""

        @tool
        def query_historical_sales_agent(question: str) -> str:
            """
            Interroga l'Historical Sales Agent per analizzare i dati storici di vendita nel dataset CSV locale.
            Usa questo tool per domande su storico vendite, trend temporali, confronti tra periodi,
            analisi su Date, Regioni, Clienti, Prodotti del CSV storico.

            Args:
                question: La domanda specifica da porre all'Historical Sales Agent

            Returns:
                La risposta dell'Historical Sales Agent con i dati richiesti
            """
            print(f"\n[ORCHESTRATOR] 📊 Delego a Historical Sales Agent: {question}")

            try:
                # Genera un thread_id univoco per ogni chiamata
                thread_id = f"historical_sales_thread_{self.historical_sales_thread_counter}"
                self.historical_sales_thread_counter += 1

                config = {"configurable": {"thread_id": thread_id}}
                result = self.historical_sales_agent.invoke(
                    {"messages": [HumanMessage(content=question)]},
                    config=config
                )

                # Estrai risposta finale
                response = result["messages"][-1].content
                print(f"[ORCHESTRATOR] ✅ Historical Sales Agent ha risposto: {response[:200]}...")
                return response

            except Exception as e:
                error_msg = f"Errore Historical Sales Agent: {str(e)}"
                print(f"[ORCHESTRATOR] ❌ {error_msg}")
                return error_msg

        return query_historical_sales_agent

    def _create_query_salesforce_tool(self):
        """Crea il tool per interrogare il Salesforce Agent."""

        @tool
        def query_salesforce_agent(question: str) -> str:
            """
            Interroga il Salesforce Agent per ottenere dati live dal CRM Salesforce.
            Usa questo tool per domande su Account, Contact, Opportunity, Lead, Case,
            clienti attuali, pipeline vendite, opportunità in corso.

            Args:
                question: La domanda specifica da porre al Salesforce Agent

            Returns:
                La risposta del Salesforce Agent con i dati Salesforce richiesti
            """
            print(f"\n[ORCHESTRATOR] 🔷 Delego a Salesforce Agent: {question}")

            try:
                # Importa qui per evitare dipendenze circolari
                from app.agents.salesforce_agent import query_salesforce_agent_sync

                # Genera un thread_id univoco per ogni chiamata
                thread_id = f"sf_thread_{self.sf_thread_counter}"
                self.sf_thread_counter += 1

                print(f"[ORCHESTRATOR] Thread ID: {thread_id}")
                response = query_salesforce_agent_sync(self.salesforce_agent, question, thread_id)

                print(f"[ORCHESTRATOR] ✅ Salesforce Agent ha risposto ({len(response)} caratteri)")
                print(f"[ORCHESTRATOR] Anteprima risposta: {response[:200]}...")
                return response

            except Exception as e:
                import traceback
                error_details = traceback.format_exc()
                error_msg = f"Errore Salesforce Agent: {str(e)}"
                print(f"[ORCHESTRATOR] ❌ ERRORE nella chiamata a Salesforce Agent:")
                print(f"[ORCHESTRATOR] Tipo: {type(e).__name__}")
                print(f"[ORCHESTRATOR] Messaggio: {str(e)}")
                print(f"[ORCHESTRATOR] Traceback:")
                print(error_details)
                return error_msg

        return query_salesforce_agent

    def run(self, query: str, chat_history: List[tuple], thread_id: str) -> str:
        """
        Esegue una query attraverso l'orchestratore.

        Args:
            query: La domanda dell'utente
            chat_history: Cronologia chat (lista di tuple (role, content))
            thread_id: ID del thread per la memoria

        Returns:
            La risposta formattata in HTML
        """
        print(f"\n[ORCHESTRATOR] 🎯 Ricevuta domanda: {query}")

        inputs = {"messages": [HumanMessage(content=query)]}
        config = {"configurable": {"thread_id": thread_id}}

        try:
            result = self.agent.invoke(inputs, config=config)
            final_response = result["messages"][-1].content

            # Fallback: Recupera tag <img> e bottoni PDF dai messaggi intermedi se mancano
            try:
                # Lista dei tool che generano grafici
                chart_tools = ['create_bar_chart', 'create_line_chart', 'create_pie_chart', 'create_scatter_chart']
                
                for msg in reversed(result["messages"]):
                    if isinstance(msg, HumanMessage):
                        break

                    if isinstance(msg, ToolMessage) and msg.name in chart_tools:
                        match = re.search(r'<img src="[^"]+"[^>]*>', msg.content)
                        if match:
                            img_tag = match.group(0)
                            if img_tag not in final_response:
                                final_response += f"<br/><br/>{img_tag}"
                        break

                    if isinstance(msg, ToolMessage) and msg.name == "generate_pdf_report":
                        match = re.search(r'<div class="pdf-download-container".*?</div>', msg.content, re.DOTALL)
                        if match:
                            download_button = match.group(0)
                            if download_button not in final_response:
                                final_response += f"<br/><br/>{download_button}"
                        break
            except Exception as e:
                print(f"[ORCHESTRATOR] ⚠️ Errore nel fallback HTML: {e}")

            print(f"[ORCHESTRATOR] ✅ Risposta finale generata: {len(final_response)} caratteri")
            return final_response

        except Exception as e:
            error_msg = f"Errore durante l'esecuzione dell'orchestratore: {str(e)}"
            print(f"[ORCHESTRATOR] ❌ {error_msg}")
            return f"<p>Si è verificato un errore: {error_msg}</p>"


def create_orchestrator_agent(csv_agent, salesforce_agent):
    """
    Factory per creare l'orchestrator agent.

    Args:
        csv_agent: Agente CSV già inizializzato
        salesforce_agent: Agente Salesforce già inizializzato

    Returns:
        OrchestratorAgent configurato
    """
    return OrchestratorAgent(csv_agent, salesforce_agent)
