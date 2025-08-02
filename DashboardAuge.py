# ========== IMPORTS ========== 
import sys
import inspect
import os
import pandas as pd
import logging
import threading
import datetime
import json # Necesario para la configuración

from datetime import date

class HistorialManager:
    def __init__(self, ruta='historial.json'):
        self.ruta = ruta
        if not os.path.exists(self.ruta):
            self._inicializar_historial()

    def _inicializar_historial(self):
        with open(self.ruta, 'w') as archivo:
            json.dump({"historial": []}, archivo, indent=2)

    def cargar(self):
        with open(self.ruta, 'r') as archivo:
            return json.load(archivo)['historial']

    def guardar(self, historial):
        with open(self.ruta, 'w') as archivo:
            json.dump({"historial": historial}, archivo, indent=2)

    def agregar_evento(self, ciclo, evento, modelo, prediccion, real=None, notas="", parametros=None, estado=None, visualizaciones=None):
        if parametros is None:
            parametros = {}
        if estado is None:
            estado = {"completo": real is not None, "destacado": False, "alerta": False}
        if visualizaciones is None:
            visualizaciones = {"grafico_generado": False, "tipo_grafico": None}

        error = round(abs(prediccion - real), 2) if real is not None else None
        porcentaje_error = round((error / real * 100), 2) if error and real else None

        nuevo_evento = {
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

        historial = self.cargar()
        historial.append(nuevo_evento)
        self.guardar(historial)

    def filtrar_por_ciclo(self, ciclo):
        historial = self.cargar()
        return [r for r in historial if r["ciclo"] == ciclo]

    def filtrar_incompletos(self):
        historial = self.cargar()
        return [r for r in historial if not r["estado"]["completo"]]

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

# PyQt5 Widgets y GUI
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QPushButton,
    QFileDialog, QTextEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QGroupBox, QComboBox, QCheckBox, QTabWidget # Añadido QTabWidget para la nueva Dashboard
)
from PyQt5.QtGui import QPixmap, QColor
from PyQt5.QtCore import QTimer, pyqtSignal, QObject, Qt # Añadido Qt

# Watchdog
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Matplotlib para gráficos y exportación a PDF
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as Canvas
from matplotlib.figure import Figure

# Reportlab para exportar a PDF
from reportlab.pdfgen import canvas as pdf_canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.colors import black, green, red, orange # Importar colores específicos

# Importar la función de predicción (ajustar si cambia la ruta)
# Asegúrate de que este path sea correcto en tu sistema
sys.path.append("c:/auge-bot/scripts")
try:
    from predictor import predecir as predecir_importado  # Tu función real de predicción
    import inspect
    sig = inspect.signature(predecir_importado)
    def _predecir_wrapper(df):
        params = list(sig.parameters.keys())
        args = []
        for i, p in enumerate(params):
            if i == 0:
                args.append(df)
            else:
                param = sig.parameters[p]
                if param.default != inspect.Parameter.empty:
                    args.append(param.default)
                else:
                    args.append(None)
        return predecir_importado(*args)
    predecir = _predecir_wrapper
except ImportError:
    logging.error("No se pudo importar la función 'predecir' de 'predictor.py'. Asegúrate de que la ruta sea correcta y el archivo exista.")
    def predecir(df):
        logging.warning("Usando función 'predecir' de marcador de posición. La predicción real no funcionará.")
        from itertools import islice, cycle
        df['prediccion'] = list(islice(cycle(['rojo', 'negro', 'verde']), len(df)))
        return df['prediccion']

# Importar RegistroHistorial desde la carpeta 'scripts'
try:
    from scripts.registro_historial import RegistroHistorial
    logging.info("Módulo 'registro_historial' importado exitosamente.")
except ImportError as e:
    logging.error(f"ERROR: No se pudo importar 'registro_historial.py' desde 'scripts'. Verifica la ruta y el nombre del archivo. Error: {e}")
    class RegistroHistorialFallback:
        def __init__(self, *args, **kwargs):
            logging.warning("Usando un RegistroHistorial de respaldo (NO FUNCIONAL).")
        def guardar_evento(self, *args, **kwargs):
            logging.warning("No se puede guardar el evento. El módulo de historial no está disponible.")
        def cargar_historial(self):
            logging.warning("No se puede cargar el historial. El módulo de historial no está disponible.")
            return []
        def limpiar_historial(self, *args, **kwargs):
            logging.warning("No se puede limpiar el historial. El módulo de historial no está disponible.")
    RegistroHistorial = RegistroHistorialFallback


# Clase auxiliar para emitir señales desde el hilo del Watchdog
class SignalEmitter(QObject):
    file_modified = pyqtSignal()

# ========== FUNCIONES AUXILIARES (Si aún las necesitas fuera de la clase DashboardAuge) ==========
# Si graficar_predicciones se usa solo dentro de DashboardAuge, podrías moverla como un método.
# Por ahora, la dejamos aquí ya que el código original la usaba así.
def graficar_predicciones(df):
    # Opción 6: Validar que el DataFrame tenga datos y columna 'prediccion' antes de graficar
    if df is None or df.empty:
        logging.warning("No hay datos en el DataFrame para graficar.")
        try:
            from PyQt5.QtWidgets import QApplication
            widget = QApplication.activeWindow()
            if widget and hasattr(widget, 'agregar_alerta'):
                widget.agregar_alerta("⚠️ No hay datos para graficar.")
        except Exception:
            pass
        return
    if "prediccion" not in df.columns or df["prediccion"].dropna().empty:
        logging.warning("No se encontró la columna 'prediccion' con datos para graficar.")
        try:
            from PyQt5.QtWidgets import QApplication
            widget = QApplication.activeWindow()
            if widget and hasattr(widget, 'agregar_alerta'):
                widget.agregar_alerta("⚠️ No hay predicciones para graficar.")
        except Exception:
            pass
        return
    categorias = df["prediccion"].unique()
    colores = {"rojo": "red", "negro": "black", "verde": "lime"}
    rondas = df.index + 1

    plt.figure(figsize=(10, 5))
    ax = plt.gca()
    ax.set_facecolor("#1e1e1e")
    plt.grid(True, color="gray", alpha=0.3)

    for categoria in categorias:
        indices = df["prediccion"] == categoria
        plt.scatter(
            rondas[indices],
            [categoria] * sum(indices),
            color=colores.get(categoria, "gray"),
            edgecolor="white",
            linewidth=0.5,
            label=categoria
        )

    plt.title("Predicciones por Ronda", color="white", fontsize=14)
    plt.xlabel("Ronda", color="white")
    plt.ylabel("Categoría de Predicción", color="white")
    ax.tick_params(colors="white")
    plt.legend(
        facecolor="#1e1e1e",
        edgecolor="white",
        labelcolor="white",
        fontsize=10,
        title="Categorías"
    )
    plt.tight_layout()
    plt.savefig("grafico_predicciones.png", facecolor="#1e1e1e")
    plt.close()
    logging.info("Gráfico en modo oscuro actualizado correctamente.")


# ========== CLASES DE APOYO ==========
class CSVWatcher(FileSystemEventHandler):
    def __init__(self, ruta_csv, signal_emitter):
        self.ruta_csv = ruta_csv
        self.signal_emitter = signal_emitter

    def on_modified(self, event):
        if event.src_path == self.ruta_csv:
            logging.info(f"Detectada modificación en CSV: {event.src_path}")
            self.signal_emitter.file_modified.emit() # Emitir señal


class AugeBotLogic: # Renombrada para evitar conflicto con la clase principal DashboardAuge
    def __init__(self):
        self.timer_auto = QTimer()
        self.intervalo = 5000  # 5 segundos base
        self.historial_rondas = [] # Almacenar resultados de rondas simuladas (si es que aún lo usas para algo, si no, se puede quitar)
        self.patrones_detectados = []
        self.current_prediction = "N/A" # Para almacenar la última predicción simulada
        self.alert_messages = [] # Para almacenar alertas internas

    def iniciar_auto(self, callback_ronda=None):
        if callback_ronda:
            self.timer_auto.timeout.connect(callback_ronda)
        self.timer_auto.start(self.intervalo)
        logging.info(f"Modo automático iniciado con intervalo de {self.intervalo / 1000} segundos.")

    def detener_auto(self):
        self.timer_auto.stop()
        logging.info("Modo automático detenido.")

    def ejecutar_ronda_simulada(self): # Renombrada para mayor claridad
        resultado = self.simular_ronda()
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.historial_rondas.append((timestamp, resultado))
        self.current_prediction = resultado

        ciclo = self.detectar_ciclo(resultado)
        self.ajustar_intervalo(ciclo)
        self.verificar_alertas(resultado)
        return resultado

    def simular_ronda(self):
        import random
        opciones = ["ROJO", "NEGRO", "VERDE"]
        pesos = [0.45, 0.45, 0.10]
        return random.choices(opciones, weights=pesos, k=1)[0]

    def detectar_ciclo(self, resultado):
        self.patrones_detectados.append(resultado)
        if len(self.patrones_detectados) > 5:
            self.patrones_detectados.pop(0)

        if self.patrones_detectados.count("ROJO") == 5:
            return "rojo_extremo"
        elif self.patrones_detectados[-3:] == ["NEGRO", "NEGRO", "NEGRO"]:
            return "negro_triplo"
        return None

    def ajustar_intervalo(self, ciclo):
        nuevo_intervalo = self.intervalo
        if ciclo == "rojo_extremo":
            nuevo_intervalo = 10000
            self.alert_messages.append("🚨 Ciclo Rojo Extremo detectado. Pausando el bot.")
            self.detener_auto()
        elif ciclo == "negro_triplo":
            nuevo_intervalo = 3000
            self.alert_messages.append("🚀 Ciclo Negro Triplo detectado. Acelerando.")
        else:
            nuevo_intervalo = 5000

        if nuevo_intervalo != self.intervalo:
            self.intervalo = nuevo_intervalo
            self.timer_auto.setInterval(self.intervalo)
            logging.info(f"Intervalo del bot ajustado a {self.intervalo / 1000} segundos.")

    def verificar_alertas(self, resultado):
        if resultado == "VERDE":
            self.alert_messages.append("⚠️ ¡Verde detectado! Momento raro...")
        elif resultado == "ROJO" and self.patrones_detectados.count("ROJO") >= 4:
            self.alert_messages.append("🟥 Casi ciclo rojo, estrategia atenta.")

# ========== CLASE PRINCIPAL DE LA APP ==========
class DashboardAuge(QWidget): # Manteniendo el nombre DashboardAuge para la clase principal
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AugeBot - Panel Principal 🎰")
        self.setGeometry(100, 100, 1000, 700) # Ajustado para acomodar más contenido

        self.main_layout = QVBoxLayout()
        self.setLayout(self.main_layout)

        self.df = pd.DataFrame() # DataFrame para los datos del CSV
        self.ruta_actual = "" # Ruta del CSV actualmente cargado
        self.observer = None # Objeto Watchdog observer
        self.watcher_thread = None # Hilo para el Watchdog
        self.signal_emitter = SignalEmitter() # Emisor de señales para el Watchdog
        self.signal_emitter.file_modified.connect(self.actualizar_desde_archivo)

        self.auge_bot_logic = AugeBotLogic() # Instancia de la lógica del bot

        # Instancia del historial
        self.registro = RegistroHistorial() # <--- Tu objeto de historial

        # Contenedor de pestañas para organizar las diferentes vistas
        self.main_tabs = QTabWidget()
        self.main_layout.addWidget(self.main_tabs)

        # Crear la pestaña "Principal"
        self.tab_principal = QWidget()
        self.layout_principal = QVBoxLayout(self.tab_principal)
        self.tab_principal.setLayout(self.layout_principal)
        self.main_tabs.addTab(self.tab_principal, "Principal")

        # 🔮 PREDICCIÓN ACTUAL
        grupo_prediccion = QGroupBox("🔮 PREDICCIÓN ACTUAL")
        layout_prediccion = QVBoxLayout()
        self.prediccion_label = QLabel("Resultado: N/A")
        self.boton_ronda = QPushButton("PRÓXIMA RONDA")
        self.boton_ronda.clicked.connect(self.ejecutar_ronda_ui)
        layout_prediccion.addWidget(self.prediccion_label)
        layout_prediccion.addWidget(self.boton_ronda)
        grupo_prediccion.setLayout(layout_prediccion)
        self.layout_principal.addWidget(grupo_prediccion) # Añadir a la pestaña principal

        # 📈 GRÁFICA DE CICLOS
        grupo_ciclos = QGroupBox("📈 GRÁFICA DE CICLOS")
        layout_ciclos = QVBoxLayout()
        self.grafico_img = QLabel("Cargando gráfico...")
        layout_ciclos.addWidget(self.grafico_img)
        grupo_ciclos.setLayout(layout_ciclos)
        self.layout_principal.addWidget(grupo_ciclos) # Añadir a la pestaña principal

        # 📊 DATOS DE LAS RONDAS
        grupo_datos = QGroupBox("📊 DATOS DE LAS RONDAS")
        layout_datos = QVBoxLayout()
        self.tabla = QTableWidget()
        # Inicializar con al menos una columna para evitar errores con horizontalHeader
        self.tabla.setColumnCount(1)
        self.tabla.setHorizontalHeaderLabels(["Columna"])
        header = self.tabla.horizontalHeader()
        if header is not None:
            header.setSectionResizeMode(QHeaderView.Stretch)
        layout_datos.addWidget(self.tabla)

        self.boton_cargar_csv = QPushButton("Cargar CSV")
        self.boton_cargar_csv.clicked.connect(self.cargar_csv)
        self.boton_guardar_csv = QPushButton("Guardar CSV")
        self.boton_guardar_csv.clicked.connect(self.guardar_csv)

        layout_botones_csv = QVBoxLayout()
        layout_botones_csv.addWidget(self.boton_cargar_csv)
        layout_botones_csv.addWidget(self.boton_guardar_csv)
        layout_datos.addLayout(layout_botones_csv)

        grupo_datos.setLayout(layout_datos)
        self.layout_principal.addWidget(grupo_datos) # Añadir a la pestaña principal

        # 🚨 ALERTAS
        grupo_alertas = QGroupBox("🚨 ALERTAS")
        layout_alertas = QVBoxLayout()
        self.lista_alertas = QTextEdit()
        self.lista_alertas.setReadOnly(True)
        layout_alertas.addWidget(self.lista_alertas)
        grupo_alertas.setLayout(layout_alertas)
        self.layout_principal.addWidget(grupo_alertas) # Añadir a la pestaña principal

        # 🛠️ MANUAL / AUTOMÁTICO
        grupo_control = QGroupBox("🛠️ CONTROL") # Renombrado para ser más general
        layout_control = QVBoxLayout()
        self.selector_modo = QComboBox()
        self.selector_modo.addItems(["Manual", "Automático"])
        self.checkbox_seguimiento = QCheckBox("Seguimiento cont. (Auto)")
        layout_control.addWidget(self.selector_modo)
        layout_control.addWidget(self.checkbox_seguimiento)
        grupo_control.setLayout(layout_control)
        self.layout_principal.addWidget(grupo_control) # Añadir a la pestaña principal

        self.selector_modo.currentIndexChanged.connect(self.cambiar_modo)
        self.checkbox_seguimiento.stateChanged.connect(self.cambiar_modo)

        # --- SECCIÓN: HISTORIAL DE RONDAS ---
        grupo_historial = QGroupBox("📜 HISTORIAL DE RONDAS")
        layout_historial = QVBoxLayout()

        self.tabla_historial = QTableWidget(self)
        self.tabla_historial.setColumnCount(5)
        self.tabla_historial.setHorizontalHeaderLabels(["Timestamp", "Predicción", "Resultado", "Estado", "Nota"])
        header_hist = self.tabla_historial.horizontalHeader()
        if header_hist is not None:
            header_hist.setSectionResizeMode(QHeaderView.Stretch)
        self.tabla_historial.setEditTriggers(QTableWidget.NoEditTriggers)

        layout_historial.addWidget(self.tabla_historial)
        grupo_historial.setLayout(layout_historial)
        self.layout_principal.addWidget(grupo_historial) # Añadir a la pestaña principal

        # Cargar historial inicial
        self.cargar_historial_en_tabla()

        # Conectar el temporizador de AugeBotLogic a un método de la UI
        self.auge_bot_logic.timer_auto.timeout.connect(self.ejecutar_ronda_ui)


        # ====================================================================
        # NUEVA PESTAÑA PARA el Dashboard Analítico (la clase Dashboard que proporcionaste)
        # Aquí vamos a integrar la lógica del dashboard analítico
        self.tab_analitico = QWidget()
        self.layout_analitico = QVBoxLayout(self.tab_analitico)
        self.tab_analitico.setLayout(self.layout_analitico)
        self.main_tabs.addTab(self.tab_analitico, "Análisis de Modelos")

        self.config = self._cargar_configuracion() # Cargar configuración al inicio

        # Botón para exportar el Dashboard Analítico
        self.boton_exportar_analitico = QPushButton("📥 Exportar Dashboard de Análisis en PDF")
        self.boton_exportar_analitico.clicked.connect(self.exportar_dashboard_analitico_pdf)
        self.layout_analitico.addWidget(self.boton_exportar_analitico)

        self.timer_analitico = QTimer()
        self.timer_analitico.timeout.connect(self.actualizar_dashboard_analitico)
        self.timer_analitico.start(3000)  # Actualiza cada 3 segundos

        self.actualizar_dashboard_analitico()  # Primera carga del dashboard analítico

    def _cargar_configuracion(self, archivo="config.json"):
        try:
            with open(archivo, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logging.error(f"Archivo de configuración '{archivo}' no encontrado.")
            # Retorna una configuración por defecto o vacía si no se encuentra
            return {
                "modelo": {
                    "usar_modelo_predictivo": False,
                    "modelos": []
                }
            }
        except json.JSONDecodeError as e:
            logging.error(f"Error al decodificar JSON del archivo de configuración '{archivo}': {e}")
            return {
                "modelo": {
                    "usar_modelo_predictivo": False,
                    "modelos": []
                }
            }

    def _get_datos_para_analisis(self):
        # Esta función debe simular lo que antes pasabas a get_datos_func en la otra clase Dashboard
        # Aquí debes procesar los datos para obtener:
        # 1. resultados: Lista de diccionarios con predicciones, resultados reales y el modelo que las hizo
        # 2. metricas: Diccionario de diccionarios con métricas por cada modelo
        # 3. ciclos: Lista de diccionarios de ciclos detectados

        resultados_analisis = []
        metricas_analisis = {}
        ciclos_analisis = [] # Esto depende de cómo estés manejando los ciclos en AugeBotLogic

        # === Obtener resultados y métricas del modelo ===
        if self.config.get("modelo", {}).get("usar_modelo_predictivo", False):
            # Para cada modelo configurado, simular o cargar sus resultados y métricas
            for model_info in self.config.get("modelo", {}).get("modelos", []):
                model_type = model_info.get("tipo", "desconocido")
                
                # Aquí deberías tener la lógica real para obtener las predicciones y resultados reales
                # Por ahora, usaré datos simulados/placeholders
                num_predicciones = 20
                for i in range(num_predicciones):
                    pred = "ROJO" if i % 2 == 0 else "NEGRO"
                    real = "ROJO" if (i + 1) % 2 == 0 else "NEGRO" # Simulación para mostrar aciertos/fallos
                    resultados_analisis.append({
                        "modelo": model_type,
                        "prediccion": pred,
                        "real": real
                    })

                # Simular métricas (deberías calcularlas con tus datos reales)
                metricas_analisis[model_type] = {
                    "accuracy": 0.75 + (0.05 * len(metricas_analisis)),
                    "f1_score": 0.70 + (0.04 * len(metricas_analisis)),
                    "recall": 0.80 - (0.03 * len(metricas_analisis))
                }
        else:
            logging.warning("El uso de modelos predictivos está deshabilitado en la configuración.")

        # === Obtener ciclos ===
        # Si tu AugeBotLogic mantiene un registro de ciclos que quieres mostrar aquí, úsalo.
        # Por ejemplo:
        # if hasattr(self.auge_bot_logic, 'patrones_detectados') and self.auge_bot_logic.patrones_detectados:
        #     # Adaptar la estructura de patrones_detectados a la de ciclos esperada por crear_tabla_ciclos
        #     # Esto es un placeholder, ajusta a tu lógica real de ciclos
        #     for i, patron in enumerate(self.auge_bot_logic.patrones_detectados):
        #         ciclos_analisis.append({"id": f"C{i+1}", "secuencia": str(patron)})
        logging.info(f"Datos para análisis: {len(resultados_analisis)} resultados, {len(metricas_analisis)} modelos, {len(ciclos_analisis)} ciclos.")
        return resultados_analisis, metricas_analisis, ciclos_analisis


    def actualizar_dashboard_analitico(self):
        resultados, metricas, ciclos = self._get_datos_para_analisis()

        # Limpiar layout antes de añadir nuevos widgets
        def clear_layout(layout, exclude_widgets=None):
            if exclude_widgets is None:
                exclude_widgets = set()
            for i in reversed(range(layout.count())):
                item = layout.itemAt(i)
                widget = item.widget()
                if widget is not None:
                    if widget not in exclude_widgets:
                        widget.setParent(None)
                        widget.deleteLater()
                    continue
                sub_layout = item.layout()
                if sub_layout is not None:
                    clear_layout(sub_layout, exclude_widgets)
                    # Remove the sub-layout from the parent
                    layout.removeItem(sub_layout)
        clear_layout(self.layout_analitico, exclude_widgets={self.boton_exportar_analitico})


        # Re-agregar el botón de exportar después de limpiar
        self.layout_analitico.addWidget(self.boton_exportar_analitico)

        # Usar un QTabWidget dentro de la pestaña "Análisis de Modelos" para los modelos
        tabs_modelos = QTabWidget()
        self.layout_analitico.addWidget(tabs_modelos)


        for modelo_nombre in metricas.keys():
            tab_modelo = QWidget()
            layout_modelo = QVBoxLayout(tab_modelo)
            tab_modelo.setLayout(layout_modelo)

            layout_modelo.addWidget(QLabel(f"🔍 Métricas de {modelo_nombre}"))
            layout_modelo.addWidget(self.crear_tabla_metricas_analitico(modelo_nombre, metricas[modelo_nombre]))

            layout_modelo.addWidget(QLabel(f"📊 Predicciones recientes"))
            resultados_filtrados = [r for r in resultados if r["modelo"] == modelo_nombre]
            layout_modelo.addWidget(self.crear_tabla_resultados_analitico(resultados_filtrados))

            layout_modelo.addWidget(QLabel("🔥 Heatmap de precisión"))
            layout_modelo.addWidget(self.crear_heatmap_analitico(modelo_nombre, resultados_filtrados))

            tabs_modelos.addTab(tab_modelo, modelo_nombre)

        if ciclos:
            tab_ciclos_analitico = QWidget()
            layout_ciclos_analitico = QVBoxLayout(tab_ciclos_analitico)
            tab_ciclos_analitico.setLayout(layout_ciclos_analitico)
            layout_ciclos_analitico.addWidget(QLabel("🔄 Ciclos detectados"))
            layout_ciclos_analitico.addWidget(self.crear_tabla_ciclos_analitico(ciclos))
            tabs_modelos.addTab(tab_ciclos_analitico, "Ciclos Detectados") # Cambiado para evitar conflicto de nombres de tabs

    def crear_tabla_metricas_analitico(self, modelo, valores):
        tabla = QTableWidget()
        tabla.setColumnCount(4)
        tabla.setHorizontalHeaderLabels(["Modelo", "Accuracy", "F1 Score", "Recall"])
        tabla.setRowCount(1)
        tabla.setItem(0, 0, QTableWidgetItem(modelo))
        tabla.setItem(0, 1, QTableWidgetItem(f"{valores['accuracy']:.2f}"))
        tabla.setItem(0, 2, QTableWidgetItem(f"{valores['f1_score']:.2f}"))
        tabla.setItem(0, 3, QTableWidgetItem(f"{valores['recall']:.2f}"))
        tabla.resizeColumnsToContents()
        return tabla

    def crear_tabla_resultados_analitico(self, resultados):
        tabla = QTableWidget()
        tabla.setColumnCount(3)
        tabla.setHorizontalHeaderLabels(["Predicción", "Real", "Correcto"])
        tabla.setRowCount(len(resultados))

        for i, r in enumerate(resultados):
            correcto = "✔️" if r["prediccion"] == r["real"] else "❌"
            tabla.setItem(i, 0, QTableWidgetItem(str(r["prediccion"])))
            tabla.setItem(i, 1, QTableWidgetItem(str(r["real"])))
            tabla.setItem(i, 2, QTableWidgetItem(correcto))

        tabla.resizeColumnsToContents()
        return tabla

    def crear_tabla_ciclos_analitico(self, ciclos):
        tabla = QTableWidget()
        tabla.setColumnCount(2)
        tabla.setHorizontalHeaderLabels(["Ciclo ID", "Secuencia"])
        tabla.setRowCount(len(ciclos))

        for i, ciclo in enumerate(ciclos):
            tabla.setItem(i, 0, QTableWidgetItem(str(ciclo["id"])))
            tabla.setItem(i, 1, QTableWidgetItem(str(ciclo["secuencia"])))

        tabla.resizeColumnsToContents()
        return tabla

    def crear_heatmap_analitico(self, modelo, resultados):
        fig = Figure(figsize=(4, 3))
        canvas = Canvas(fig)
        ax = fig.add_subplot(111)

        correctos = [r["prediccion"] == r["real"] for r in resultados]
        matriz = [[int(val)] for val in correctos]
        ax.imshow(matriz, cmap="coolwarm", aspect="auto")
        ax.set_xticks([0])
        ax.set_xticklabels([modelo])
        ax.set_yticks([])
        ax.set_title("Precisión")
        fig.tight_layout() # Asegura que el título y etiquetas no se corten
        return canvas

    def exportar_dashboard_analitico_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "Guardar Dashboard de Análisis en PDF", "", "PDF Files (*.pdf)")
        if not path:
            return

        doc = SimpleDocTemplate(path, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []

        # Título
        title_style = ParagraphStyle(name='TitleStyle', fontSize=18, leading=22, alignment=TA_CENTER, spaceAfter=20)
        story.append(Paragraph("AugeBot — Dashboard Predictivo (Análisis de Modelos)", title_style))

        # Información general
        info_style = styles['Normal']
        info_style.spaceAfter = 10
        story.append(Paragraph("Este archivo contiene los datos de análisis y métricas de los modelos predictivos.", info_style))
        story.append(Paragraph(f"Fecha de Exportación: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", info_style))
        story.append(Spacer(1, 0.2 * inch))

        resultados, metricas, ciclos = self._get_datos_para_analisis()

        # Métricas por Modelo
        for modelo_nombre, valores in metricas.items():
            story.append(Paragraph(f"<b>Métricas del Modelo: {modelo_nombre}</b>", styles['h2']))
            data_metricas = [["Métrica", "Valor"]]
            data_metricas.append(["Accuracy", f"{valores['accuracy']:.2f}"])
            data_metricas.append(["F1 Score", f"{valores['f1_score']:.2f}"])
            data_metricas.append(["Recall", f"{valores['recall']:.2f}"])
            table_metricas = Table(data_metricas, colWidths=[2*inch, 2*inch])
            table_metricas.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), (0.85,0.85,0.85)),
                ('TEXTCOLOR', (0,0), (-1,0), black),
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0,0), (-1,0), 12),
                ('BACKGROUND', (0,1), (-1,-1), (0.95,0.95,0.95)),
                ('GRID', (0,0), (-1,-1), 1, black),
            ]))
            story.append(table_metricas)
            story.append(Spacer(1, 0.2 * inch))

            # Predicciones Recientes para el modelo
            story.append(Paragraph(f"<b>Predicciones Recientes del Modelo: {modelo_nombre}</b>", styles['h2']))
            data_resultados = [["Predicción", "Real", "Correcto"]]
            resultados_filtrados = [r for r in resultados if r["modelo"] == modelo_nombre]
            # Guardar índices de filas incorrectas para aplicar estilos
            incorrectos_idx = []
            for idx, r in enumerate(resultados_filtrados):
                if r["prediccion"] == r["real"]:
                    correcto_str = "✔️"
                else:
                    correcto_str = '<font color="red">❌</font>'
                    incorrectos_idx.append(idx+1)  # +1 por el header
                data_resultados.append([str(r["prediccion"]), str(r["real"]), correcto_str])

            if data_resultados:
                table_resultados = Table(data_resultados, colWidths=[1.5*inch, 1.5*inch, 1.5*inch])
                # Estilo base
                style_resultados = [
                    ('BACKGROUND', (0,0), (-1,0), (0.85,0.85,0.85)),
                    ('TEXTCOLOR', (0,0), (-1,0), black),
                    ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                    ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                    ('BOTTOMPADDING', (0,0), (-1,0), 12),
                    ('BACKGROUND', (0,1), (-1,-1), (0.95,0.95,0.95)),
                    ('GRID', (0,0), (-1,-1), 1, black),
                    # Por defecto verde para correctos
                    ('TEXTCOLOR', (2,1), (2,-1), green),
                    ('BACKGROUND', (2,1), (2,-1), (0.9, 1, 0.9)),
                ]
                # Aplicar fondo rojo y texto negro a los incorrectos
                for idx in incorrectos_idx:
                    style_resultados.append(('TEXTCOLOR', (2, idx), (2, idx), red))
                    style_resultados.append(('BACKGROUND', (2, idx), (2, idx), (1, 0.9, 0.9)))
                table_resultados.setStyle(TableStyle(style_resultados))
                story.append(table_resultados)
                story.append(Spacer(1, 0.2 * inch))

            # Heatmap - requiere guardar la imagen y luego añadirla
            temp_heatmap_path = "temp_heatmap.png"
            fig_heatmap = Figure(figsize=(4, 3))
            canvas_heatmap = Canvas(fig_heatmap)
            ax_heatmap = fig_heatmap.add_subplot(111)
            correctos_heatmap = [r["prediccion"] == r["real"] for r in resultados_filtrados]
            matriz_heatmap = [[int(val)] for val in correctos_heatmap]
            ax_heatmap.imshow(matriz_heatmap, cmap="coolwarm", aspect="auto")
            ax_heatmap.set_xticks([0])
            ax_heatmap.set_xticklabels([modelo_nombre])
            ax_heatmap.set_yticks([])
            ax_heatmap.set_title("Precisión del Modelo")
            fig_heatmap.tight_layout()
            fig_heatmap.savefig(temp_heatmap_path)
            plt.close(fig_heatmap)

            if os.path.exists(temp_heatmap_path):
                img = Image(temp_heatmap_path)
                img.drawWidth = 4 * inch
                img.drawHeight = 3 * inch
                story.append(img)
                os.remove(temp_heatmap_path)
            story.append(Spacer(1, 0.2 * inch))

        # Ciclos Detectados
        if ciclos:
            story.append(Paragraph("<b>Ciclos Detectados</b>", styles['h2']))
            data_ciclos = [["Ciclo ID", "Secuencia"]]
            for ciclo in ciclos:
                data_ciclos.append([str(ciclo["id"]), str(ciclo["secuencia"])])
            table_ciclos = Table(data_ciclos, colWidths=[1.5*inch, 3*inch])
            table_ciclos.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), (0.85,0.85,0.85)),
                ('TEXTCOLOR', (0,0), (-1,0), black),
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0,0), (-1,0), 12),
                ('BACKGROUND', (0,1), (-1,-1), (0.95,0.95,0.95)),
                ('GRID', (0,0), (-1,-1), 1, black),
            ]))
            story.append(table_ciclos)
            story.append(Spacer(1, 0.2 * inch))

        try:
            doc.build(story)
            logging.info(f"Dashboard de análisis exportado a PDF: {path}")
            self.agregar_alerta(f"✅ Dashboard de análisis exportado a PDF: {os.path.basename(path)}")
        except Exception as e:
            logging.error(f"Error al generar PDF del dashboard de análisis: {e}")
            self.agregar_alerta(f"❌ Error al exportar PDF: {e}")

    def ejecutar_ronda_ui(self):
        """
        Ejecuta una ronda de predicción y actualiza la interfaz de usuario.
        Robustecida para evitar errores en la llamada a guardar_evento.
        """
        if self.selector_modo.currentText() == "Manual" or self.ruta_actual == "":
            resultado_simulado = self.auge_bot_logic.ejecutar_ronda_simulada() # Simula una ronda
            self.prediccion_label.setText(f"Resultado: {resultado_simulado}")
            if self.auge_bot_logic.alert_messages:
                for alert in self.auge_bot_logic.alert_messages:
                    self.agregar_alerta(alert)
                self.auge_bot_logic.alert_messages = [] # Limpiar alertas después de mostrarlas
            logging.info(f"Ronda manual ejecutada. Predicción: {resultado_simulado}")
            # Si se ejecuta una ronda simulada en modo manual, también la registramos
            # Nota: Esto no usa el CSV, así que no habrá 'resultado_real' del CSV
            try:
                # Validar instancia y firma de guardar_evento
                if not hasattr(self.registro, 'guardar_evento'):
                    raise AttributeError("El objeto registro no tiene el método guardar_evento.")
                # Obtener la firma real de la función
                import inspect
                sig = inspect.signature(self.registro.guardar_evento)
                # Solo pasar los argumentos que acepta la función
                kwargs = dict(prediccion=resultado_simulado, resultado="SIMULADO", estado="N/A", nota="Ronda manual simulada")
                # Filtrar solo los argumentos válidos
                valid_kwargs = {k: v for k, v in kwargs.items() if k in sig.parameters}
                self.registro.guardar_evento(**valid_kwargs)
            except Exception as e:
                logging.error(f"Error al guardar evento en historial (manual): {e}")
                self.agregar_alerta(f"❌ Error al guardar evento en historial: {e}")
            self.cargar_historial_en_tabla()
        else:
            self.ejecutar_bot() # Si el modo es automático y el CSV está cargado, ejecutamos el bot real


    def actualizar_grafico_ui(self):
        """
        Actualiza la imagen del gráfico en la interfaz de usuario.
        Se llama después de generar el gráfico en `ejecutar_bot`.
        """
        try:
            pixmap = QPixmap("grafico_predicciones.png")
            if not pixmap.isNull():
                # PyQt5 requiere argumentos posicionales para scaled: size, aspectRatioMode, transformMode
                self.grafico_img.setPixmap(pixmap.scaled(self.grafico_img.size(), QPixmap.KeepAspectRatio, QPixmap.SmoothTransformation))
                logging.info("Gráfico actualizado en la interfaz.")
            else:
                logging.warning("No se pudo cargar la imagen del gráfico.")
        except Exception as e:
            logging.error(f"Error al actualizar la imagen del gráfico: {e}")


    def cambiar_modo(self):
        """
        Cambia el modo de operación entre Manual y Automático.
        """
        modo = self.selector_modo.currentText()
        seguimiento = self.checkbox_seguimiento.isChecked()

        self.limpiar_alertas()  # Limpiar alertas al cambiar de modo

        if modo == "Automático" and seguimiento:
            self.agregar_alerta("🔁 Seguimiento automático activado")
            self.auge_bot_logic.iniciar_auto(self.ejecutar_ronda_ui) # Pasa el método de la UI como callback
            if self.ruta_actual: # Si ya hay un CSV cargado, también ejecutamos el bot
                self.ejecutar_bot() # Primera ejecución al activar el auto
        else:
            self.agregar_alerta("🛑 Modo manual activo")
            self.auge_bot_logic.detener_auto()
        logging.info(f"Modo de operación cambiado a: {modo} (Seguimiento: {seguimiento})")


    def cargar_csv(self):
        """
        Permite al usuario seleccionar y cargar un archivo CSV.
        Inicia el watchdog para monitorear el archivo.
        """
        ruta, _ = QFileDialog.getOpenFileName(self, "Elegir CSV", "", "Archivos CSV (*.csv)")
        if ruta:
            self.limpiar_alertas()  # Limpiar alertas al cargar un nuevo CSV
            try:
                self.ruta_actual = ruta
                # Opción 8: Robustecer carga de CSV
                try:
                    self.df = pd.read_csv(ruta)
                except pd.errors.EmptyDataError:
                    self.df = pd.DataFrame()
                    self.agregar_alerta("❌ El archivo CSV está vacío.")
                    logging.error("El archivo CSV está vacío.")
                    return
                except pd.errors.ParserError as e:
                    self.df = pd.DataFrame()
                    self.agregar_alerta(f"❌ El archivo CSV tiene un formato inválido: {e}")
                    logging.error(f"ParserError al leer CSV: {e}")
                    return
                except Exception as e:
                    self.df = pd.DataFrame()
                    self.agregar_alerta(f"❌ Error inesperado al leer el CSV: {e}")
                    logging.error(f"Error inesperado al leer CSV: {e}")
                    return
                if self.df.empty:
                    self.agregar_alerta("❌ El archivo CSV no contiene datos válidos.")
                    logging.error("El archivo CSV no contiene datos válidos.")
                    return
                logging.info(f"Archivo CSV cargado: {ruta}")
                self.mostrar_tabla(self.df)
                self.agregar_alerta("✔️ Archivo cargado correctamente.")
                self.iniciar_watchdog(ruta)
            except Exception as e:
                logging.error(f"Error al cargar CSV: {e}")
                self.agregar_alerta(f"❌ Error al cargar CSV: {e}")

    def iniciar_watchdog(self, ruta_csv):
        """
        Inicia el monitoreo del archivo CSV con watchdog.
        """
        if self.observer:
            self.observer.stop()
            if self.watcher_thread and self.watcher_thread.is_alive():
                self.observer.join()
                self.watcher_thread.join() # Asegurarse de que el hilo anterior termine

        directorio = os.path.dirname(ruta_csv) # Obtener el directorio del archivo
        self.handler = CSVWatcher(ruta_csv, self.signal_emitter)
        self.observer = Observer()
        self.observer.schedule(self.handler, directorio, recursive=False)
        self.watcher_thread = threading.Thread(target=self.observer.start)
        self.watcher_thread.daemon = True # Permite que el hilo termine con la aplicación
        self.watcher_thread.start()
        logging.info(f"Watchdog iniciado para monitorear: {ruta_csv}")


    def actualizar_desde_archivo(self):
        """
        Método llamado cuando el archivo CSV monitoreado es modificado.
        Recarga el CSV y ejecuta el bot si el modo automático está activo.
        """
        try:
            for _ in range(5): # Intentar varias veces por si el archivo está siendo escrito
                try:
                    self.df = pd.read_csv(self.ruta_actual)
                    break
                except pd.errors.EmptyDataError:
                    logging.warning("El archivo CSV está vacío al intentar leer.")
                    self.agregar_alerta("⚠️ El archivo CSV está vacío.")
                    return # No hacer nada si está vacío
                except Exception as e:
                    logging.warning(f"Intento fallido de leer CSV (reintento): {e}")
                    threading.Event().wait(0.1) # Esperar un poco antes de reintentar
            else:
                raise Exception("No se pudo leer el CSV después de varios intentos.")

            logging.info("CSV modificado, ejecutando predicción automática.")
            self.ejecutar_bot() # Ejecutar el bot al detectar cambios
            self.agregar_alerta("🔄 CSV actualizado y predicción ejecutada.")

        except Exception as e:
            logging.error(f"Error al actualizar desde archivo CSV: {e}")
            self.agregar_alerta(f"❌ Error al actualizar CSV: {e}")


    def mostrar_tabla(self, df):
        """
        Muestra el contenido del DataFrame en la QTableWidget.
        """
        try:
            if df.empty:
                self.tabla.setRowCount(0)
                self.tabla.setColumnCount(0)
                self.agregar_alerta("La tabla está vacía.")
                return

            # Opción 7: Validar columnas únicas y nombres válidos
            columnas = list(df.columns)
            if len(set(columnas)) != len(columnas):
                self.agregar_alerta("❌ El archivo contiene columnas duplicadas. Renombra o elimina duplicados.")
                logging.error("Columnas duplicadas detectadas en el DataFrame.")
                return
            if any(not str(col).strip() for col in columnas):
                self.agregar_alerta("❌ El archivo contiene nombres de columna vacíos o inválidos.")
                logging.error("Nombres de columna vacíos o inválidos en el DataFrame.")
                return

            self.tabla.setRowCount(len(df))
            self.tabla.setColumnCount(len(columnas))
            self.tabla.setHorizontalHeaderLabels([str(c) for c in columnas])
            for i in range(len(df)):
                for j in range(len(columnas)):
                    try:
                        self.tabla.setItem(i, j, QTableWidgetItem(str(df.iat[i, j])))
                    except Exception as e:
                        self.tabla.setItem(i, j, QTableWidgetItem("ERROR"))
                        logging.error(f"Error al mostrar celda ({i},{j}): {e}")
            self.tabla.resizeColumnsToContents() # Ajustar el ancho de las columnas
            logging.info("Tabla actualizada en la interfaz.")
        except Exception as e:
            self.agregar_alerta(f"❌ Error al mostrar la tabla: {e}")
            logging.error(f"Error inesperado en mostrar_tabla: {e}")

    def ejecutar_bot(self):
        """
        Ejecuta la lógica principal del bot: predicción, registro, historial y gráfico.
        """
        if self.df.empty:
            self.agregar_alerta("⚠️ Carga un archivo CSV primero para ejecutar el bot.")
            logging.warning("Intento de ejecutar bot sin CSV cargado.")
            return

        try:
            logging.info("Ejecutando predicción...")
            # Aquí, 'predecir' debe ser capaz de manejar tu DataFrame y añadir la columna 'prediccion'
            self.df["prediccion"] = predecir(self.df.copy())
            logging.info("Predicción completada.")

            if not self.df.empty:
                ultima_prediccion = self.df["prediccion"].iloc[-1]
                self.prediccion_label.setText(f"Resultado: {ultima_prediccion}")
                logging.info(f"Última predicción mostrada: {ultima_prediccion}")

                # --- Lógica para determinar el resultado real y el estado ---
                # ¡IMPORTANTE! Necesitas una forma de obtener el 'resultado_real'
                # Esto es crucial para un historial preciso.
                # Aquí estoy asumiendo que el resultado real puede estar en una columna 'resultado_real' o similar
                # Si tu CSV no tiene esta columna, deberás obtenerlo de otra fuente.
                resultado_real_de_ronda = None
                estado_ronda = "N/A"
                nota_ronda = ""

                if 'resultado_real' in self.df.columns and not self.df['resultado_real'].empty:
                    valor_real = self.df['resultado_real'].iloc[-1]
                    try:
                        resultado_real_de_ronda = float(valor_real)
                    except (ValueError, TypeError):
                        resultado_real_de_ronda = None
                    if (
                        resultado_real_de_ronda is not None and
                        isinstance(ultima_prediccion, str) and
                        str(ultima_prediccion).lower() == str(valor_real).lower()
                    ):
                        estado_ronda = "ACIERTO"
                    elif "casi" in nota_ronda.lower():
                        estado_ronda = "CERCANO"
                    else:
                        estado_ronda = "FALLÓ"
                else:
                    logging.warning("Columna 'resultado_real' no encontrada en el DataFrame. Estado del historial será 'N/A'.")
                    self.agregar_alerta("⚠️ Faltó 'resultado_real' en CSV para estado del historial.")

                # Adaptar a la firma de RegistroHistorial real
                self.registro.guardar_evento(
                    prediccion=ultima_prediccion,
                    resultado=str(resultado_real_de_ronda) if resultado_real_de_ronda is not None else "N/A",
                    estado=estado_ronda,
                    nota=nota_ronda
                )
                self.cargar_historial_en_tabla() # Vuelve a cargar y mostrar el historial actualizado

                self.auge_bot_logic.verificar_alertas(ultima_prediccion)
                if self.auge_bot_logic.alert_messages:
                    for alert in self.auge_bot_logic.alert_messages:
                        self.agregar_alerta(alert)
                    self.auge_bot_logic.alert_messages = []

            self.mostrar_tabla(self.df)

            # 📊 Gráfico actualizado
            graficar_predicciones(self.df)
            self.actualizar_grafico_ui()

        except KeyError as ke:
            logging.error(f"Columna faltante en el CSV para la predicción: {ke}. Asegúrate de que tu CSV contenga las columnas necesarias (p.ej., 'frecuencia', 'ciclo_actual').", exc_info=True)
            self.agregar_alerta(f"❌ Error: Columna '{ke}' faltante en el CSV. Consulta el log.")
        except Exception as e:
            logging.error(f"Error al ejecutar el bot: {e}", exc_info=True)
            self.agregar_alerta(f"❌ Error al ejecutar el bot: {e}. Consulta el log.")

    def guardar_csv(self):
        """
        Permite al usuario guardar el DataFrame actual en un archivo CSV.
        """
        if self.df.empty:
            self.agregar_alerta("⚠️ No hay datos para guardar. Carga un CSV primero.")
            logging.warning("Intento de guardar CSV sin datos.")
            return

        ruta, _ = QFileDialog.getSaveFileName(self, "Guardar CSV", "", "Archivos CSV (*.csv)")
        if ruta:
            import os
            if os.path.exists(ruta):
                from PyQt5.QtWidgets import QMessageBox
                reply = QMessageBox.question(self, "Sobrescribir archivo", f"El archivo '{os.path.basename(ruta)}' ya existe. ¿Deseas sobrescribirlo?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                if reply != QMessageBox.Yes:
                    self.agregar_alerta("❌ Guardado cancelado por el usuario (archivo existente).")
                    return
            try:
                self.df.to_csv(ruta, index=False)
                logging.info(f"Archivo guardado exitosamente en: {ruta}")
                self.agregar_alerta(f"✅ Archivo guardado con éxito en: {os.path.basename(ruta)}")
            except Exception as e:
                logging.error(f"Error al guardar CSV: {e}")
                self.agregar_alerta(f"❌ Error al guardar CSV: {e}")

    def closeEvent(self, event):
        """
        Maneja el evento de cierre de la aplicación para detener el watchdog y liberar recursos de forma robusta.
        """
        try:
            if self.observer:
                logging.info("Cerrando bot y apagando watchdog.")
                # Detener el observer solo si está vivo
                try:
                    if hasattr(self.observer, 'is_alive') and self.observer.is_alive():
                        self.observer.stop()
                        self.observer.join(timeout=2)
                    else:
                        self.observer.stop()
                except Exception as e:
                    logging.error(f"Error al detener el observer: {e}")
                    self.agregar_alerta(f"❌ Error al detener el observer: {e}")
                # Intentar cerrar el hilo del watchdog solo si está vivo
                if self.watcher_thread and self.watcher_thread.is_alive():
                    try:
                        self.watcher_thread.join(timeout=2)
                    except Exception as e:
                        logging.error(f"Error al esperar el cierre del hilo del watchdog: {e}")
                        self.agregar_alerta(f"❌ Error al cerrar el hilo del watchdog: {e}")
                self.observer = None
                self.watcher_thread = None
        except Exception as e:
            logging.error(f"Error inesperado al cerrar la aplicación: {e}")
            self.agregar_alerta(f"❌ Error inesperado al cerrar la app: {e}")
        finally:
            super().closeEvent(event)


    # ========== MÉTODOS PARA EL HISTORIAL (AHORA SOLAMENTE EN LA UI PARA MOSTRAR) ==========
    def cargar_historial_en_tabla(self):
        """Carga el historial desde el objeto RegistroHistorial y lo muestra en la tabla."""
        datos = self.registro.cargar_historial() # Llama al método de RegistroHistorial
        self.tabla_historial.setRowCount(len(datos))
        self.tabla_historial.setColumnCount(5) # Asegurarse de que tenga 5 columnas
        self.tabla_historial.setHorizontalHeaderLabels(["Timestamp", "Predicción", "Resultado", "Estado", "Nota"])

        for i, evento in enumerate(datos):
            # Buscar claves alternativas para cada campo
            timestamp = evento.get("Timestamp", evento.get("timestamp", "N/A"))
            prediccion = evento.get("Predicción", evento.get("prediccion", "N/A"))
            resultado = evento.get("Resultado", evento.get("resultado", "N/A"))
            estado_val = evento.get("Estado", evento.get("estado", "N/A"))
            nota = evento.get("Nota", evento.get("nota", ""))

            self.tabla_historial.setItem(i, 0, QTableWidgetItem(str(timestamp)))
            self.tabla_historial.setItem(i, 1, QTableWidgetItem(str(prediccion)))
            self.tabla_historial.setItem(i, 2, QTableWidgetItem(str(resultado)))

            item_estado = QTableWidgetItem(str(estado_val))
            estado = str(estado_val).upper()

            if estado == "ACIERTO":
                item_estado.setBackground(QColor("#b3ffc2"))  # Verde claro
            elif estado == "FALLÓ":
                item_estado.setBackground(QColor("#ffb3b3"))  # Rojo claro
            elif estado == "CERCANO":
                item_estado.setBackground(QColor("#fff4b3"))  # Amarillo suave
            else:
                item_estado.setBackground(QColor("#e0e0e0")) # Gris claro para N/A o desconocido

            self.tabla_historial.setItem(i, 3, item_estado)
            self.tabla_historial.setItem(i, 4, QTableWidgetItem(str(nota)))
        self.tabla_historial.resizeColumnsToContents()
        self.tabla_historial.scrollToBottom() # Opcional: Ir al final de la tabla para ver el nuevo evento


# El punto de entrada principal para la aplicación
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    logging.info("Iniciando aplicación AugeBot Dashboard...")
    app = QApplication(sys.argv)
    dashboard = DashboardAuge()
    dashboard.show()
    sys.exit(app.exec_())