"""
Script di avvio per il sistema Multi-Agente con integrazione Salesforce MCP.

Questo script avvia:
1. Il server MCP Salesforce (porta 8000)
2. Il server API Flask (porta 5000)

Entrambi i server girano in parallelo nello stesso processo.
"""
import os
import sys
import time
import threading
import subprocess
from pathlib import Path

# Path del progetto
BASE_DIR = Path(__file__).parent

def run_mcp_server():
    """Avvia il server MCP Salesforce."""
    print("\n" + "=" * 60)
    print("🚀 AVVIO SERVER MCP SALESFORCE")
    print("=" * 60)

    mcp_server_path = BASE_DIR / "app" / "servers" / "salesforce_mcp_server.py"

    try:
        # Avvia il server MCP
        subprocess.run(
            [sys.executable, str(mcp_server_path)],
            check=True
        )
    except KeyboardInterrupt:
        print("\n⚠️  Server MCP interrotto dall'utente")
    except Exception as e:
        print(f"\n❌ Errore nel server MCP: {e}")

def run_flask_server():
    """Avvia il server Flask API."""
    print("\n" + "=" * 60)
    print("🌐 AVVIO SERVER FLASK API")
    print("=" * 60)

    api_path = BASE_DIR / "app" / "api.py"

    # Attendiamo che il server MCP sia pronto
    print("⏳ Attendo 5 secondi per il server MCP...")
    time.sleep(5)

    try:
        # Avvia il server Flask
        subprocess.run(
            [sys.executable, str(api_path)],
            check=True
        )
    except KeyboardInterrupt:
        print("\n⚠️  Server Flask interrotto dall'utente")
    except Exception as e:
        print(f"\n❌ Errore nel server Flask: {e}")

def main():
    """Avvia entrambi i server in parallelo."""
    print("\n" + "=" * 60)
    print("🎯 SISTEMA MULTI-AGENTE CON SALESFORCE MCP")
    print("=" * 60)
    print("\nQuesto script avvierà:")
    print("  1. Server MCP Salesforce (http://localhost:8000)")
    print("  2. Server API Flask (http://localhost:5000)")
    print("\nPremi Ctrl+C per fermare entrambi i server\n")

    # Crea thread per i due server
    mcp_thread = threading.Thread(target=run_mcp_server, daemon=True)
    flask_thread = threading.Thread(target=run_flask_server, daemon=True)

    try:
        # Avvia prima il server MCP
        mcp_thread.start()

        # Avvia il server Flask dopo un breve ritardo
        flask_thread.start()

        # Mantieni il processo principale vivo
        print("\n✅ Entrambi i server sono in esecuzione!")
        print("📌 Premi Ctrl+C per fermarli\n")

        # Loop infinito
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n\n" + "=" * 60)
        print("⚠️  ARRESTO DEI SERVER...")
        print("=" * 60)
        print("\n✅ Server fermati correttamente")
        sys.exit(0)

if __name__ == "__main__":
    main()

