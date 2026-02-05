# Ristrutturazione Multi-Agente Completata ✅

## Architettura Implementata

### 1. **CSV Agent** (`app/agents/csv_agent.py`)
- Specializzato nell'analisi del dataset CSV locale storico
- Tool disponibili:
  - `get_dataset_schema`: Schema del dataset
  - `get_unique_values`: Valori unici per colonne
  - `get_sample_data`: Campione di righe
  - `execute_pandas_query`: Esecuzione codice pandas

### 2. **Salesforce Agent** (`app/agents/salesforce_agent.py`)
- Specializzato nelle query Salesforce CRM via MCP Server
- Tool disponibili (dinamici via MCP):
  - `query_salesforce`: Query SOQL
  - `describe_salesforce_object`: Descrizione oggetti
  - `get_salesforce_objects_list`: Lista oggetti disponibili
- **Gestione MCP**: 
  - Usa `stdio_client` che avvia automaticamente il server MCP
  - Sessione persistente con singleton pattern
  - Compatibile con Flask grazie a wrapper sincroni

### 3. **Orchestrator Agent** (`app/agents/orchestrator_agent.py`)
- Coordina CSV Agent e Salesforce Agent
- Decide quale agente usare in base alla domanda
- Tool disponibili:
  - `query_csv_agent`: Delega al CSV Agent
  - `query_salesforce_agent`: Delega al Salesforce Agent
  - `generate_sales_chart`: Genera grafici
  - `generate_pdf_report`: Crea report PDF scaricabili
- **Logica decisionale**:
  - Domande su storico/trend → CSV Agent
  - Domande su Account/Opportunity/Lead → Salesforce Agent
  - Può combinare entrambi gli agenti

### 4. **API Flask** (`app/api.py`)
- **Modificato** per connettersi direttamente all'orchestratore
- **NON** avvia più il server MCP manualmente
- Il server MCP viene avviato automaticamente da `stdio_client` quando necessario
- Endpoint:
  - `POST /api/chat`: Invia query all'orchestratore
  - `GET /charts/<filename>`: Serve grafici generati
  - `GET /downloads/reports/<filename>`: Serve report PDF

## Flusso di Esecuzione

```
1. Utente → POST /api/chat
2. API Flask → Orchestrator Agent
3. Orchestrator analizza la domanda
4. Orchestrator delega a:
   - CSV Agent (per dati storici)
   - Salesforce Agent (per dati CRM live, avvia MCP automaticamente)
   - Entrambi (se necessario)
5. Agenti restituiscono dati all'Orchestrator
6. Orchestrator usa tool di visualizzazione:
   - generate_sales_chart (grafici)
   - generate_pdf_report (PDF)
7. Orchestrator formatta risposta HTML
8. API Flask → Utente
```

## Modifiche Principali

### Prima (Architettura Monolitica)
```
User → API → SalesAgent (con tutti i tool mischiati)
```

### Dopo (Architettura Multi-Agente)
```
User → API → Orchestrator → CSV Agent
                          → Salesforce Agent (avvia MCP via stdio)
                          → Tool Visualizzazione
```

## Vantaggi

1. **Separazione delle responsabilità**: Ogni agente ha un compito specifico
2. **Manutenibilità**: Modifiche isolate per CSV o Salesforce
3. **Scalabilità**: Facile aggiungere nuovi agenti
4. **Gestione MCP corretta**: `stdio_client` avvia automaticamente il server
5. **Fallback graceful**: Se Salesforce non disponibile, usa solo CSV Agent

## Come Avviare

### Metodo 1: Solo API Flask (Consigliato)
```bash
cd C:\Users\lollo\PycharmProjects\agentic-gen-bi
python app/api.py
```
Il server MCP Salesforce verrà avviato automaticamente quando necessario.

### Metodo 2: Con CLI interattiva
```bash
cd C:\Users\lollo\PycharmProjects\agentic-gen-bi
python app/main.py
```

## File Rimossi/Deprecati

- **`app/agents/sales_agent.py`**: Ora è solo un wrapper legacy mantenuto per compatibilità
  - Si può rimuovere completamente se si modificano gli import
- **`start_servers.py`**: Non più necessario
- **`app/tools/salesforce_tools.py`**: Tool Salesforce ora gestiti via MCP

## Test

Per testare l'architettura:
```bash
python test_architecture.py
```

## Note Tecniche

### Gestione Asincrona MCP
- `stdio_client` crea un subprocess per il server MCP
- La comunicazione avviene tramite stdin/stdout
- `asyncio.run()` wrapper per rendere compatibile con Flask
- Sessione singleton per riutilizzo connessione

### Prompt Engineering
- **CSV Agent**: Prompt focalizzato su pandas e filtri testuali
- **Salesforce Agent**: Prompt con best practices SOQL (LIKE, DESC NULLS LAST)
- **Orchestrator**: Prompt con logica decisionale e formattazione HTML

### Formato Output
- Sub-agenti restituiscono dati in formato semplice (JSON/testo)
- Orchestrator si occupa della formattazione HTML finale
- Tutti gli importi con simbolo € (1.234,56€)
- Tabelle HTML per dati strutturati

