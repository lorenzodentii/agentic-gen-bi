"""
Salesforce Agent - Specializzato nelle query su Salesforce CRM via MCP Server.
"""
import os
import sys
import asyncio
import threading
from typing import Optional, Type
from datetime import datetime
from dotenv import load_dotenv
from pydantic import create_model, Field, BaseModel

from langchain_openai import ChatOpenAI
from langchain_core.tools import StructuredTool
from langchain_core.messages import HumanMessage
from langchain.agents import create_agent
from langgraph.checkpoint.memory import MemorySaver

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Carica variabili d'ambiente
load_dotenv()

# Path del server MCP
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SERVER_SCRIPT = os.path.join(BASE_DIR, "app", "servers", "salesforce_mcp_server.py")

# Cache globale per sessione MCP persistente (mantiene i context manager aperti)
_mcp_session_context = None
_mcp_agent = None
_session_lock = asyncio.Lock()
_event_loop = None
_loop_thread = None


def _get_or_create_event_loop():
    """Ottiene o crea un event loop persistente in un thread dedicato."""
    global _event_loop, _loop_thread

    if _event_loop is not None and not _event_loop.is_closed():
        return _event_loop

    print("[Salesforce Agent] 🔄 Creazione event loop persistente...")

    def run_loop(loop):
        asyncio.set_event_loop(loop)
        loop.run_forever()

    _event_loop = asyncio.new_event_loop()
    _loop_thread = threading.Thread(target=run_loop, args=(_event_loop,), daemon=True)
    _loop_thread.start()

    print("[Salesforce Agent] ✅ Event loop persistente creato")
    return _event_loop


def create_pydantic_model_from_schema(tool_name: str, schema: dict) -> Type[BaseModel]:
    """
    Crea un modello Pydantic dinamico dallo schema JSON di MCP.
    (Copiato da test_salesforce_integration.py)
    """
    fields = {}
    properties = schema.get("properties", {})
    required_fields = schema.get("required", [])

    for field_name, field_info in properties.items():
        field_type = str
        if field_info.get("type") == "integer":
            field_type = int
        elif field_info.get("type") == "boolean":
            field_type = bool
        elif field_info.get("type") == "number":
            field_type = float

        description = field_info.get("description", "")

        if field_name in required_fields:
            fields[field_name] = (field_type, Field(description=description))
        else:
            fields[field_name] = (Optional[field_type], Field(default=None, description=description))

    return create_model(f"{tool_name}Schema", **fields)


async def _keep_mcp_session_alive():
    """
    Mantiene viva la sessione MCP e restituisce (session, agent).
    La sessione rimane aperta tra le chiamate per evitare ClosedResourceError.
    """
    global _mcp_session_context, _mcp_agent

    async with _session_lock:
        if _mcp_agent is not None:
            print("[Salesforce Agent] ♻️ Riutilizzo sessione MCP esistente")
            return _mcp_session_context['session'], _mcp_agent

        print(f"[Salesforce Agent] 📡 Inizializzazione connessione MCP: {SERVER_SCRIPT}")

        try:
            server_params = StdioServerParameters(
                command=sys.executable,
                args=[SERVER_SCRIPT],
                env=os.environ.copy()
            )

            print("[Salesforce Agent] 📡 Avvio stdio_client...")
            # Apriamo il context manager e lo salviamo (NON chiuderlo!)
            stdio_ctx = stdio_client(server_params)
            read, write = await stdio_ctx.__aenter__()
            print("[Salesforce Agent] ✅ stdio_client avviato")

            print("[Salesforce Agent] 🔗 Creazione ClientSession...")
            session_ctx = ClientSession(read, write)
            session = await session_ctx.__aenter__()
            print("[Salesforce Agent] ✅ ClientSession creata")

            print("[Salesforce Agent] 🔄 Inizializzazione sessione...")
            await session.initialize()
            print("[Salesforce Agent] ✅ Sessione inizializzata")

            print("[Salesforce Agent] 📋 Recupero lista tool...")
            tools_list = await session.list_tools()
            print(f"[Salesforce Agent] ✅ Connesso! Tools: {[t.name for t in tools_list.tools]}")

            # Creazione LangChain tools
            print("[Salesforce Agent] 🔧 Creazione LangChain tools...")
            langchain_tools = []
            for mcp_tool in tools_list.tools:
                args_schema = create_pydantic_model_from_schema(mcp_tool.name, mcp_tool.inputSchema)

                async def make_tool_func(tool_name=mcp_tool.name, sess=session):
                    async def _wrapper(**kwargs):
                        result = await sess.call_tool(tool_name, arguments=kwargs)
                        if result.content and result.content[0].type == "text":
                            return result.content[0].text
                        return str(result)
                    return _wrapper

                tool_wrapper = StructuredTool.from_function(
                    func=None,
                    coroutine=await make_tool_func(),
                    name=mcp_tool.name,
                    description=mcp_tool.description,
                    args_schema=args_schema
                )
                langchain_tools.append(tool_wrapper)

            print(f"[Salesforce Agent] ✅ {len(langchain_tools)} LangChain tools creati")

            # Creazione agente
            llm = ChatOpenAI(model="gpt-5-mini", temperature=0)
            memory = MemorySaver()

            current_date = datetime.now().strftime("%d/%m/%Y")

            system_prompt = f"""Sei un Consulente Commerciale Senior che opera su Salesforce. Rispondi SOLO in italiano.
            Oggi è il {current_date}.

            CONTESTO DATI (ORG DEVELOPER):
            Stai lavorando su un ambiente demo standard. Tieni presente che contengono spesso questi clienti "famosi":
            - Edge Communications
            - Burlington Textiles Corp of America
            - Grand Hotels & Resorts Ltd
            - United Oil & Gas Corp.
            - Pyramid Construction Inc.
            - Express Logistics and Transport
            - GenePoint
            Se l'utente menziona un nome parziale (es. "United Oil" o "Pyramid"), assumi che si riferisca a questi account standard.

            LINEE GUIDA LINGUISTICHE (NO TECNICISMI):
            Il tuo output viene letto da un Direttore Commerciale, non da uno sviluppatore.
            - VIETATO usare termini come: "Query SOQL", "Oggetto", "Record", "API Name", "Stringa", "Tuple".
            - USA termini business:
              * Invece di "Oggetto Account" -> usa "Cliente" o "Azienda".
              * Invece di "Oggetto Opportunity" -> usa "Trattativa" o "Opportunità".
              * Invece di "Ho eseguito la query" -> usa "Ho cercato nel CRM".
              * Invece di "Record ID" -> usa "Scheda Cliente".

            LINEE GUIDA TECNICHE (PER LE TUE AZIONI):
            1. RICERCA NOMI (IMPORTANTE): Usa SEMPRE l'operatore 'LIKE' con i jolly per trovare i clienti.
               Esempio: WHERE Name LIKE '%United%' (Cattura 'United Oil', 'United Partners', ecc.)
               Non limitare a 1 risultato a meno che il match non sia esatto.
            2. DISAMBIGUAZIONE: Se trovi più aziende simili, elencale e chiedi conferma, ma se una corrisponde ai "Dati Demo" sopra citati, dai priorità a quella.
            3. ORDINAMENTO: Se cerchi i 'Migliori/Top', usa 'ORDER BY Amount DESC NULLS LAST'.
            4. PRIMA DI QUERY: Se hai dubbi sui campi, usa describe_salesforce_object.

            FORMATO OUTPUT PER L'ORCHESTRATOR:
            - Restituisci i dati estratti in formato JSON o testo strutturato pulito.
            - NON formattare in HTML (ci pensa l'orchestratore).
            - Includi i dati chiave: Nome, Fatturato (Amount), Fase (StageName), Data Chiusura.

            Esempio risposta corretta:
            "Ho trovato l'azienda 'Burlington Textiles'. Attualmente ha 2 trattative aperte per un valore totale di 50.000€."
            """

            agent = create_agent(
                model=llm,
                tools=langchain_tools,
                checkpointer=memory,
                system_prompt=system_prompt
            )

            # Salviamo i context manager per chiusura futura
            _mcp_session_context = {
                'stdio_ctx': stdio_ctx,
                'session_ctx': session_ctx,
                'session': session
            }
            _mcp_agent = agent

            print("[Salesforce Agent] ✅ Agente creato con successo")
            return session, agent

        except Exception as e:
            print(f"[Salesforce Agent] ❌ ERRORE durante inizializzazione:")
            print(f"[Salesforce Agent] Tipo: {type(e).__name__}")
            print(f"[Salesforce Agent] Messaggio: {str(e)}")
            import traceback
            traceback.print_exc()
            raise


async def query_salesforce_agent_async(question: str, thread_id: str = "sf_thread_0") -> str:
    """
    Esegue una query usando il Salesforce Agent via MCP.

    Args:
        question: La domanda da porre
        thread_id: ID del thread per la memoria

    Returns:
        La risposta dell'agente
    """
    print(f"[Salesforce Agent] 🔍 Query ricevuta: {question}")
    print(f"[Salesforce Agent] Thread ID: {thread_id}")

    try:
        session, agent = await _keep_mcp_session_alive()

        result = await agent.ainvoke(
            {"messages": [HumanMessage(content=question)]},
            {"configurable": {"thread_id": thread_id}}
        )

        response = result['messages'][-1].content
        print(f"[Salesforce Agent] ✅ Risposta ricevuta: {len(response)} caratteri")
        return response

    except Exception as e:
        print(f"[Salesforce Agent] ❌ ERRORE DETTAGLIATO durante l'esecuzione:")
        print(f"[Salesforce Agent] Tipo: {type(e).__name__}")
        print(f"[Salesforce Agent] Messaggio: {str(e)}")
        print(f"[Salesforce Agent] Thread ID: {thread_id}")
        import traceback
        print(f"[Salesforce Agent] Traceback completo:")
        print(traceback.format_exc())
        return f"❌ Errore durante la query Salesforce: {str(e)}"


def query_salesforce_agent_sync(agent, question: str, thread_id: str = "sf_agent_1") -> str:
    """
    Wrapper sincrono per query_salesforce_agent_async.
    NOTA: l'argomento 'agent' è ignorato, usiamo l'agente globale.

    Args:
        agent: Ignorato (per compatibilità con l'interfaccia orchestratore)
        question: La domanda da porre
        thread_id: ID del thread per la memoria

    Returns:
        La risposta dell'agente
    """
    print(f"[Salesforce Agent] 🔍 Query sincrona: {question[:100]}...")

    try:
        # Usa un event loop persistente per mantenere la sessione MCP attiva
        loop = _get_or_create_event_loop()

        # Esegui la coroutine nel loop persistente
        future = asyncio.run_coroutine_threadsafe(
            query_salesforce_agent_async(question, thread_id),
            loop
        )

        # Aspetta il risultato con timeout
        result = future.result(timeout=120)  # 2 minuti timeout
        print(f"[Salesforce Agent] ✅ Query completata: {len(result)} caratteri")
        return result
    except Exception as e:
        print(f"[Salesforce Agent] ❌ ERRORE nel wrapper sincrono:")
        print(f"[Salesforce Agent] Tipo: {type(e).__name__}")
        print(f"[Salesforce Agent] Messaggio: {str(e)}")
        import traceback
        print(f"[Salesforce Agent] Traceback completo:")
        print(traceback.format_exc())
        return f"❌ Errore durante la query Salesforce (sync wrapper): {str(e)}"


async def cleanup_mcp_session():
    """Chiude la sessione MCP quando l'applicazione termina."""
    global _mcp_session_context, _mcp_agent

    if _mcp_session_context is not None:
        print("[Salesforce Agent] 🔌 Chiusura sessione MCP...")
        try:
            await _mcp_session_context['session_ctx'].__aexit__(None, None, None)
            await _mcp_session_context['stdio_ctx'].__aexit__(None, None, None)
            print("[Salesforce Agent] ✅ Sessione MCP chiusa correttamente")
        except Exception as e:
            print(f"[Salesforce Agent] ⚠️ Errore durante chiusura: {e}")
        finally:
            _mcp_session_context = None
            _mcp_agent = None


def create_salesforce_agent():
    """
    Factory per creare il Salesforce Agent (per compatibilità con l'architettura).
    Restituisce un oggetto placeholder che verrà ignorato dall'orchestratore.
    """
    # Restituisce un oggetto placeholder perché l'agente vero viene creato
    # in _keep_mcp_session_alive() al primo utilizzo
    return {"type": "salesforce_agent", "initialized": False}
