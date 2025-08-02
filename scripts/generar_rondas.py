import os
import pandas as pd

# Crear carpeta si no existe
ruta = "c:/auge-bot/rondas"
os.makedirs(ruta, exist_ok=True)

# Crear datos ficticios
df = pd.DataFrame({
    "feature1": [10, 15],
    "feature2": [20, 25],
    "feature3": [30, 35]
})

# Guardar como CSV
df.to_csv(os.path.join(ruta, "rondas_julio.csv"), index=False)
print("✅ Archivo de rondas creado con datos ficticios.")
