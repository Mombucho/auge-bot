# ========== IMPORTS ==========
import sys
import logging
import traceback
from PyQt5.QtWidgets import QApplication
from DashboardAuge import DashboardAuge
from utils.gestor_archivos import verificar_o_crear_csv
from historial_manager import HistorialManager
from scripts.predictor import (
    cargar_config,
    cargar_modelo,
    cargar_datos,
    predecir,
    guardar_resultados,
    graficar_predicciones,
    evaluar_modelo,
    log
)

# 🔐 Configuración de logging
logging.basicConfig(
    filename="bot_auge.log",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s]: %(message)s"
)
console = logging.StreamHandler()
console.setLevel(logging.INFO)
console.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s]: %(message)s"))
logging.getLogger().addHandler(console)

# ========== FUNCIONES MODULARES ==========
def ejecutar_prediccion(config):
    ruta_csv = config["datos"].get("archivo_rondas", "")
    if not ruta_csv:
        logging.error("No se especificó archivo_rondas en config.")
        raise ValueError("Config incompleta: falta archivo_rondas")

    verificar_o_crear_csv(ruta_csv)
    logging.info(f"CSV verificado o creado: {ruta_csv}")
    print("📂 CSV verificado o creado")

    features = config["modelo"].get("features", [])
    if not features:
        logging.error("No se especificaron features en config.")
        raise ValueError("Config incompleta: falta 'features'")

    df = cargar_datos(ruta_csv, features)
    logging.info(f"Datos cargados. Forma: {df.shape}")
    print(f"📊 Datos cargados: {df.shape}")


    ruta_modelo = config["modelo"].get("archivo_modelo", "")
    try:
        modelo = cargar_modelo(ruta_modelo)
        logging.info("Modelo cargado.")
        print("🤖 Modelo cargado")
    except FileNotFoundError as e:
        logging.error(str(e))
        print(f"❌ {e}")
        raise SystemExit(f"No se encontró el modelo en la ruta '{ruta_modelo}'.\nPor favor, entrena el modelo o verifica la ruta en config.json.")

    predicciones = predecir(modelo, df, features)
    logging.info("Predicciones generadas.")
    print("📈 Predicciones generadas")

    guardar_resultados(df, predicciones, "resultados/predicciones.csv")
    logging.info("Resultados guardados.")
    print("💾 Resultados guardados en 'resultados/predicciones.csv'")

    graficar_predicciones(predicciones)
    logging.info("Gráfico generado.")
    print("📉 Gráfico de predicciones generado")

    return df, predicciones

def registrar_evento(historial: HistorialManager, predicciones: list):
    historial.agregar_evento(
        ciclo="Ciclo 3",
        evento="Evaluación",
        modelo="AugePredictor_v4",
        prediccion=predicciones[-1],
        real=None,
        notas="Predicción automática realizada",
        parametros={"temporizador": "20s"},
        estado={"completo": False, "destacado": False, "alerta": False},
        visualizaciones={"grafico_generado": True, "tipo_grafico": "line"}
    )
    logging.info("Evento registrado en historial.")
    print("📝 Evento registrado en historial")

def inicializar_gui():
    app = QApplication(sys.argv)

    try:
        with open("style.qss", "r") as style_file:
            app.setStyleSheet(style_file.read())
        logging.info("Estilo aplicado correctamente.")
        print("🎨 Estilo 'style.qss' aplicado")
    except FileNotFoundError:
        logging.warning("No se encontró 'style.qss'.")
        print("⚠️ No se encontró 'style.qss'. Se usará estilo predeterminado.")
    except Exception as e:
        logging.error(f"Error al cargar estilo: {e}", exc_info=True)
        print(f"❌ Error al cargar estilo: {e}")

    ventana = DashboardAuge()
    ventana.show()
    logging.info("DashboardAuge iniciado.")
    print("✅ GUI iniciada y mostrada.")
    sys.exit(app.exec_())

# ========== MAIN ==========
def main():
    try:
        print("🚀 Iniciando ejecución del bot...")
        logging.info("Iniciando ejecución del bot.")

        config = cargar_config()
        logging.info("Configuración cargada.")
        print("🔍 Config cargado correctamente")

        if not config["modelo"].get("usar_modelo_predictivo", False):
            logging.info("Predicción automática desactivada.")
            print("⏹️ Predicción automática desactivada en config.json. No se iniciará la GUI.")
            return

        df, predicciones = ejecutar_prediccion(config)

        # 📊 Evaluación de precisión (si hay columna de reales)
        if "real" in df.columns:
            resultado = evaluar_modelo(df["real"].tolist(), predicciones)
            print("📋 Métricas de evaluación:", resultado)
            logging.info(f"Métricas: {resultado}")

        registrar_evento(HistorialManager(), predicciones)

    except Exception:
        logging.error("💥 Error durante la ejecución principal:", exc_info=True)
        print("❌ Error capturado:", traceback.format_exc())
        return

    # 🖼️ Inicializar GUI
    try:
        inicializar_gui()
    except Exception:
        logging.error("💥 Error al iniciar la GUI:", exc_info=True)
        print("❌ Error al iniciar la GUI:", traceback.format_exc())

# 🔁 Ejecutar
if __name__ == "__main__":
    main()
