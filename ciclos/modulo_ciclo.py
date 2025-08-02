# modulo_ciclo.py

import csv
from collections import Counter
from typing import List, Callable, Dict, Tuple, Union

# 🔹 Clase base de evento para representar cada ronda
class Evento:
    def __init__(self, estado: str, apuesta: str, resultado: str, timestamp: str = ""):
        self.estado = estado
        self.apuesta = apuesta
        self.resultado = resultado
        self.timestamp = timestamp

# 🔹 Codificadores numéricos para IA
def codificar_estado(estado: str) -> int:
    codigos = {"ROJO": 0, "NEGRO": 1, "VERDE": 2, "ACIERTO": 3, "FALLO": 4, "CERCANO": 5}
    return codigos.get(estado, -1)

def codificar_resultado(resultado: str) -> int:
    codigos = {"GANADO": 1, "PERDIDO": 0, "NEUTRO": 2}
    return codigos.get(resultado, -1)

def vectorizar_evento(evento: Evento) -> List[float]:
    try:
        apuesta_valor = float(evento.apuesta)
    except ValueError:
        apuesta_valor = -1.0
    return [
        codificar_estado(evento.estado),
        apuesta_valor,
        codificar_resultado(evento.resultado)
    ]

# 🔹 Comparación entre eventos
def match_eventos(e1: Evento, e2: Evento, tipo: str = "estado") -> bool:
    if tipo == "estado":
        return e1.estado == e2.estado
    elif tipo == "apuesta":
        return e1.apuesta == e2.apuesta
    elif tipo == "resultado":
        return e1.resultado == e2.resultado
    elif tipo == "mixto":
        return (
            e1.estado == e2.estado and
            e1.apuesta == e2.apuesta and
            e1.resultado == e2.resultado
        )
    return False

# 🔹 Detección de ciclo
def es_ciclo(
    secuencia: List[Evento],
    tipo: str = "estado",
    longitud_min: int = 3,
    condicion: Callable[[Evento], bool] = None
) -> bool:
    if len(secuencia) < longitud_min:
        return False
    if tipo in ["estado", "apuesta", "resultado", "mixto"]:
        ref = secuencia[0]
        return all(match_eventos(e, ref, tipo) for e in secuencia)
    elif tipo == "custom" and condicion:
        return all(condicion(e) for e in secuencia)
    return False

# 🔹 Patrones alternantes repetidos
def es_patron_repetido(lista: List[str]) -> bool:
    n = len(lista)
    for size in range(1, n // 2 + 1):
        patron = lista[:size]
        if patron * (n // size) == lista[:size * (n // size)]:
            return True
    return False

# 🔹 Detector general de ciclos
def detectar_ciclos(
    historial: List[Evento],
    tipo: str = "estado",
    longitud: Union[int, List[int]] = 3,
    condicion: Callable[[Evento], bool] = None
) -> List[List[Evento]]:
    ciclos = []
    tamaños = [longitud] if isinstance(longitud, int) else longitud
    for size in tamaños:
        for i in range(len(historial) - size + 1):
            secuencia = historial[i:i + size]
            if es_ciclo(secuencia, tipo, size, condicion):
                ciclos.append(secuencia)
    return ciclos

# 🔹 Cálculo de frecuencia de patrones
def obtener_frecuencias_de_ciclos(
    ciclos: List[List[Evento]],
    tipo: str = "estado"
) -> Dict[Tuple, int]:
    patrones = []
    for ciclo in ciclos:
        if tipo == "estado":
            patrones.append(tuple(e.estado for e in ciclo))
        elif tipo == "apuesta":
            patrones.append(tuple(e.apuesta for e in ciclo))
        elif tipo == "resultado":
            patrones.append(tuple(e.resultado for e in ciclo))
        elif tipo == "mixto":
            patrones.append(tuple((e.estado, e.apuesta, e.resultado) for e in ciclo))
    return Counter(patrones)

# 🔹 Evaluación de efectividad (IA supervisada)
def evaluar_precision_de_ciclos(
    ciclos: List[List[Evento]],
    historial: List[Evento]
) -> float:
    aciertos = 0
    total = 0
    for ciclo in ciclos:
        try:
            idx = historial.index(ciclo[-1])
            siguiente = historial[idx + 1]
            if siguiente.estado == "ACIERTO":
                aciertos += 1
            total += 1
        except IndexError:
            continue
    return round(aciertos / total, 3) if total > 0 else 0.0

# 🔹 Generación de dataset textual (opcional)
def generar_dataset_para_ia(
    historial: List[Evento],
    tipo: str = "estado",
    longitud: int = 3,
    condicion: Callable[[Evento], bool] = None
) -> Tuple[List[List[str]], List[str]]:
    X, y = [], []
    for i in range(len(historial) - longitud):
        secuencia = historial[i:i + longitud]
        siguiente = historial[i + longitud]
        if es_ciclo(secuencia, tipo, longitud, condicion):
            entrada = []
            for evento in secuencia:
                if tipo == "estado":
                    entrada.append(evento.estado)
                elif tipo == "apuesta":
                    entrada.append(evento.apuesta)
                elif tipo == "resultado":
                    entrada.append(evento.resultado)
                elif tipo == "mixto":
                    entrada.append(f"{evento.estado}_{evento.apuesta}_{evento.resultado}")
            X.append(entrada)
            y.append(siguiente.estado)
    return X, y

# 🔹 Generación de dataset vectorizado (IA listo)
def generar_dataset_vectorizado(
    historial: List[Evento],
    longitud: int = 3,
    condicion: Callable[[Evento], bool] = None
) -> Tuple[List[List[float]], List[int]]:
    X, y = [], []
    for i in range(len(historial) - longitud):
        secuencia = historial[i:i + longitud]
        siguiente = historial[i + longitud]
        if es_ciclo(secuencia, tipo="custom", longitud_min=longitud, condicion=condicion):
            X.append([vectorizar_evento(e) for e in secuencia])
            y.append(codificar_estado(siguiente.estado))
    return X, y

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
        escritor.writerow(["F1", "F2", "F3", "Target"])
        for entrada, salida in zip(X, y):
            escritor.writerow(entrada + [salida])
