import json
import os
import subprocess
import re
import socket
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

ARQUIVO_AUTORIZADOS = 'autorizados.json'
ARQUIVO_RELATORIO = 'relatorio_diario.json'

# ==========================================
# 1. MÓDULO DE VARREDURA ATIVA (O Radar)
# ==========================================
def pegar_meu_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        return s.getsockname()[0]
    finally:
        s.close()

def disparar_pulso(ip):
    subprocess.run(['ping', '-n', '1', '-w', '300', ip], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def escanear_rede_real():
    meu_ip = pegar_meu_ip()
    base = ".".join(meu_ip.split('.')[:-1]) + "."
    ips = [f"{base}{i}" for i in range(1, 255)]
    
    print("📡 Emitindo pulso de detecção perimetral... (Aguarde 4s)")
    with ThreadPoolExecutor(max_workers=50) as executor:
        executor.map(disparar_pulso, ips)
        
    resultado = subprocess.run(['arp', '-a'], capture_output=True, text=True)
    dispositivos = re.findall(r"(?P<ip>\d+\.\d+\.\d+\.\d+)\s+(?P<mac>[0-9a-fA-F-]+)\s+", resultado.stdout)
    
    lista = []
    for ip, mac in dispositivos:
        if ip.startswith("224.") or ip.endswith(".255") or ip == meu_ip:
            continue
        mac_fmt = mac.replace('-', ':').upper()
        try:
            nome = socket.gethostbyaddr(ip)[0]
        except socket.herror:
            nome = "Dispositivo sem nome"
        lista.append({"ip": ip, "mac": mac_fmt, "nome": nome})
    return lista

# ==========================================
# 2. MÓDULO DE AUDITORIA E LOG (O Cérebro)
# ==========================================
def registrar_evento(tipo, detalhe):
    if not os.path.exists(ARQUIVO_RELATORIO):
        eventos = []
    else:
        with open(ARQUIVO_RELATORIO, 'r', encoding='utf-8') as f:
            try:
                eventos = json.load(f)
            except:
                eventos = []

    eventos.append({
        "hora": datetime.now().strftime("%H:%M"),
        "tipo": tipo,
        "detalhe": detalhe
    })

    with open(ARQUIVO_RELATORIO, 'w', encoding='utf-8') as f:
        json.dump(eventos, f, indent=2, ensure_ascii=False)

def auditar_dispositivos(lista_detectada):
    if not os.path.exists(ARQUIVO_AUTORIZADOS):
        print("⚠️ Arquivo autorizados.json não existe!")
        return

    with open(ARQUIVO_AUTORIZADOS, 'r', encoding='utf-8') as f:
        whitelist = json.load(f)

    print("\n🛡️ INICIANDO TRIAGEM DE PERÍMETRO...")
    print("-" * 65)

    for dev in lista_detectada:
        mac = dev['mac']
        nome = dev['nome']

        if mac in whitelist:
            print(f"  🟢 [CONHECIDO] {whitelist[mac]} (IP: {dev['ip']})")
            continue

        reconhecido_por_nome = False
        for mac_salvo, nome_salvo in whitelist.items():
            if nome.lower() in nome_salvo.lower() or nome_salvo.lower() in nome.lower():
                print(f"  🟡 [MAC DINÂMICO] Reconhecido pelo nome '{nome_salvo}'")
                reconhecido_por_nome = True
                break

        if reconhecido_por_nome:
            continue

        alerta = f"Aparelho invasor detectado: '{nome}' no IP {dev['ip']}"
        print(f"  🔴 [ALERTA INTRUSO!] {alerta}")
        registrar_evento("Segurança", alerta)

    print("-" * 65)

def gerar_texto_para_alexa():
    """Lê os logs de segurança e internet e monta o relatório falado"""
    from velocidade import testar_latencia_ping
    
    net_atual = testar_latencia_ping()
    resposta = "Olá Arthur! Aqui está o diagnóstico do Vigia de Rede. "
    
    if net_atual["status"] == "OFFLINE":
        resposta += "Atenção: Sua internet está completamente fora do ar neste momento. "
    else:
        resposta += f"Sua conexão atual está {net_atual['status']} com latência de {net_atual['latencia']} milissegundos. "

    if os.path.exists("cache_internet.json"):
        with open("cache_internet.json", "r") as f:
            cache = json.load(f)
        resposta += f"No último teste de banda realizado às {cache['timestamp']}, sua velocidade de download estava em {int(cache['download'])} mega bps. "

    if os.path.exists(ARQUIVO_RELATORIO):
        with open(ARQUIVO_RELATORIO, 'r', encoding='utf-8') as f:
            eventos = json.load(f)
        intrusos = [e for e in eventos if e["tipo"] == "Segurança"]
        if intrusos:
            resposta += f"O perímetro registrou {len(intrusos)} alertas de aparelhos desconhecidos hoje. "
        else:
            resposta += "Nenhum intruso foi detectado na sua rede nas últimas horas. "
    else:
        resposta += "Nenhum intruso foi detectado hoje. "

    resposta += "Deseja que eu execute um novo teste completo de velocidade agora?"
    return resposta

if __name__ == "__main__":
    dispositivos_agora = escanear_rede_real()
    auditar_dispositivos(dispositivos_agora)