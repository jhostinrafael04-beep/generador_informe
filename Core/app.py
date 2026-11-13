import socket
import requests
import uvicorn
from core.configuracion import inicializar_entorno, registrar_evento
from core.actualizador import verificar_y_actualizar
from servidor.api import app

def obtener_ip_local() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def verificar_ollama():
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=5)
        r.raise_for_status()
        modelos = [m["name"] for m in r.json().get("models", [])]
        print(f"[OK] Ollama conectado. Modelos disponibles: {', '.join(modelos)}")
        
        if not any("llama3" in m for m in modelos):
            print("[ADVERTENCIA] Falta 'llama3'. Ejecuta en tu PC: ollama pull llama3")
        if not any("moondream" in m for m in modelos):
            print("[ADVERTENCIA] Falta 'moondream'. Ejecuta en tu PC: ollama pull moondream")
            
    except Exception:
        print("[ERROR] No se detecto Ollama en http://localhost:11434.")
        print("        Abre Ollama en tu PC antes de generar informes.")

def iniciar_aplicacion():
    print("==========================================================")
    print("   GENERADOR LOCAL DE INFORMES DE LABORATORIO (.panal/)   ")
    print("==========================================================")
    
    inicializar_entorno()
    verificar_y_actualizar()
    verificar_ollama()
    
    ip_local = obtener_ip_local()
    print(f"\n[PC]      Abre en tu navegador: http://localhost:8000/app")
    print(f"[CELULAR] Abre en tu navegador: http://{ip_local}:8000/app\n")
    
    registrar_evento("sistema", f"Servidor iniciado en http://{ip_local}:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)

if __name__ == "__main__":
    iniciar_aplicacion()
