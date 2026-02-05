# 🤖 Agentic Gen-BI - Sistema Multi-Agente con Salesforce MCP

Sistema di Business Intelligence Agentico con integrazione Salesforce tramite Model Context Protocol (MCP).

## 🎯 Funzionalità

- 📊 **Analisi Dati CSV**: Interroga e analizza dataset di vendita storici
- 📈 **Generazione Grafici**: Crea visualizzazioni dinamiche con matplotlib
- 📄 **Report PDF**: Genera report scaricabili con dati e analisi
- 🔗 **Integrazione Salesforce**: Query in tempo reale su Account, Opportunity, Lead, Contact
- 🧠 **Multi-Agent System**: Combina dati da più fonti in una singola risposta
- 💬 **Interfaccia Chat**: Interagisci con i dati usando linguaggio naturale

## 🚀 Quick Start

### 1. Installazione Dipendenze

```bash
pip install -r requirements.txt
```

### 2. Configurazione

Crea/verifica il file `.env` con le credenziali:

```env
# OpenAI
OPENAI_API_KEY=your_openai_key

# Salesforce (opzionale)
SALESFORCE_CONSUMER_KEY=your_consumer_key
SALESFORCE_CONSUMER_SECRET=your_consumer_secret
SALESFORCE_USERNAME=your_email
SALESFORCE_PASSWORD=your_password
SALESFORCE_SECURITY_TOKEN=your_security_token
```

### 3. Avvio del Sistema

**Opzione A - Script PowerShell (Consigliato):**
```powershell
.\start_dual_servers.ps1
```

**Opzione B - Manuale (2 terminali):**
```bash
# Terminale 1: Server MCP Salesforce
python app\servers\salesforce_mcp_server.py

# Terminale 2: Server Flask API
python app\api.py
```

### 4. Utilizzo

Apri il browser su `http://localhost:5000` e inizia a fare domande!

## 📚 Documentazione

- **[SALESFORCE_INTEGRATION.md](SALESFORCE_INTEGRATION.md)**: Guida completa all'integrazione Salesforce MCP
- **[test_salesforce_integration.py](test_salesforce_integration.py)**: Test di verifica dell'integrazione

## 💬 Esempi di Domande

### Query CSV
```
Per il primo cliente mi faresti vedere i totali del fatturato del 2025 diviso per prodotti?
Ottimo, vorrei scaricare un report con tutti gli ordini di questo cliente
Mi faresti un grafico che mi mostri le zone in cui ordinano di più i miei clienti?
```

### Query Salesforce
```
Mostrami tutti gli Account in Salesforce
Quanti Lead abbiamo con status 'Open'?
Cerca il cliente 'Acme Corporation' in Salesforce
```

### Query Ibride
```
Cerca 'Global Services' in Salesforce e poi mostrami lo storico vendite dal CSV
```

## 🏗️ Architettura

```
Frontend → Flask API → Sales Agent (LangChain)
                       ├─ CSV Tools
                       ├─ Chart Tools
                       ├─ PDF Tools
                       └─ Salesforce Tools → MCP Server → Salesforce CRM
```

## 🔧 Troubleshooting

Esegui il test di diagnostica:
```bash
python test_salesforce_integration.py
```

Verifica i log dei server per eventuali errori.

## 📦 Struttura Progetto

```
agentic-gen-bi/
├── app/
│   ├── agents/         # Sales Agent con LangChain
│   ├── servers/        # Server MCP Salesforce
│   ├── tools/          # Tool per CSV, Chart, PDF, Salesforce
│   ├── api.py          # Flask API server
│   └── main.py         # CLI interface
├── Dataset/            # Dataset CSV di vendita
├── charts/             # Grafici generati
├── static/reports/     # Report PDF generati
├── ui/                 # Frontend web
└── start_dual_servers.ps1  # Script di avvio
```

## 🛠️ Tecnologie

- **LangChain**: Framework per agenti AI
- **OpenAI GPT**: Modello linguistico
- **Flask**: Web server API
- **MCP (Model Context Protocol)**: Integrazione modulare di servizi esterni
- **Simple-Salesforce**: Client Python per Salesforce
- **Pandas**: Analisi dati
- **Matplotlib/Seaborn**: Visualizzazioni
- **ReportLab**: Generazione PDF

---

**Powered by LangChain + MCP + Salesforce**
