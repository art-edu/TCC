import subprocess
import re
import socket
from concurrent.futures import ThreadPoolExecutor

def pegar_meu_ip_local():
    """Truque à prova de balas para descobrir o IP real do seu PC na rede"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
    finally:
        s.close()
    return ip

def disparar_pulso(ip):
    """Manda 1 único pacote de ping bem rápido (espera no máx 300ms)"""
    subprocess.run(['ping', '-n', '1', '-w', '300', ip], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def acordar_a_rede_inteira():
    meu_ip = pegar_meu_ip_local()
    base_rede = ".".join(meu_ip.split('.')[:-1]) + "."  # Ex: vira '192.168.1.'
    
    print(f"📢 Disparando 254 pulsos de despertar na rede {base_rede}X... (Aguarde 4 segundos)")
    todos_os_ips = [f"{base_rede}{i}" for i in range(1, 255)]
    
    # Usa 50 'trabalhadores' simultâneos para pingar os 254 IPs rápido
    with ThreadPoolExecutor(max_workers=50) as executor:
        executor.map(disparar_pulso, todos_os_ips)

def descobrir_aparelhos():
    # 1. Primeiro acorda todo mundo
    acordar_a_rede_inteira()
    
    # 2. Agora sim lê o caderninho do Windows
    print("🔍 Lendo a tabela ARP atualizada...")
    resultado = subprocess.run(['arp', '-a'], capture_output=True, text=True)
    
    dispositivos = re.findall(r"(?P<ip>\d+\.\d+\.\d+\.\d+)\s+(?P<mac>[0-9a-fA-F-]+)\s+", resultado.stdout)
    lista_limpa = []
    
    for ip, mac in dispositivos:
        if ip.startswith("224.") or ip.endswith(".255"):
            continue
            
        mac_formatado = mac.replace('-', ':').upper()
        
        try:
            nome = socket.gethostbyaddr(ip)[0]
        except socket.herror:
            nome = "Dispositivo sem nome"
            
        lista_limpa.append({"ip": ip, "mac": mac_formatado, "nome": nome})
        
    return lista_limpa

if __name__ == "__main__":
    encontrados = descobrir_aparelhos()
    print("\n" + "="*70)
    for d in encontrados:
        print(f"🖥️ Nome: {d['nome'][:22]:<22} | 🌐 IP: {d['ip']:<15} | 🏷️ MAC: {d['mac']}")
    print("="*70)