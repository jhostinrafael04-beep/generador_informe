import sys
import os
from pathlib import Path

# Asegura que la raiz del proyecto siempre este en la ruta de busqueda de Python
if getattr(sys, 'frozen', False):
    ruta_raiz = Path(sys._MEIPASS)
else:
    ruta_raiz = Path(__file__).resolve().parent

if str(ruta_raiz) not in sys.path:
    sys.path.insert(0, str(ruta_raiz))

from core.app import iniciar_aplicacion

if __name__ == "__main__":
    iniciar_aplicacion()
