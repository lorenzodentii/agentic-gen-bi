import requests

BASE_URL = "http://127.0.0.1:8000"

# Prova l'endpoint root o di health
try:
    response = requests.get(f"{BASE_URL}/")
    print("Root endpoint:", response.status_code, response.text)
except Exception as e:
    print("Errore:", e)

# Prova endpoint SSE standard
try:
    response = requests.get(f"{BASE_URL}/sse")
    print("SSE endpoint:", response.status_code)
except Exception as e:
    print("Errore:", e)
