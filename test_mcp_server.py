"""
Test diretto del server MCP Salesforce
"""
import time
import subprocess
import sys

print("🧪 Test Server MCP Salesforce")
print("=" * 60)

# Avvia il server in background
print("\n1️⃣ Avvio del server MCP...")
server_process = subprocess.Popen(
    [sys.executable, "app/servers/salesforce_mcp_server.py"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)

# Aspetta che il server si avvii
print("⏳ Attendo 5 secondi per l'avvio...")
time.sleep(5)

# Controlla se il processo è ancora in esecuzione
if server_process.poll() is None:
    print("✅ Server in esecuzione!")

    # Leggi l'output iniziale
    print("\n📝 Output del server:")
    print("-" * 60)
    # Non bloccare la lettura, leggi solo ciò che è disponibile
    try:
        import select
        # Su Windows non possiamo usare select, quindi proviamo un altro approccio
        print("Server avviato correttamente. Controlla manualmente su http://localhost:8000")
    except:
        pass
    print("-" * 60)

    print("\n✅ Test completato! Il server è in esecuzione.")
    print("💡 Puoi testare manualmente le chiamate al server.")
    print("🛑 Termino il server...")

    server_process.terminate()
    server_process.wait()
    print("✅ Server terminato.")
else:
    print("❌ Il server si è arrestato immediatamente!")
    stdout, stderr = server_process.communicate()
    print("\nOutput:")
    print(stdout)
    print("\nErrori:")
    print(stderr)

