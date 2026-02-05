import asyncio
import os
import sys
from typing import Optional, Type
from dotenv import load_dotenv
# Carica variabili d'ambiente dal file .env
load_dotenv()

# Pydantic per schemi dinamici (CRUCIALE per far funzionare i tool)
from pydantic import create_model, Field, BaseModel

# Importazioni LangGraph & LangChain
from langchain_openai import ChatOpenAI
from langchain_core.tools import StructuredTool
from langchain_core.messages import HumanMessage, ToolMessage, AIMessage
from langchain.agents import create_agent
from langgraph.checkpoint.memory import MemorySaver

# Importazione MCP STDIO
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# --- CONFIGURAZIONE PERCORSO ---
# Calcoliamo il percorso assoluto per essere sicuri che trovi il file
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SERVER_SCRIPT = os.path.join(BASE_DIR, "app", "servers", "salesforce_mcp_server.py")


# --- HELPER PER SCHEMA PYDANTIC ---
def create_pydantic_model_from_schema(tool_name: str, schema: dict) -> Type[BaseModel]:
    """Crea un modello Pydantic dinamico dallo schema JSON di MCP."""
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


# --- LOGICA AGENTE ---
async def run_agent():
    print(f"🔌 Avvio server MCP da: {SERVER_SCRIPT}")

    # Parametri per avviare il server in modalità STDIO
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[SERVER_SCRIPT],
        env=os.environ.copy()
    )

    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:

                # Inizializzazione
                await session.initialize()
                tools_list = await session.list_tools()
                print(f"✅ Connesso! Tools: {[t.name for t in tools_list.tools]}")

                # 1. Creazione Tools LangChain
                langchain_tools = []
                for mcp_tool in tools_list.tools:
                    # Genera schema corretto
                    args_schema = create_pydantic_model_from_schema(mcp_tool.name, mcp_tool.inputSchema)

                    async def make_tool_func(tool_name=mcp_tool.name):
                        async def _wrapper(**kwargs):
                            # print(f"[DEBUG] Executing {tool_name} with {kwargs}") # Scommenta per debug
                            result = await session.call_tool(tool_name, arguments=kwargs)
                            if result.content and result.content[0].type == "text":
                                return result.content[0].text
                            return str(result)

                        return _wrapper

                    tool_wrapper = StructuredTool.from_function(
                        func=None,
                        coroutine=await make_tool_func(),
                        name=mcp_tool.name,
                        description=mcp_tool.description,
                        args_schema=args_schema  # FONDAMENTALE
                    )
                    langchain_tools.append(tool_wrapper)

                # 2. Configurazione Agente
                llm = ChatOpenAI(model="gpt-5-mini", temperature=0)
                memory = MemorySaver()

                # --- SYSTEM PROMPT POTENZIATO ---
                system_prompt = (
                    "Sei un assistente esperto di Salesforce. Rispondi in italiano.\n"
                    "LINEE GUIDA PER LE QUERY SOQL:\n"
                    "1. RICERCA NOMI (IMPORTANTE): Quando cerchi un nome (Account, Contact, ecc.), usa SEMPRE "
                    "   l'operatore 'LIKE' con i jolly (es. WHERE Name LIKE '%Lorenzo%') invece di '='. "
                    "   Non limitare a 1 risultato (usa LIMIT 5) per vedere se ci sono omonimi.\n"
                    "2. GESTIONE AMBIGUITÀ: Se la query restituisce più record simili:\n"
                    "   - NON tirare a indovinare.\n"
                    "   - Elenca i nomi trovati all'utente.\n"
                    "   - Chiedi: 'Quale di questi intendevi?'\n"
                    "3. ORDINAMENTO: Se cerchi i 'Migliori/Top', usa 'ORDER BY ... DESC NULLS LAST' per evitare valori vuoti in cima."
                )

                agent = create_agent(
                    model=llm,
                    tools=langchain_tools,
                    checkpointer=memory,
                    system_prompt=system_prompt
                )

                # 3. Chat Interattiva
                config = {"configurable": {"thread_id": "stdio_test_1"}}

                print("\n" + "=" * 60)
                print("💬 CHAT INTERATTIVA SALESFORCE")
                print("=" * 60)
                print("Puoi fare domande sui tuoi dati Salesforce.")
                print("Scrivi 'exit', 'quit' o 'q' per uscire.\n")

                while True:
                    try:
                        # Richiesta input utente
                        query = input("🤖 Tu: ").strip()

                        if not query:
                            continue

                        # Comandi di uscita
                        if query.lower() in ['exit', 'quit', 'q']:
                            print("\n👋 Arrivederci!")
                            break

                        print("-" * 50)

                        # Esecuzione query
                        result = await agent.ainvoke(
                            {"messages": [HumanMessage(content=query)]},
                            config=config
                        )

                        # Stampa Cronologia
                        print("\n📜 Risposta:")
                        print("-" * 50)

                        for msg in result['messages']:
                            if isinstance(msg, HumanMessage):
                                continue  # Saltiamo la domanda che abbiamo già stampato

                            if isinstance(msg, AIMessage):
                                if msg.tool_calls:
                                    for tc in msg.tool_calls:
                                        print(f"🔧 Tool usato: {tc['name']}")
                                        print(f"   Parametri: {tc['args']}")
                                elif msg.content:
                                    print(f"\n💡 AI: {msg.content}")

                            elif isinstance(msg, ToolMessage):
                                # Puliamo un po' l'output per renderlo leggibile
                                clean_content = str(msg.content)[:200] + "..." if len(str(msg.content)) > 200 else str(msg.content)
                                print(f"📊 Risultato: {clean_content}")

                        print("\n" + "=" * 60 + "\n")

                    except KeyboardInterrupt:
                        print("\n\n👋 Arrivederci!")
                        break
                    except EOFError:
                        print("\n\n👋 Arrivederci!")
                        break

    except Exception as e:
        print(f"❌ Errore: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(run_agent())