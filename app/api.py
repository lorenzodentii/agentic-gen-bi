import os
import sys
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv

# Aggiungi la root del progetto al path per importare app
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from app.agents.logistic_agent import create_logistic_agent
from app.agents.historical_sales_agent import create_historical_sales_agent
from app.agents.salesforce_agent import create_salesforce_agent
from app.agents.orchestrator_agent import OrchestratorAgent

# Carica variabili d'ambiente
load_dotenv(os.path.join(BASE_DIR, '.env'))

app = Flask(__name__)
CORS(app)  # Abilita CORS per tutte le rotte

# Inizializza l'orchestratore
print("\n🚀 Inizializzazione architettura multi-agente...")
print("=" * 60)
try:
    # Crea Logistic Agent
    print("📦 Creazione Logistic Agent...")
    logistic_agent = create_logistic_agent()

    # Crea Historical Sales Agent
    print("📊 Creazione Historical Sales Agent...")
    historical_sales_agent = create_historical_sales_agent()

    # Crea Salesforce Agent (stdio_client avvierà automaticamente il server MCP)
    print("🔷 Creazione Salesforce Agent...")
    print("   (Il server MCP Salesforce verrà avviato automaticamente via stdio)")
    salesforce_agent = None
    try:
        salesforce_agent = create_salesforce_agent()
        print("✅ Salesforce Agent disponibile")
    except Exception as e:
        print(f"⚠️  Salesforce Agent non disponibile: {e}")
        print("   Modalità solo CSV attiva")

    # Crea Orchestrator Agent
    print("🎯 Creazione Orchestrator Agent...")
    orchestrator = OrchestratorAgent(logistic_agent, historical_sales_agent, salesforce_agent)
    print("✅ Orchestratore inizializzato correttamente!")
    print("=" * 60 + "\n")

except Exception as e:
    print(f"❌ Errore inizializzazione orchestratore: {e}")
    import traceback
    traceback.print_exc()
    orchestrator = None

# Store chat history in memory
chat_histories = {}

@app.route('/api/chat', methods=['POST'])
def chat():
    if not orchestrator:
        return jsonify({'error': 'Orchestratore non disponibile'}), 500

    data = request.json
    user_message = data.get('message')
    # Usa il session_id inviato dal client, altrimenti usa l'IP come fallback
    session_id = data.get('session_id')
    if not session_id:
        session_id = f"fallback_{request.remote_addr}"
        print(f"⚠️  Nessun session_id fornito, usando fallback: {session_id}")
    else:
        print(f"📋 Usando session_id: {session_id}")

    if not user_message:
        return jsonify({'error': 'Messaggio vuoto'}), 400

    # Recupera o inizializza la history per questa sessione
    if session_id not in chat_histories:
        chat_histories[session_id] = []
        print(f"✨ Nuova sessione creata: {session_id}")

    history = chat_histories[session_id]

    try:
        # Esegui l'orchestratore
        response = orchestrator.run(
            query=user_message,
            chat_history=history,
            thread_id=session_id
        )

        # Aggiorna history
        history.append(("human", user_message))
        history.append(("ai", response))

        print(f"💬 Sessione {session_id}: {len(history)//2} messaggi totali")

        return jsonify({'response': response})
    except Exception as e:
        print(f"Errore durante l'esecuzione dell'orchestratore: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# Route per servire i grafici generati
@app.route('/charts/<path:filename>')
def serve_charts(filename):
    charts_dir = os.path.join(BASE_DIR, 'charts')
    return send_from_directory(charts_dir, filename)

# Route per servire i report PDF generati
@app.route('/downloads/reports/<path:filename>')
def serve_reports(filename):
    reports_dir = os.path.join(BASE_DIR, 'static', 'reports')
    # as_attachment=True forza il browser a scaricare il file
    return send_from_directory(reports_dir, filename, as_attachment=True)

# Endpoint per ottenere informazioni sulle sessioni attive (per debug)
@app.route('/api/sessions', methods=['GET'])
def get_sessions():
    sessions_info = {
        'total_sessions': len(chat_histories),
        'sessions': {
            session_id: {
                'message_count': len(history) // 2,
                'last_interaction': history[-1][1][:100] if history else None
            }
            for session_id, history in chat_histories.items()
        }
    }
    return jsonify(sessions_info)

if __name__ == '__main__':
    print(f"Avvio server API Flask su http://127.0.0.1:5000")
    app.run(debug=False, port=5000)

