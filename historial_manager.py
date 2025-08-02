import json
import os
import logging
from datetime import date

class HistorialManager:
    def __init__(self, ruta='historial.json'):
        self.ruta = os.path.abspath(ruta)
        if not os.path.exists(self.ruta):
            self._inicializar_historial()

    def _inicializar_historial(self):
        with open(self.ruta, 'w') as archivo:
            json.dump({"historial": []}, archivo, indent=2)

    def cargar(self):
        try:
            with open(self.ruta, 'r') as archivo:
                return json.load(archivo).get('historial', [])
        except (json.JSONDecodeError, FileNotFoundError) as e:
            logging.warning(f"⚠️ Error al cargar historial: {e}")
            self._inicializar_historial()
            return []

    def guardar(self, historial):
        with open(self.ruta, 'w') as archivo:
            json.dump({"historial": historial}, archivo, indent=2)

    def _crear_evento(self, ciclo, evento, modelo, prediccion, real, notas, parametros, estado, visualizaciones):
        import numpy as np
        def to_serializable(val):
            if isinstance(val, (np.integer,)):
                return int(val)
            if isinstance(val, (np.floating,)):
                return float(val)
            return val

        if not isinstance(ciclo, str) or not ciclo.strip():
            raise ValueError("El ciclo debe ser un string no vacío.")
        if parametros is None: parametros = {}
        if estado is None: estado = {"completo": real is not None, "destacado": False, "alerta": False}
        if visualizaciones is None: visualizaciones = {"grafico_generado": False, "tipo_grafico": None}

        prediccion = to_serializable(prediccion)
        real = to_serializable(real)
        error = round(abs(prediccion - real), 2) if real is not None else None
        error = to_serializable(error)
        porcentaje_error = round((error / real * 100), 2) if error and real else None
        porcentaje_error = to_serializable(porcentaje_error)

        return {
            "fecha": str(date.today()),
            "ciclo": ciclo,
            "evento": evento,
            "modelo": modelo,
            "resultado": {
                "prediccion": prediccion,
                "real": real,
                "error": error,
                "porcentaje_error": porcentaje_error
            },
            "parametros": parametros,
            "notas": notas,
            "estado": estado,
            "visualizaciones": visualizaciones
        }

    def agregar_evento(self, ciclo, evento, modelo, prediccion, real=None, notas="", parametros=None, estado=None, visualizaciones=None):
        evento_obj = self._crear_evento(ciclo, evento, modelo, prediccion, real, notas, parametros, estado, visualizaciones)
        historial = self.cargar()
        historial.append(evento_obj)
        self.guardar(historial)

    def filtrar_por_ciclo(self, ciclo):
        historial = self.cargar()
        return [r for r in historial if r.get("ciclo") == ciclo]

    def filtrar_incompletos(self):
        historial = self.cargar()
        return [r for r in historial if not r.get("estado", {}).get("completo", False)]

    def obtener_error_promedio(self):
        historial = self.cargar()
        errores = [r["resultado"]["error"] for r in historial if r["resultado"]["error"] is not None]
        return round(sum(errores) / len(errores), 2) if errores else 0

    def resumen_por_modelo(self):
        historial = self.cargar()
        resumen = {}
        for r in historial:
            modelo = r["modelo"]
            if modelo not in resumen:
                resumen[modelo] = {"predicciones": 0, "errores": [], "alertas": 0}
            resumen[modelo]["predicciones"] += 1
            if r["resultado"]["error"] is not None:
                resumen[modelo]["errores"].append(r["resultado"]["error"])
            if r["estado"]["alerta"]:
                resumen[modelo]["alertas"] += 1
        for modelo in resumen:
            errores = resumen[modelo]["errores"]
            resumen[modelo]["error_promedio"] = round(sum(errores)/len(errores), 2) if errores else None
        return resumen

    def obtener_recientes(self, n=5):
        historial = self.cargar()
        return historial[-n:] if len(historial) >= n else historial
