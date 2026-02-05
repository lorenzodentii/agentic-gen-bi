"""
Test Script per verificare l'architettura multi-agente
"""
import sys
import os

# Aggiungi la root del progetto al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("TEST ARCHITETTURA MULTI-AGENTE")
print("=" * 60)

print("\n1. Test import moduli...")
try:
    from app.agents.logistic_agent import create_logistic_agent
    print("   ✅ Logistic Agent importato")
except Exception as e:
    print(f"   ❌ Errore import Logistic Agent: {e}")
    sys.exit(1)

try:
    from app.agents.historical_sales_agent import create_historical_sales_agent
    print("   ✅ Historical Sales Agent importato")
except Exception as e:
    print(f"   ❌ Errore import Historical Sales Agent: {e}")
    sys.exit(1)

try:
    from app.agents.salesforce_agent import create_salesforce_agent
    print("   ✅ Salesforce Agent importato")
except Exception as e:
    print(f"   ❌ Errore import Salesforce Agent: {e}")
    sys.exit(1)

try:
    from app.agents.orchestrator_agent import OrchestratorAgent
    print("   ✅ Orchestrator Agent importato")
except Exception as e:
    print(f"   ❌ Errore import Orchestrator Agent: {e}")
    sys.exit(1)

try:
    from app.agents.sales_agent import create_sales_agent
    print("   ✅ Sales Agent (wrapper) importato")
except Exception as e:
    print(f"   ❌ Errore import Sales Agent: {e}")
    sys.exit(1)

print("\n2. Test creazione Logistic Agent...")
try:
    logistic_agent = create_logistic_agent()
    print("   ✅ Logistic Agent creato con successo")
except Exception as e:
    print(f"   ❌ Errore creazione Logistic Agent: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n3. Test creazione Historical Sales Agent...")
try:
    historical_sales_agent = create_historical_sales_agent()
    print("   ✅ Historical Sales Agent creato con successo")
except Exception as e:
    print(f"   ❌ Errore creazione Historical Sales Agent: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n3. Test creazione Salesforce Agent...")
try:
    sf_agent = create_salesforce_agent()
    print("   ✅ Salesforce Agent creato con successo")
    sf_available = True
except Exception as e:
    print(f"   ⚠️  Salesforce Agent non disponibile (normale se MCP non in esecuzione): {e}")
    sf_agent = None
    sf_available = False

print("\n4. Test creazione Orchestrator Agent...")
try:
    orchestrator = OrchestratorAgent(logistic_agent, historical_sales_agent, sf_agent)
    print("   ✅ Orchestrator Agent creato con successo")
except Exception as e:
    print(f"   ❌ Errore creazione Orchestrator Agent: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n5. Test creazione Sales Agent (wrapper completo)...")
try:
    sales_agent = create_sales_agent()
    print("   ✅ Sales Agent (wrapper) creato con successo")
except Exception as e:
    print(f"   ❌ Errore creazione Sales Agent: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 60)
print("✅ TUTTI I TEST COMPLETATI CON SUCCESSO!")
print("=" * 60)
print("\nRiepilogo:")
print(f"  - CSV Agent: Disponibile")
print(f"  - Salesforce Agent: {'Disponibile' if sf_available else 'Non disponibile (MCP non in esecuzione)'}")
print(f"  - Orchestrator Agent: Disponibile")
print(f"  - Sales Agent Wrapper: Disponibile")
print("\n🎉 L'architettura multi-agente è pronta!")

