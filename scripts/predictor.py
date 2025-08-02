import os
import json
import pandas as pd
import joblib
import logging
import matplotlib.pyplot as plt
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from typing import List, Any, Dict

# 🛠️ Configuración del logger
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 🔍 Cargar configuración desde config.json
def cargar_config() -> Dict[str, Any]:
    config_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'config.json'))

    if not os.path.exists(config_path):
        logging.error(f"Archivo de configuración no encontrado: {config_path}")
        raise FileNotFoundError(f"⚠️ Archivo no encontrado: {config_path}")

    with open(config_path, 'r') as archivo:
        config = json.load(archivo)

    modelo_keys = ["usar_modelo_predictivo", "archivo_modelo", "features"]
    datos_keys = ["archivo_rondas"]

    for key in modelo_keys:
        if key not in config.get("modelo", {}):
            logging.warning(f"🔎 Faltante en sección 'modelo': '{key}'")

    for key in datos_keys:
        if key not in config.get("datos", {}):
            logging.warning(f"🔎 Faltante en sección 'datos': '{key}'")

    return config

# 📂 Cargar modelo
def cargar_modelo(ruta: str) -> Any:
    if not os.path.exists(ruta):
        logging.error(f"Modelo no encontrado: {ruta}")
        raise FileNotFoundError(f"⚠️ Modelo no encontrado: {ruta}")
    return joblib.load(ruta)

# 📊 Cargar datos
def cargar_datos(ruta_csv: str, columnas_features: List[str]) -> pd.DataFrame:
    if not os.path.exists(ruta_csv):
        logging.error(f"CSV no encontrado: {ruta_csv}")
        raise FileNotFoundError(f"⚠️ CSV no encontrado: {ruta_csv}")
    df = pd.read_csv(ruta_csv)

    faltantes = [col for col in columnas_features if col not in df.columns]
    if faltantes:
        raise ValueError(f"❌ Columnas faltantes en CSV: {faltantes}")
    
    return df[columnas_features]

# 📈 Predicción
def predecir(modelo: Any, df: pd.DataFrame, columnas_features: List[str]) -> List[float]:
    try:
        return modelo.predict(df[columnas_features])
    except Exception as e:
        logging.exception("Error al predecir")
        raise RuntimeError(f"❌ Error al predecir: {e}")

# 💾 Guardar resultados
def guardar_resultados(df: pd.DataFrame, predicciones: List[float], salida: str) -> None:
    df_resultado = df.copy()
    df_resultado['prediccion'] = predicciones
    os.makedirs(os.path.dirname(salida), exist_ok=True)
    df_resultado.to_csv(salida, index=False)
    logging.info(f"📁 Resultados guardados en {salida}")

# 📉 Gráfico simple
def graficar_predicciones(predicciones: List[float], titulo: str = "📈 Predicciones", color: str = "royalblue") -> None:
    plt.figure(figsize=(10, 5))
    plt.plot(predicciones, label='Predicción', color=color)
    plt.title(titulo)
    plt.xlabel("Índice")
    plt.ylabel("Valor predicho")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()

# 📊 Evaluación individual
def evaluar_modelo(y_verdaderos: List[float], y_predichos: List[float]) -> Dict[str, float]:
    return {
        "MAE": mean_absolute_error(y_verdaderos, y_predichos),
        "MSE": mean_squared_error(y_verdaderos, y_predichos),
        "R2": r2_score(y_verdaderos, y_predichos)
    }

# 🔍 Comparar múltiples modelos
def comparar_modelos(df: pd.DataFrame, config: Dict[str, Any]) -> Dict[str, Dict[str, float]]:
    resultados = {}
    modelos_config = config["modelo"].get("modelos", [])
    features = config["modelo"].get("features", [])
    y_verdaderos = df[config["modelo"].get("target", "")].tolist() if config["modelo"].get("target", "") in df.columns else None

    for modelo_info in modelos_config:
        tipo = modelo_info.get("tipo", "modelo_desconocido")
        ruta = modelo_info.get("archivo", "")
        try:
            modelo = cargar_modelo(ruta)
            predicciones = predecir(modelo, df, features)
            resultados[tipo] = evaluar_modelo(y_verdaderos, predicciones) if y_verdaderos else {"predicción": predicciones}
            logging.info(f"✅ Modelo '{tipo}' evaluado exitosamente")
        except Exception as e:
            logging.error(f"❌ Error al evaluar modelo '{tipo}': {e}")
            resultados[tipo] = {"error": str(e)}

    return resultados

# 📋 Logger auxiliar
def log(mensaje: str) -> None:
    logging.info(mensaje)
