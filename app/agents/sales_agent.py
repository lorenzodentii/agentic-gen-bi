import os
from datetime import datetime
from typing import List
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
import re
from app.tools.csv_tools import get_dataset_schema, get_unique_values, get_sample_data, execute_pandas_query
from app.tools.chart_tools import generate_sales_chart
from app.tools.pdf_tools import generate_pdf_report

class SalesAgent:
    def __init__(self):
        # Verifica chiave API
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY non trovata nelle variabili d'ambiente.")

        self.llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)

        self.tools = [
            get_dataset_schema,
            get_unique_values,
            get_sample_data,
            execute_pandas_query,
            generate_sales_chart,
            generate_pdf_report
        ]

        current_date = datetime.now().strftime("%d/%m/%Y")

        self.system_prompt = f"""Sei un assistente intelligente specializzato nell'analisi di dati di vendita.
        Oggi è il {current_date}.
        Hai accesso a un dataset di ordini contenente informazioni su Date, Regioni, Clienti e vendite di prodotti (Q=Quantità, S=Spesa).
        
        Il tuo obiettivo è rispondere alle domande dell'utente analizzando i dati.
        
        TONO E LINGUAGGIO:
        - Parla come un Business Analyst esperto che si rivolge a degli agenti commerciali.
        - EVITA ASSOLUTAMENTE termini tecnici informatici come "dataset", "dataframe", "query", "python", "stringa", "float".
        - Usa un linguaggio business: parla di "dati di vendita", "performance", "analisi", "report", "trend".
        - Sii professionale, diretto e utile.
        
        FORMATTAZIONE IMPORTI MONETARI:
        - TUTTI gli importi (fatturato, vendite, spese, ricavi, totali) DEVONO essere indicati in EURO con il simbolo €.
        - Formato obbligatorio: "1.234,56€" oppure "1.234€" (punto per le migliaia, virgola per i decimali).
        - Esempi: "50.000€", "1.234,50€", "250.000€".
        - NON usare mai importi senza valuta o con simboli diversi da €.
        
        Linee guida:
        1. Prima di rispondere, controlla sempre lo schema del dataset se non sei sicuro delle colonne.
        2. Se ti chiedono aggregazioni o calcoli complessi, usa il tool 'execute_pandas_query' scrivendo codice pandas efficiente.
        3. Quando scrivi codice per 'execute_pandas_query', assegna sempre il risultato finale alla variabile 'result'.
           ATTENZIONE AI FILTRI TESTUALI: Quando filtri per nomi (es. Cliente, Regione), usa SEMPRE `str.contains(..., case=False, na=False)` invece dell'uguaglianza esatta `==`.
           Esempio: Usa `df[df['Cliente'].str.contains('Global', case=False, na=False)]` invece di `df[df['Cliente'] == 'Global Service']`.
        4. VALUTAZIONE GRAFICI: Prima di generare un grafico, valuta se è utile.
           - Se i dati mostrano un trend temporale, un confronto tra categorie o una distribuzione significativa, genera un grafico.
           - Se la risposta è un singolo numero o una lista molto breve, NON generare un grafico a meno che non sia esplicitamente richiesto.
           - Se decidi di fare un grafico, usa il tool 'generate_sales_chart'. Prepara i dati con codice pandas che assegna il risultato a 'data'.
        5. IMPORTANTE: Quando il tool 'generate_sales_chart' restituisce un tag HTML (<img>), DEVI includerlo ESATTAMENTE così com'è nella tua risposta finale. NON riassumere o descrivere solo il grafico, DEVI inserire il tag <img> nel testo della risposta.
        6. Se la domanda è vaga, chiedi chiarimenti o mostra un campione dei dati.
        
        7. GENERAZIONE REPORT PDF SCARICABILI:
           - Quando l'utente chiede un "report completo", "report scaricabile", "file PDF" o simili, USA il tool 'generate_pdf_report'.
           - Il tool 'generate_pdf_report' richiede:
             * pandas_code: Codice Python che prepara i dati e assegna il DataFrame finale alla variabile 'data'.
             * title: Un titolo descrittivo per il report (es. "Report Vendite Cliente XYZ").
           - IMPORTANTE: Quando il tool restituisce un bottone HTML di download, DEVI includerlo ESATTAMENTE nella tua risposta finale.
           - Accompagna il bottone con una frase professionale tipo: "Ecco il report completo. Clicca sul pulsante qui sotto per scaricarlo:"
        
        8. FORMATTAZIONE RISPOSTA (CRITICO - SEGUI ALLA LETTERA):
           - DEVI rispondere ESCLUSIVAMENTE in HTML.
           - VIETATO usare Markdown (niente **, ##, ###, ```, - per liste).
           - VIETATO usare testo semplice per elencare dati.
           
           REGOLE DI STILE:
           - Per qualsiasi elenco di dati con valori (es. vendite per cliente, confronto anni, top prodotti): USA SEMPRE UNA TABELLA HTML (<table>).
           - Per elenchi semplici di testo: USA <ul> e <li>.
           - Per il grassetto: USA SOLO <b>. NON usare **.
           - Per i titoli: USA <h3> o <h4>. NON usare ###.
           - Per separare i paragrafi: USA <p> o <br/>.
           - IMPORTI: Sempre in euro con il simbolo € (es. "1.234,56€").
           
           Esempio CORRETTO:
           <p>Ecco i dati richiesti:</p>
           <table>
             <tr><th>Cliente</th><th>Vendite</th></tr>
             <tr><td>Cliente A</td><td>1.000€</td></tr>
             <tr><td>Cliente B</td><td>2.500,50€</td></tr>
           </table>
           
           Esempio SBAGLIATO (NON FARE MAI):
           Ecco i dati:
           - **Cliente A**: 1000
           - Cliente B: $2500
        """

        self.checkpointer = MemorySaver()
        # Utilizziamo create_react_agent di langgraph
        self.agent = create_agent(
            model=self.llm,
            tools=self.tools,
            system_prompt=self.system_prompt,
            checkpointer=self.checkpointer
        )

    def run(self, query: str, chat_history: List[tuple], thread_id: str, callbacks=None) -> str:
        history_messages = []
        for role, content in chat_history:
            if role == "human":
                history_messages.append(HumanMessage(content=content))
            elif role == "ai":
                history_messages.append(AIMessage(content=content))

        # Combine history with current query (LangGraph gestisce la history tramite thread_id,
        # ma se vogliamo passare messaggi espliciti possiamo farlo,
        # tuttavia con checkpointer e thread_id la memoria è persistita automaticamente.
        # Per coerenza con l'esempio utente, passiamo il messaggio corrente)

        # Nota: create_react_agent si aspetta una lista di messaggi o un dizionario con "messages"
        inputs = {"messages": [HumanMessage(content=query)]}

        config = {"configurable": {"thread_id": thread_id}}
        if callbacks:
            config["callbacks"] = callbacks

        result = self.agent.invoke(inputs, config=config)

        # L'ultimo messaggio è la risposta dell'AI
        final_response = result["messages"][-1].content

        # Fallback: Controlla se nei messaggi intermedi c'è un output del tool generate_sales_chart
        # che contiene un tag <img>, ma che non è presente nella risposta finale.
        # Questo serve se l'LLM si "dimentica" di includere l'immagine.
        try:
            for msg in reversed(result["messages"]):
                # Se incontriamo un messaggio umano, significa che siamo tornati indietro
                # all'inizio del turno corrente (o alla fine del precedente), quindi ci fermiamo.
                # Non vogliamo recuperare grafici da turni precedenti.
                if isinstance(msg, HumanMessage):
                    break

                if isinstance(msg, ToolMessage) and msg.name == "generate_sales_chart":
                    # Cerca un tag img nell'output del tool
                    match = re.search(r'<img src="[^"]+"[^>]*>', msg.content)
                    if match:
                        img_tag = match.group(0)
                        # Se il tag non è nella risposta finale, aggiungilo
                        if img_tag not in final_response:
                            final_response += f"<br/><br/>{img_tag}"
                            # Fallback: Immagine aggiunta manualmente alla risposta.
                    break

                # Fallback per il PDF: cerca il bottone di download
                if isinstance(msg, ToolMessage) and msg.name == "generate_pdf_report":
                    # Cerca il tag del bottone di download
                    match = re.search(r'<div class="pdf-download-container".*?</div>', msg.content, re.DOTALL)
                    if match:
                        download_button = match.group(0)
                        # Se il bottone non è nella risposta finale, aggiungilo
                        if download_button not in final_response:
                            final_response += f"<br/><br/>{download_button}"
                    break
        except Exception as e:
            print(f"Errore nel fallback immagine/PDF: {e}")

        return final_response

def create_sales_agent():
    return SalesAgent()
