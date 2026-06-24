import json
import os
import subprocess
import re
from datetime import datetime
import speedtest  # <--- O convite VIP que o Python estava cobrando!

VELOCIDADE_MINIMA_MBPS = 30.0  
LATENCIA_MAXIMA_MS = 100       
ARQUIVO_CACHE_NET = "cache_internet.json"

def testar_latencia_ping(host="8.8.8.8"):
    """Manda um ping leve para o DNS do Google para ver a latência atual"""
    try:
        resultado = subprocess.run(['ping', '-n', '3', host], capture_output=True, text=True, timeout=5)
        saida = resultado.stdout
        
        if "Enviados = 3, Recebidos = 0" in saida or resultado.returncode != 0:
            return {"status": "OFFLINE", "latencia": 0}
            
        busca = re.search(r"M[eé]dia = (?P<avg>\d+)ms", saida)
        latencia = int(busca.group('avg')) if busca else 20
        
        status = "LENTA" if latencia > 100 else "ESTÁVEL"
        return {"status": status, "latencia": latencia}
    except:
        return {"status": "OFFLINE", "latencia": 0}

def rodar_speedtest_pesado():
    """Roda o teste de velocidade e notifica se houver anomalia ou lentidão severa"""
    from detector import registrar_evento 
    
    print("⏳ Medindo a velocidade da internet (Isso pode levar cerca de 30 segundos)...")
    try:
        st = speedtest.Speedtest(secure=True)
        st.get_best_server()
        
        download_bps = st.download()
        upload_bps = st.upload()
        
        download_mbps = round(download_bps / 1000000, 2)
        upload_mbps = round(upload_bps / 1000000, 2)
        latencia_ms = int(st.results.ping)
        
        dados = {
            "timestamp": datetime.now().strftime("%H:%M"),
            "download": download_mbps,
            "upload": upload_mbps
        }
        
        with open(ARQUIVO_CACHE_NET, 'w') as f:
            json.dump(dados, f)
            
        print(f"✅ Sucesso! Download: {download_mbps} Mbps | Upload: {upload_mbps} Mbps | Ping: {latencia_ms}ms")
        
        # --- BLOCOS DE AUDITORIA DE PERFORMANCE ---
        if download_mbps < VELOCIDADE_MINIMA_MBPS:
            alerta_vel = f"Lentidão extrema detectada! Download de apenas {download_mbps} mega (Abaixo do limiar de {VELOCIDADE_MINIMA_MBPS}M)."
            print(f"⚠️ [ALERTA] {alerta_vel}")
            registrar_evento("Conectividade", alerta_vel)
            
        if latencia_ms > LATENCIA_MAXIMA_MS:
            alerta_lat = f"Instabilidade na rota. Latência alta operando em {latencia_ms}ms."
            print(f"⚠️ [ALERTA] {alerta_lat}")
            registrar_evento("Conectividade", alerta_lat)
            
        return dados
        
    except Exception as e:
        print(f"Erro no Speedtest interno: {e}")
        from detector import registrar_evento
        registrar_evento("Conectividade", "Falha crítica ao tentar medir a velocidade da banda.")
        return None