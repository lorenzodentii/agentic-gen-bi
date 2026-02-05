"""
Salesforce Tools for LangChain Agent
Wrapper per integrare il server MCP Salesforce nell'agente LangChain.
"""
import os
import sys
import asyncio
from typing import Optional, List
from langchain.tools import BaseTool
from pydantic import Field

# Import condizionale per il client MCP (potrebbe non essere installato)
try:
    from mcp import ClientSession
    from mcp.client.stdio import stdio_client, StdioServerParameters
    import httpx
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    print("⚠️  Warning: MCP libraries not installed. Salesforce tools will not be available.", file=sys.stderr)


class SalesforceMCPClient:
    """
    Client per comunicare con il server MCP Salesforce via stdio.
    """
    def __init__(self):
        self.connected = False

    def connect(self) -> bool:
        """Verifica la disponibilità del server MCP."""
        try:
            # Per stdio non c'è un vero "connect", il server viene avviato on-demand
            # Qui facciamo solo un check di presenza del modulo
            self.connected = MCP_AVAILABLE
            return self.connected
        except Exception as e:
            print(f"⚠️  Server MCP Salesforce non disponibile (modalità solo CSV)", file=sys.stderr)
            print(f"   Debug: {e}", file=sys.stderr)
            self.connected = False
            return False

    def call_tool(self, tool_name: str, **kwargs) -> str:
        """
        Chiama un tool del server MCP.

        Args:
            tool_name: Nome del tool da chiamare
            **kwargs: Parametri del tool

        Returns:
            Risultato del tool come stringa
        """
        if not self.connected:
            return "Errore: Server MCP Salesforce non disponibile. Assicurati che sia in esecuzione."

        try:
            # TODO: Implementare chiamata stdio al server MCP
            # Per ora ritorniamo un messaggio di placeholder
            print(f"[MCP Client] Chiamata tool: {tool_name} con args: {kwargs}", file=sys.stderr)
            return f"Placeholder: chiamata a {tool_name} non ancora implementata via stdio"

        except Exception as e:
            error_msg = f"Errore nella chiamata al tool Salesforce: {str(e)}"
            print(f"[MCP Client] {error_msg}", file=sys.stderr)
            return error_msg


# Singleton per il client MCP
_mcp_client: Optional[SalesforceMCPClient] = None


def get_mcp_client() -> Optional[SalesforceMCPClient]:
    """Restituisce il client MCP singleton, creandolo se necessario."""
    global _mcp_client

    if _mcp_client is None:
        _mcp_client = SalesforceMCPClient()
        if not _mcp_client.connect():
            print("⚠️  Server MCP Salesforce non disponibile (modalità solo CSV)", file=sys.stderr)

    return _mcp_client


# ============================================================================
# LangChain Tools (wrappers per i tool MCP)
# ============================================================================

class QuerySalesforceTool(BaseTool):
    """Tool per eseguire query SOQL su Salesforce."""

    name: str = "query_salesforce"
    description: str = """
    Esegue una query SOQL (Salesforce Object Query Language) per recuperare dati da Salesforce.
    Usa questo tool quando l'utente chiede informazioni su Account, Contact, Opportunity, Lead o altri oggetti Salesforce.
    
    Input: Una query SOQL valida. Esempio: "SELECT Name, AnnualRevenue FROM Account WHERE Industry = 'Technology' LIMIT 10"
    
    IMPORTANTE: NON usare questo tool per analisi su dati storici di vendita del dataset CSV locale.
    """

    def _run(self, soql_query: str) -> str:
        """Esegue la query SOQL."""
        client = get_mcp_client()
        if client is None or not client.connected:
            return "Server Salesforce MCP non disponibile. Per interrogare Salesforce, assicurati che il server sia in esecuzione."

        return client.call_tool("query_salesforce", soql_query=soql_query)

    async def _arun(self, soql_query: str) -> str:
        """Versione async."""
        return self._run(soql_query)


class DescribeSalesforceObjectTool(BaseTool):
    """Tool per ottenere la struttura di un oggetto Salesforce."""

    name: str = "describe_salesforce_object"
    description: str = """
    Restituisce i campi disponibili per un oggetto Salesforce specifico.
    Usa questo tool quando non sei sicuro di quali campi esistono per un oggetto Salesforce prima di fare una query.
    
    Input: Nome dell'oggetto Salesforce (es. 'Account', 'Contact', 'Opportunity', 'Lead')
    Output: Lista dei campi con tipo e descrizione
    """

    def _run(self, object_name: str) -> str:
        """Descrive l'oggetto Salesforce."""
        client = get_mcp_client()
        if client is None or not client.connected:
            return "Server Salesforce MCP non disponibile."

        return client.call_tool("describe_object", object_name=object_name)

    async def _arun(self, object_name: str) -> str:
        """Versione async."""
        return self._run(object_name)


class GetSalesforceObjectsListTool(BaseTool):
    """Tool per elencare tutti gli oggetti Salesforce disponibili."""

    name: str = "get_salesforce_objects_list"
    description: str = """
    Restituisce la lista di tutti gli oggetti Salesforce disponibili nell'organizzazione.
    Usa questo tool quando l'utente vuole sapere quali entità può interrogare in Salesforce,
    o quando non sei sicuro del nome esatto di un oggetto.
    
    Input: Nessuno (lascia vuoto o usa una stringa vuota)
    Output: Lista degli oggetti Salesforce standard e custom disponibili
    """

    def _run(self, query: str = "") -> str:
        """Elenca gli oggetti Salesforce."""
        client = get_mcp_client()
        if client is None or not client.connected:
            return "Server Salesforce MCP non disponibile."

        return client.call_tool("get_salesforce_objects_list")

    async def _arun(self, query: str = "") -> str:
        """Versione async."""
        return self._run(query)


def get_salesforce_tools() -> List[BaseTool]:
    """
    Restituisce la lista di tutti i tool Salesforce disponibili.
    Se il server MCP non è disponibile, restituisce una lista vuota.
    """
    if not MCP_AVAILABLE:
        print("⚠️  MCP libraries not available. Salesforce tools disabled.", file=sys.stderr)
        return []

    client = get_mcp_client()
    if client is None or not client.connected:
        print("⚠️  Salesforce MCP server not available. Running in CSV-only mode.", file=sys.stderr)
        return []

    return [
        QuerySalesforceTool(),
        DescribeSalesforceObjectTool(),
        GetSalesforceObjectsListTool()
    ]
