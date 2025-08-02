# gestor_archivos.py
import os
import pandas as pd

def verificar_o_crear_csv(ruta):
    """
    Verifica si el archivo existe. Si no, lo crea con datos ficticios.
    """
    if not os.path.exists(ruta):
        print("📂 Archivo no encontrado. Generando archivo de prueba...")

        df = pd.DataFrame({
            "feature1": [10, 15],
            "feature2": [20, 25],
            "feature3": [30, 35]
        })

        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        df.to_csv(ruta, index=False)

        print("✅ Archivo creado exitosamente.")
    else:
        print("📄 Archivo encontrado. Continuando con la ejecución.")
