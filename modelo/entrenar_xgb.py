import json
import logging
from pathlib import Path
from typing import Tuple, Dict, Any, List

import pandas as pd
import joblib
from xgboost import XGBClassifier
from sklearn.model_selection import GridSearchCV
from sklearn.metrics import accuracy_score, f1_score, recall_score

# 🪵 Configurar logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# 📄 Cargar configuración desde config.json
def cargar_config(path: str = "config.json") -> Dict[str, Any]:
    ruta = Path(__file__).resolve().parent.parent / path
    if not ruta.exists():
        raise FileNotFoundError(f"⚠️ Archivo no encontrado: {ruta}")
    return json.loads(ruta.read_text())

# 📊 Cargar datos y preparar X / y
def cargar_datos(ruta_csv: str, features: List[str], target: str) -> Tuple[pd.DataFrame, pd.Series]:
    ruta = Path(ruta_csv)
    if not ruta.exists():
        raise FileNotFoundError(f"⚠️ CSV no encontrado: {ruta_csv}")
    df = pd.read_csv(ruta)

    columnas_necesarias = set(features + [target])
    if not columnas_necesarias.issubset(df.columns):
        faltantes = columnas_necesarias - set(df.columns)
        raise ValueError(f"❌ Columnas faltantes en el CSV: {faltantes}")

    return df[features], df[target]

# 🔍 Entrenamiento optimizado con GridSearchCV
def entrenar_xgb(X: pd.DataFrame, y: pd.Series) -> XGBClassifier:
    modelo = XGBClassifier(use_label_encoder=False, eval_metric='logloss')

    parametros = {
        'n_estimators': [50, 100],
        'max_depth': [3, 5, 7],
        'learning_rate': [0.05, 0.1, 0.3]
    }

    grid = GridSearchCV(modelo, parametros, cv=3, scoring='accuracy', n_jobs=-1)
    grid.fit(X, y)

    logging.info(f"🏆 Mejor combinación de hiperparámetros: {grid.best_params_}")
    return grid.best_estimator_

# 📋 Evaluar modelo con métricas
def evaluar_modelo(modelo: XGBClassifier, X: pd.DataFrame, y: pd.Series) -> Dict[str, float]:
    y_pred = modelo.predict(X)
    resultado = {
        "accuracy": round(accuracy_score(y, y_pred), 3),
        "f1_score": round(f1_score(y, y_pred, average='weighted'), 3),
        "recall": round(recall_score(y, y_pred, average='weighted'), 3)
    }
    logging.info(f"📊 Métricas de evaluación: {resultado}")
    print(f"📈 Evaluación del modelo:\n{json.dumps(resultado, indent=2)}")
    return resultado

# 💾 Guardar el modelo entrenado
def guardar_modelo(modelo: XGBClassifier, ruta: str) -> None:
    ruta_modelo = Path(ruta)
    ruta_modelo.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(modelo, ruta_modelo)
    logging.info(f"📦 Modelo guardado en: {ruta_modelo}")
    print(f"✅ Modelo guardado en: {ruta_modelo}")

# 🚀 MAIN
def main() -> None:
    try:
        config = cargar_config()
        modelo_config = config["modelo"]
        datos_config = config["datos"]

        features = modelo_config["features"]
        target = modelo_config["target"]
        ruta_csv = datos_config["archivo_rondas"]
        ruta_modelo = modelo_config["archivo_modelo"]

        logging.info("📥 Iniciando entrenamiento del modelo XGBoost...")
        X, y = cargar_datos(ruta_csv, features, target)
        modelo_optimo = entrenar_xgb(X, y)
        evaluar_modelo(modelo_optimo, X, y)
        guardar_modelo(modelo_optimo, ruta_modelo)

        logging.info("✅ Entrenamiento completado exitosamente.")
    except Exception as e:
        logging.error("💥 Error durante el entrenamiento:", exc_info=True)
        print(f"❌ Error durante el entrenamiento:\n{e}")

if __name__ == "__main__":
    main()
