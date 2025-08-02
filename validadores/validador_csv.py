import json
import logging
from pathlib import Path
from typing import List, Dict
import pandas as pd
from difflib import get_close_matches
from datetime import datetime

# 🪵 Configuración de logging completa con log por fecha
def configurar_logging():
    fecha_actual = datetime.now().strftime("%Y-%m-%d")
    nombre_log = f"validacion_{fecha_actual}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(nombre_log, mode="a", encoding="utf-8"),
            logging.StreamHandler()
        ]
    )
    logging.info(f"📂 Logging inicializado: {nombre_log}")

# 📄 Cargar configuración
def cargar_config(ruta_config: str = "config.json") -> Dict:
    ruta = Path(ruta_config).resolve()
    if not ruta.exists():
        raise FileNotFoundError(f"⚠️ Archivo de configuración no encontrado: {ruta}")
    logging.info(f"📖 Configuración cargada desde: {ruta}")
    return json.loads(ruta.read_text())

# 🧠 Sugerencias por similitud de nombre
def generar_sugerencias(faltantes: List[str], presentes: List[str]) -> Dict[str, List[str]]:
    sugerencias = {}
    for faltante in faltantes:
        coincidencias = get_close_matches(faltante, presentes, n=3, cutoff=0.6)
        if coincidencias:
            sugerencias[faltante] = coincidencias
    return sugerencias

# 🔍 Validar estructura del CSV
def validar_columnas(ruta_csv: str, columnas_requeridas: List[str]) -> Dict:
    ruta = Path(ruta_csv).resolve()
    if not ruta.exists():
        raise FileNotFoundError(f"❌ No se encontró el archivo CSV: {ruta}")

    df = pd.read_csv(ruta)
    columnas_presentes = df.columns.tolist()
    columnas_vacias = [col for col in columnas_requeridas if col in df.columns and df[col].isnull().all()]
    faltantes = [col for col in columnas_requeridas if col not in columnas_presentes]

    reporte = {
        "archivo": str(ruta),
        "columnas_requeridas": columnas_requeridas,
        "columnas_encontradas": columnas_presentes,
        "columnas_faltantes": faltantes,
        "columnas_vacias": columnas_vacias,
        "sugerencias": generar_sugerencias(faltantes, columnas_presentes),
        "valido": not faltantes
    }

    return reporte

# 📝 Guardar el reporte en JSON
def guardar_reporte_json(reporte: Dict, salida: str = "validacion.json") -> None:
    Path(salida).write_text(json.dumps(reporte, indent=4, ensure_ascii=False))
    logging.info(f"🧾 Reporte guardado en: {salida}")

# 📋 Mostrar resultados por consola
def mostrar_reporte(reporte: Dict) -> None:
    print(f"\n📁 Validación del archivo: {reporte['archivo']}")
    print(f"\n📌 Columnas requeridas: {reporte['columnas_requeridas']}")

    if reporte["columnas_faltantes"]:
        print(f"\n❌ Columnas faltantes: {reporte['columnas_faltantes']}")
        if reporte["sugerencias"]:
            print("\n🔍 Sugerencias por similitud:")
            for clave, matches in reporte["sugerencias"].items():
                print(f" - {clave} → posibles coincidencias: {matches}")
    else:
        print("\n✅ Todas las columnas requeridas están presentes.")

    if reporte["columnas_vacias"]:
        print(f"\n⚠️ Columnas presentes pero vacías: {reporte['columnas_vacias']}")

    print("\n🧾 Columnas disponibles en el CSV:")
    for col in reporte["columnas_encontradas"]:
        print(f" • {col}")

# 🔁 Chequeo previo al entrenamiento
def validar_datos_antes_de_entrenar(ruta_csv: str, columnas: List[str]) -> bool:
    reporte = validar_columnas(ruta_csv, columnas)
    mostrar_reporte(reporte)
    guardar_reporte_json(reporte)
    return reporte["valido"]

# 🚀 MAIN
def main() -> None:
    try:
        configurar_logging()
        config = cargar_config()
        modelo_config = config["modelo"]
        datos_config = config["datos"]

        columnas = modelo_config["features"] + [modelo_config["target"]]
        ruta_csv = datos_config["archivo_rondas"]

        # ✅ Validación previa al entrenamiento
        if not validar_datos_antes_de_entrenar(ruta_csv, columnas):
            logging.error("🚫 Datos inválidos. Entrenamiento cancelado.")
            return

        logging.info("🧠 Datos válidos. Iniciando entrenamiento... (aquí va tu lógica de entrenamiento)")

    except Exception as e:
        logging.exception("💥 Error durante la validación o carga")

if __name__ == "__main__":
    main()
