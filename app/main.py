import os
import sys
from dotenv import load_dotenv
from app.agents.sales_agent import create_sales_agent

# Carica variabili d'ambiente dal file .env nella root del progetto
# Risaliamo di due livelli da app/main.py (se eseguito come modulo) o gestiamo il path relativo
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, '.env'))

def main():
    print("--- Demo Chatbot Vendite ---")
    print("Inizializzazione agente...")

    try:
        sales_agent = create_sales_agent()
        print("Agente pronto! Fai una domanda sui dati di vendita (o scrivi 'exit' per uscire).")
    except ValueError as e:
        print(f"Errore di configurazione: {e}")
        print("Assicurati di aver impostato OPENAI_API_KEY nel file .env")
        return
    except Exception as e:
        print(f"Errore imprevisto durante l'inizializzazione: {e}")
        return

    # ID thread per la sessione corrente (in una app reale sarebbe unico per utente/sessione)
    thread_id = "cli_session_1"
    chat_history = []

    while True:
        try:
            user_input = input("\nTu: ")
            if user_input.lower() in ['exit', 'quit', 'esci']:
                print("Arrivederci!")
                break

            if not user_input.strip():
                continue

            print("Agente sta pensando...")
            # Chiamata al metodo run del nuovo SalesAgent
            response = sales_agent.run(query=user_input, chat_history=chat_history, thread_id=thread_id)
            print(f"Agente: {response}")

            # Aggiorna la history locale (opzionale se usiamo solo thread_id, ma utile per UI)
            chat_history.append(("human", user_input))
            chat_history.append(("ai", response))

        except KeyboardInterrupt:
            print("\nInterrotto dall'utente.")
            break
        except Exception as e:
            print(f"Si è verificato un errore: {e}")

if __name__ == "__main__":
    main()

