import os
import sys
from flask import Flask, render_template, request, jsonify, send_from_directory
from dotenv import load_dotenv

# Aggiungi la root del progetto al path per importare app
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from app.agents.sales_agent import create_sales_agent

# Carica variabili d'ambiente
load_dotenv(os.path.join(BASE_DIR, '.env'))

app = Flask(__name__)

# Inizializza l'agente (una sola volta all'avvio o per sessione - qui semplificato)
# In produzione useremmo sessioni utente reali
try:
    sales_agent = create_sales_agent()
    print("Agente inizializzato correttamente.")
except Exception as e:
    print(f"Errore inizializzazione agente: {e}")
    sales_agent = None

# Store chat history in memory (simple version, not thread-safe for multiple users)
# In a real app, use a database or session storage
chat_histories = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    if not sales_agent:
        return jsonify({'error': 'Agente non disponibile'}), 500

    data = request.json
    user_message = data.get('message')
    session_id = request.remote_addr # Simple session ID based on IP for demo

    if not user_message:
        return jsonify({'error': 'Messaggio vuoto'}), 400

    # Recupera o inizializza la history per questa sessione
    if session_id not in chat_histories:
        chat_histories[session_id] = []

    history = chat_histories[session_id]

    try:
        # Esegui l'agente
        response = sales_agent.run(
            query=user_message,
            chat_history=history,
            thread_id=session_id
        )

        # Aggiorna history
        history.append(("human", user_message))
        history.append(("ai", response))

        return jsonify({'response': response})
    except Exception as e:
        print(f"Errore durante l'esecuzione dell'agente: {e}")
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

