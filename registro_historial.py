from pathlib import Path
import csv
import datetime
import logging

class RegistroHistorial:
    def __init__(self, ruta_archivo="historial.csv", delimitador=",", formato_fecha="%Y-%m-%d %H:%M:%S"):
        self.ruta_archivo = Path(ruta_archivo)
        self.delimitador = delimitador
        self.formato_fecha = formato_fecha
        self._verificar_archivo()

    def _verificar_archivo(self):
        if not self.ruta_archivo.exists():
            try:
                with self.ruta_archivo.open(mode="w", newline="", encoding="utf-8") as archivo:
                    writer = csv.writer(archivo, delimiter=self.delimitador)
                    writer.writerow(["Timestamp", "Predicción", "Resultado", "Estado", "Nota"])
                logging.info(f"Archivo creado: {self.ruta_archivo}")
            except Exception as e:
                logging.error(f"No se pudo crear el archivo de historial: {e}")

    def guardar_evento(self, prediccion, resultado, estado, nota=""):
        if not all([prediccion, resultado, estado]):
            logging.warning("Evento no registrado: falta algún dato obligatorio.")
            raise ValueError("Predicción, resultado y estado son obligatorios.")

        timestamp = datetime.datetime.now().strftime(self.formato_fecha)
        try:
            with self.ruta_archivo.open(mode="a", newline="", encoding="utf-8") as archivo:
                writer = csv.writer(archivo, delimiter=self.delimitador)
                writer.writerow([timestamp, prediccion, resultado, estado, nota])
            logging.info(f"Evento guardado: {timestamp}, {prediccion}, {resultado}, {estado}, {nota}")
        except Exception as e:
            logging.error(f"Error al guardar el evento: {e}")

    def cargar_historial(self):
        try:
            with self.ruta_archivo.open(mode="r", newline="", encoding="utf-8") as archivo:
                reader = csv.DictReader(archivo, delimiter=self.delimitador)
                historial = list(reader)
            logging.info(f"Historial cargado: {len(historial)} registros")
            return historial
        except Exception as e:
            logging.error(f"Error al cargar historial: {e}")
            return []

    def filtrar_por_estado(self, estado):
        historial = self.cargar_historial()
        filtrados = [evento for evento in historial if evento["Estado"] == estado]
        logging.info(f"{len(filtrados)} eventos filtrados por estado '{estado}'")
        return filtrados
