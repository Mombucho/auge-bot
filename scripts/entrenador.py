import json
import os
import pandas as pd
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

# 🔔 Logger personalizado
def log(msg):
    print(f"[BOT 🔍] {msg}")

# 📁 Cargar configuración
with open("config.json", "r") as f:
    config = json.load(f)

# 🧠 Activar entrenamiento si está habilitado
if not config["modelo"]["entrenamiento_automatico"]:
    log("Entrenamiento automático desactivado en config.json.")
    exit()

# 📂 Extraer rutas y parámetros
archivo_rondas = config["datos"]["archivo_rondas"]
features = config["modelo"]["features"]
target = config["modelo"]["target"]
archivo_modelo = config["modelo"]["archivo_modelo"]
archivo_salida = config["salida"]["archivo_salida"]

# 📊 Leer CSV
try:
    df = pd.read_csv(archivo_rondas)
    log(f"Archivo de rondas cargado: {archivo_rondas}")
except Exception as e:
    raise FileNotFoundError(f"No se pudo leer el archivo: {e}")

# ✅ Validar columnas
faltantes = set(features + [target]) - set(df.columns)
if faltantes:
    raise ValueError(f"Faltan columnas necesarias: {faltantes}")

# 🚫 Validar nulos
if df[features + [target]].isnull().any().any():
    raise ValueError("Hay valores nulos en las columnas requeridas.")

# 🔢 Validar tipos numéricos
for col in features:
    if not pd.api.types.is_numeric_dtype(df[col]):
        raise TypeError(f"La columna '{col}' no es numérica.")

# 🧪 Separar datos
X = df[features]
y = df[target]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 🧠 Entrenar modelo
modelo = xgb.XGBClassifier(use_label_encoder=False, eval_metric="logloss")
modelo.fit(X_train, y_train)
log("Modelo XGBoost entrenado correctamente.")

# 📈 Evaluar precisión
y_pred = modelo.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)
log(f"Precisión del modelo: {accuracy:.4f}")

# 💾 Guardar modelo
os.makedirs(os.path.dirname(archivo_modelo), exist_ok=True)
modelo.save_model(archivo_modelo)
log(f"Modelo guardado en: {archivo_modelo}")

# 📁 Guardar métricas
os.makedirs(os.path.dirname(archivo_salida), exist_ok=True)
with open(archivo_salida, "w") as f:
    json.dump({
        "modelo": "xgboost",
        "accuracy": accuracy,
        "features": features,
        "target": target
    }, f, indent=2)
log(f"Métricas guardadas en: {archivo_salida}")
