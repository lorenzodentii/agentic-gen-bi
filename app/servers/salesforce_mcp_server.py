"""
Salesforce MCP Server
Espone le funzionalità di Salesforce come tools MCP per gli agenti AI.
"""
import os
import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from simple_salesforce import Salesforce
from typing import Optional
import sys

# Carica variabili d'ambiente
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(BASE_DIR, '.env'))

# Inizializziamo il server MCP con FastMCP
mcp = FastMCP("SalesforceModule")

# Cache per la connessione Salesforce (per evitare riconnessioni multiple)
_sf_connection: Optional[Salesforce] = None

def get_sf_connection():
    """
    Ottiene o crea la connessione Salesforce usando OAuth Password Flow.
    Usa credenziali dal file .env.
    """
    global _sf_connection

    if _sf_connection is not None:
        return _sf_connection

    try:
        # Recupero credenziali
        username = os.getenv("SALESFORCE_USERNAME")
        password = os.getenv("SALESFORCE_PASSWORD")
        security_token = os.getenv("SALESFORCE_SECURITY_TOKEN", "")
        consumer_key = os.getenv("SALESFORCE_CONSUMER_KEY")
        consumer_secret = os.getenv("SALESFORCE_CONSUMER_SECRET")

        if not all([username, password, consumer_key, consumer_secret]):
            raise ValueError("Credenziali Salesforce mancanti nel file .env (username, password, consumer_key, consumer_secret)")

        print(f"🔌 Connessione a Salesforce come {username}...", file=sys.stderr)

        # Concatena password e token
        full_password = password + security_token if security_token else password

        # Payload per OAuth Password Flow
        payload = {
            'grant_type': 'password',
            'client_id': consumer_key,
            'client_secret': consumer_secret,
            'username': username,
            'password': full_password
        }

        # Richiesta token OAuth
        auth_url = "https://login.salesforce.com/services/oauth2/token"
        print(f"   → Richiesta token OAuth...", file=sys.stderr)

        response = requests.post(auth_url, data=payload, timeout=10)

        if not response.ok:
            error_msg = f"Errore HTTP durante autenticazione OAuth: {response.status_code}"
            error_msg += f"\nDettagli: {response.text}"
            print(f"❌ {error_msg}", file=sys.stderr)
            raise RuntimeError(error_msg)

        response.raise_for_status()

        # Estrazione token e instance URL
        auth_data = response.json()
        access_token = auth_data['access_token']
        instance_url = auth_data['instance_url']

        print(f"   ✅ Token OAuth ottenuto! Instance: {instance_url}", file=sys.stderr)

        # Inizializza Salesforce con il token
        _sf_connection = Salesforce(
            instance_url=instance_url,
            session_id=access_token
        )

        print("✅ Connesso a Salesforce con successo!", file=sys.stderr)
        return _sf_connection

    except requests.exceptions.HTTPError as e:
        error_msg = f"Errore HTTP durante autenticazione OAuth: {e}"
        print(f"❌ {error_msg}", file=sys.stderr)
        raise RuntimeError(error_msg)
    except Exception as e:
        print(f"❌ Errore di connessione a Salesforce: {str(e)}", file=sys.stderr)
        raise RuntimeError(f"Errore di connessione a Salesforce: {str(e)}")

@mcp.tool()
def query_salesforce(soql_query: str) -> str:
    """
    Esegue una query SOQL (Salesforce Object Query Language) per trovare dati.

    Args:
        soql_query: Query SOQL da eseguire. Esempio: "SELECT Name, Email FROM Contact LIMIT 5"

    Returns:
        Stringa JSON con i record trovati

    Esempi di query utili:
    - Account: "SELECT Id, Name, Type, Industry, AnnualRevenue FROM Account LIMIT 10"
    - Opportunity: "SELECT Id, Name, StageName, Amount, CloseDate FROM Opportunity WHERE StageName = 'Closed Won'"
    - Contact: "SELECT Id, FirstName, LastName, Email, Account.Name FROM Contact LIMIT 10"
    - Lead: "SELECT Id, FirstName, LastName, Company, Status FROM Lead WHERE Status = 'Open'"
    """
    print(f"\n[SALESFORCE TOOL] 🔍 query_salesforce chiamato", file=sys.stderr)
    print(f"[SALESFORCE TOOL] 📝 Query ricevuta: {soql_query}", file=sys.stderr)

    try:
        print(f"[SALESFORCE TOOL] 🔌 Ottenimento connessione Salesforce...", file=sys.stderr)
        sf = get_sf_connection()
        print(f"[SALESFORCE TOOL] ✅ Connessione ottenuta!", file=sys.stderr)
    except Exception as conn_error:
        error_msg = f"❌ ERRORE CONNESSIONE: {str(conn_error)}"
        print(f"[SALESFORCE TOOL] {error_msg}", file=sys.stderr)
        return error_msg

    try:
        print(f"[SALESFORCE TOOL] ⚙️  Esecuzione query...", file=sys.stderr)

        # Eseguiamo la query
        results = sf.query_all(soql_query)
        print(f"[SALESFORCE TOOL] ✅ Query eseguita con successo!", file=sys.stderr)

        # Estraiamo i record puliti (rimuoviamo i metadati 'attributes')
        records = results.get('records', [])
        print(f"[SALESFORCE TOOL] 📊 Record grezzi trovati: {len(records)}", file=sys.stderr)

        # Puliamo i record dai metadati interni di Salesforce
        cleaned_records = []
        for record in records:
            cleaned = {k: v for k, v in record.items() if k != 'attributes'}
            cleaned_records.append(cleaned)

        print(f"[SALESFORCE TOOL] 🧹 Record puliti: {len(cleaned_records)}", file=sys.stderr)
        print(f"[SALESFORCE TOOL] 📦 Dati da restituire: {cleaned_records[:2]}...", file=sys.stderr)  # Primi 2 per debug

        # Restituiamo una rappresentazione leggibile
        if not cleaned_records:
            result = "Nessun record trovato con questa query."
            print(f"[SALESFORCE TOOL] ⚠️  {result}", file=sys.stderr)
            return result

        result = str(cleaned_records)
        print(f"[SALESFORCE TOOL] ✅ Restituzione {len(result)} caratteri di dati", file=sys.stderr)
        return result

    except Exception as e:
        error_msg = f"❌ ERRORE QUERY: {type(e).__name__}: {str(e)}"
        print(f"[SALESFORCE TOOL] {error_msg}", file=sys.stderr)
        import traceback
        print(f"[SALESFORCE TOOL] 📋 Traceback completo:", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        return error_msg

@mcp.tool()
def describe_object(object_name: str) -> str:
    """
    Restituisce la lista dei campi disponibili per un oggetto Salesforce.
    Utile per capire quali campi interrogare prima di fare una query.

    Args:
        object_name: Nome dell'oggetto Salesforce (es. 'Account', 'Contact', 'Opportunity', 'Lead')

    Returns:
        Lista dei campi con nome e tipo

    Oggetti standard comuni:
    - Account: Aziende/clienti
    - Contact: Persone/contatti
    - Opportunity: Opportunità di vendita
    - Lead: Lead di vendita
    - Case: Casi di supporto
    - Product2: Prodotti
    - Order: Ordini
    """
    print(f"\n[SALESFORCE TOOL] 🔍 describe_object chiamato per: {object_name}", file=sys.stderr)

    try:
        sf = get_sf_connection()
        print(f"[SALESFORCE TOOL] ✅ Connessione ottenuta", file=sys.stderr)

        # Otteniamo la descrizione dell'oggetto
        desc = sf.__getattr__(object_name).describe()

        # Estraiamo i campi principali
        fields = []
        for field in desc['fields'][:100]:  # Limitiamo a 100 campi per brevità
            field_info = f"{field['name']} ({field['type']})"
            if field.get('label'):
                field_info += f" - {field['label']}"
            fields.append(field_info)

        result = f"Oggetto '{object_name}' - {desc.get('label', object_name)}\n"
        result += f"Campi disponibili ({len(fields)} mostrati):\n"
        result += "\n".join(f"  • {f}" for f in fields[:50])  # Mostriamo i primi 50

        if len(fields) > 50:
            result += f"\n  ... e altri {len(fields) - 50} campi"

        print(f"[SALESFORCE TOOL] Descrizione completata per {object_name}", file=sys.stderr)
        return result

    except Exception as e:
        error_msg = f"Errore nella descrizione dell'oggetto '{object_name}': {str(e)}"
        print(f"[SALESFORCE TOOL] {error_msg}", file=sys.stderr)
        return error_msg

@mcp.tool()
def get_salesforce_objects_list() -> str:
    """
    Restituisce la lista degli oggetti Salesforce disponibili nell'organizzazione.
    Utile per scoprire quali entità puoi interrogare.

    Returns:
        Lista degli oggetti standard e custom disponibili
    """
    sf = get_sf_connection()

    try:
        print("\n[SALESFORCE TOOL] Fetching available objects...", file=sys.stderr)

        # Otteniamo la lista di tutti gli oggetti
        desc = sf.describe()

        # Separiamo oggetti standard e custom
        standard_objects = []
        custom_objects = []

        for obj in desc['sobjects']:
            obj_name = obj['name']
            obj_label = obj['label']

            if obj['custom']:
                custom_objects.append(f"{obj_name} - {obj_label}")
            else:
                # Filtriamo solo gli oggetti più comuni per gli utenti
                if not obj_name.endswith('__History') and not obj_name.endswith('__Share'):
                    standard_objects.append(f"{obj_name} - {obj_label}")

        result = "OGGETTI SALESFORCE DISPONIBILI\n\n"
        result += f"Oggetti Standard Principali ({len(standard_objects[:30])} mostrati):\n"
        result += "\n".join(f"  • {obj}" for obj in standard_objects[:30])

        if custom_objects:
            result += f"\n\nOggetti Custom ({len(custom_objects)} trovati):\n"
            result += "\n".join(f"  • {obj}" for obj in custom_objects[:20])

        print(f"[SALESFORCE TOOL] Objects list completed", file=sys.stderr)
        return result

    except Exception as e:
        error_msg = f"Errore nel recupero degli oggetti: {str(e)}"
        print(f"[SALESFORCE TOOL] {error_msg}", file=sys.stderr)
        return error_msg

# Entry point per l'avvio del server
if __name__ == "__main__":
    print("=" * 60, file=sys.stderr)
    print("🚀 Avvio Salesforce MCP Server", file=sys.stderr)
    print("=" * 60, file=sys.stderr)

    # Test connessione all'avvio
    try:
        print("\n[INIT] Test connessione Salesforce...", file=sys.stderr)
        get_sf_connection()
        print("[INIT] ✅ Server pronto per ricevere richieste!", file=sys.stderr)
    except Exception as e:
        print(f"\n[INIT] ❌ Impossibile avviare il server: {e}", file=sys.stderr)
        print("[INIT] Verifica le credenziali nel file .env", file=sys.stderr)
        exit(1)

    print("\n[INIT] Press Ctrl+C to stop", file=sys.stderr)
    print("[INIT] In attesa di richieste MCP...\n", file=sys.stderr)

    # Avvia il server MCP in modalità SSE (Server-Sent Events)
    # Nota: FastMCP usa automaticamente la porta 8000 in modalità SSE
    print("[INIT] 🏃 Avvio server in modalità stdio...", file=sys.stderr)
    mcp.run(transport="stdio")
