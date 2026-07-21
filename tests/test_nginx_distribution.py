import urllib.request
import re
from collections import Counter

def test_distribution(num_requests=60):
    print(f"[*] Enviando {num_requests} peticiones a NGINX en http://localhost/login...")
    counts = Counter()
    
    for i in range(1, num_requests + 1):
        try:
            req = urllib.request.Request("http://localhost/login", headers={"User-Agent": "DistriTest/1.0"})
            with urllib.request.urlopen(req, timeout=5) as response:
                html = response.read().decode('utf-8')
                # Extract node name from footer
                match = re.search(r'id="node-name-display">([^<]+)</strong>', html)
                if match:
                    node = match.group(1).strip()
                    counts[node] += 1
                else:
                    counts['desconocido'] += 1
        except Exception as e:
            counts[f'error ({str(e)})'] += 1

    print("\n[+] RESULTADOS DEL BALANCEO POR PESOS (3:2:1):")
    print("---------------------------------------------")
    total = sum(counts.values())
    for node, count in sorted(counts.items()):
        pct = (count / total) * 100 if total > 0 else 0
        print(f"  * {node}: {count} peticiones ({pct:.1f}%)")

    print("\n[=] Esperado aproximado para pesos 3:2:1:")
    print("  * nodo1 (peso 3): ~50.0% (aprox 30 peticiones)")
    print("  * nodo2 (peso 2): ~33.3% (aprox 20 peticiones)")
    print("  * nodo3 (peso 1): ~16.7% (aprox 10 peticiones)")

if __name__ == '__main__':
    test_distribution(60)
