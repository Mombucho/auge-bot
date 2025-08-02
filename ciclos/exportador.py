# exportador.py

import csv
from typing import List, Dict, Tuple
from modulo_ciclo import Evento

# 🔹 Exportar ciclos detectados
def exportar_ciclos_a_csv(
    ciclos: List[List[Evento]],
    ruta: str = "ciclos_detectados.csv"
) -> None:
    cabeceras = ["Ciclo ID", "Posición", "estado", "apuesta", "resultado", "timestamp"]
    with open(ruta, mode='w', newline='', encoding='utf-8') as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(cabeceras)
        for i, ciclo in enumerate(ciclos):
            for j, evento in enumerate(ciclo):
                fila = [i, j, evento.estado, evento.apuesta, evento.resultado, evento.timestamp]
                escritor.writerow(fila)

# 🔹 Exportar conteo de patrones frecuentes
def exportar_frecuencias_a_csv(
    frecuencias: Dict[Tuple, int],
    ruta: str = "frecuencias_de_ciclos.csv"
) -> None:
    with open(ruta, mode='w', newline='', encoding='utf-8') as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["Patrón", "Frecuencia"])
        for patron, conteo in frecuencias.items():
            escritor.writerow([str(patron), conteo])

# 🔹 Exportar dataset vectorizado IA
def exportar_dataset_vectorizado(
    X: List[List[float]],
    y: List[int],
    ruta: str = "dataset_vectorizado.csv"
) -> None:
    with open(ruta, mode='w', newline='', encoding='utf-8') as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow([f"F{i+1}" for i in range(len(X[0]))] + ["Target"])
        for entrada, salida in zip(X, y):
            escritor.writerow(entrada + [salida])
