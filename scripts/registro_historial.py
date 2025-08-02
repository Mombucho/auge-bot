# registro_historial.py

import json
import os
import datetime
import logging

# Configuración básica de logging para este módulo
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class RegistroHistorial:
    def __init__(self, nombre_archivo="historial.json"):
        self.nombre_archivo = nombre_archivo
        self.historial = self._cargar_historial_desde_archivo()
        logging.info(f"RegistroHistorial inicializado. Archivo: {self.nombre_archivo}")

    def _cargar_historial_desde_archivo(self):
        """
        Carga el historial de eventos desde un archivo JSON.
        Si el archivo no existe o está vacío/corrupto, devuelve una lista vacía.
        """
        if not os.path.exists(self.nombre_archivo) or os.stat(self.nombre_archivo).st_size == 0:
            logging.warning(f"Archivo de historial '{self.nombre_archivo}' no encontrado o vacío. Se creará uno nuevo.")
            return []
        try:
            with open(self.nombre_archivo, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            logging.error(f"Error al decodificar JSON del archivo '{self.nombre_archivo}': {e}. Se reiniciará el historial.")
            return []
        except Exception as e:
            logging.error(f"Error inesperado al cargar el historial desde '{self.nombre_archivo}': {e}. Se reiniciará el historial.")
            return []

    def _guardar_historial_en_archivo(self):
        """
        Guarda el historial actual en el archivo JSON.
        """
        try:
            with open(self.nombre_archivo, 'w', encoding='utf-8') as f:
                json.dump(self.historial, f, indent=4)
            logging.info(f"Historial guardado exitosamente en '{self.nombre_archivo}'.")
        except Exception as e:
            logging.error(f"Error al guardar el historial en '{self.nombre_archivo}': {e}")

    def guardar_evento(self, prediccion, resultado="N/A", estado="N/A", nota=""):
        """
        Guarda un nuevo evento en el historial y lo persiste en el archivo.
        """
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        evento = {
            "Timestamp": timestamp,
            "Predicción": prediccion,
            "Resultado": resultado,
            "Estado": estado,
            "Nota": nota
        }
        self.historial.append(evento)
        self._guardar_historial_en_archivo()
        logging.info(f"Nuevo evento registrado: {evento}")

    def cargar_historial(self):
        """
        Devuelve el historial actual de eventos.
        """
        return self.historial

    def limpiar_historial(self):
        """
        Elimina todos los eventos del historial y vacía el archivo.
        """
        self.historial = []
        self._guardar_historial_en_archivo()
        logging.info("Historial de eventos limpiado.")

# Ejemplo de uso (esto no se ejecutará cuando se importe, solo para pruebas):
if __name__ == "__main__":
    logging.info("--- Prueba de RegistroHistorial ---")
    registro = RegistroHistorial("test_historial.json")

    registro.guardar_evento("ROJO", "ROJO", "ACIERTO", "Primera prueba")
    registro.guardar_evento("NEGRO", "ROJO", "FALLÓ", "Falló la predicción")
    registro.guardar_evento("VERDE", "VERDE", "ACIERTO", "Ronda especial")
    registro.guardar_evento("ROJO", "NEGRO", "CERCANO", "Casi acierta")


    print("\nHistorial actual:")
    for item in registro.cargar_historial():
        print(item)

    print(f"\nNúmero de eventos en el historial: {len(registro.cargar_historial())}")

    # Simular una recarga (como si se reiniciara la aplicación)
    logging.info("\nSimulando recarga de aplicación...")
    registro2 = RegistroHistorial("test_historial.json")
    print("\nHistorial después de recargar:")
    for item in registro2.cargar_historial():
        print(item)

    registro2.guardar_evento("ROJO", "ROJO", "ACIERTO", "Después de recargar")
    print("\nHistorial después de añadir otro evento:")
    for item in registro2.cargar_historial():
        print(item)

    # Limpiar historial
    registro2.limpiar_historial()
    print("\nHistorial después de limpiar:")
    print(registro2.cargar_historial())

    # Eliminar el archivo de prueba
    if os.path.exists("test_historial.json"):
        os.remove("test_historial.json")
        logging.info("Archivo 'test_historial.json' eliminado.")