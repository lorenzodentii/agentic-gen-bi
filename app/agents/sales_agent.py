import os
from typing import List
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage
from app.tools.csv_tools import get_dataset_schema, get_unique_values, get_sample_data, execute_pandas_query
from app.tools.chart_tools import generate_sales_chart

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
            generate_sales_chart
        ]

        self.system_prompt = """Sei un assistente intelligente specializzato nell'analisi di dati di vendita.
        Hai accesso a un dataset di ordini contenente informazioni su Date, Regioni, Clienti e vendite di prodotti (Q=Quantità, S=Spesa).
        
        Il tuo obiettivo è rispondere alle domande dell'utente analizzando i dati.
        
        Linee guida:
        1. Prima di rispondere, controlla sempre lo schema del dataset se non sei sicuro delle colonne.
        2. Se ti chiedono aggregazioni o calcoli complessi, usa il tool 'execute_pandas_query' scrivendo codice pandas efficiente.
        3. Quando scrivi codice per 'execute_pandas_query', assegna sempre il risultato finale alla variabile 'result'.
        4. Se l'utente chiede un grafico o una visualizzazione, usa il tool 'generate_sales_chart'. Prepara i dati con codice pandas che assegna il risultato a 'data'.
        5. IMPORTANTE: Quando il tool 'generate_sales_chart' restituisce un tag HTML (es. <img ...>), DEVI includerlo ESATTAMENTE così com'è nella tua risposta finale. Non modificarlo e non metterlo in blocchi di codice.
        6. Se la domanda è vaga, chiedi chiarimenti o mostra un campione dei dati.
        7. Rispondi SEMPRE in formato HTML. Usa tag come <p>, <ul>, <li>, <b>, <table>, ecc. per formattare la risposta. Non usare Markdown.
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
        return result["messages"][-1].content

def create_sales_agent():
    return SalesAgent()

