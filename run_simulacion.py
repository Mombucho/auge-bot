import os
import json
from datetime import datetime
import matplotlib.pyplot as plt

# ------------------------ UTILIDADES ------------------------

def cargar_config(ruta):
    if not os.path.exists(ruta):
        raise FileNotFoundError(f"Archivo de configuración no encontrado: {ruta}")
    with open(ruta, "r", encoding="utf-8") as file:
        return json.load(file)

def preparar_rutas(config, fecha, base_dir="logs"):
    carpeta = os.path.join(base_dir, fecha)
    os.makedirs(carpeta, exist_ok=True)

    config["logging"]["archivo_log"] = os.path.join(carpeta, f"validacion_{fecha}.log")
    config["logging"]["archivo_validacion"] = os.path.join(carpeta, f"validacion_{fecha}.json")
    config["salida"]["archivo_salida"] = os.path.join(carpeta, f"resultados_{fecha}.json")
    config["visualizacion"]["archivo_grafico"] = os.path.join(carpeta, f"grafico_{fecha}.png")

    return carpeta, config

def generar_grafico(path):
    fig, ax = plt.subplots()
    ax.plot([1, 2, 3], [4, 5, 6], marker='o', linestyle='--', color='teal')
    ax.set_title("Resultados de simulación")
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(path)
    plt.close()

def generar_readme(path, config, ciclos, anomalias, resultados, mejor_modelo, modelos):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# Registro de simulación - {fecha_actual}\n\n")
        f.write("## Parámetros de simulación\n")
        f.write(f"- Rondas simuladas: {config['simulacion']['rondas_a_simular']}\n")
        f.write(f"- Modo: {config['simulacion']['modo']}\n")
        f.write(f"- Umbral de confianza: {config['simulacion']['umbral_confianza']}\n\n")

        f.write("## Modelos evaluados\n")
        for modelo in modelos:
            f.write(f"- {modelo}\n")
        f.write(f"\nMejor modelo: {mejor_modelo}\n\n")

        f.write("## Métricas de evaluación\n")
        for k, v in resultados.items():
            f.write(f"- {k}: {v:.4f}\n")

        f.write("\n## Ciclos detectados\n")
        f.write(f"- Total: {len(ciclos)}\n")
        if ciclos:
            f.write(f"- Ejemplo: {ciclos[0]}\n")

        f.write("\n## Anomalías encontradas\n")
        f.write(f"- Total: {len(anomalias)}\n")
        if anomalias:
            f.write(f"- Ejemplo: {anomalias[0]}\n")

        f.write(f"\n## Visualización generada\n![Gráfico]({os.path.basename(config['visualizacion']['archivo_grafico'])})\n")
        f.write(f"\n---\nGenerado automáticamente por AugeBot - {fecha_actual}\n")

# ------------------------ EJECUCIÓN ------------------------

# Fecha y carga
fecha_actual = datetime.now().strftime("%Y-%m-%d")
ruta_config = "c:/auge-bot/config.json"
config = cargar_config(ruta_config)
carpeta_base, config = preparar_rutas(config, fecha_actual)

# Simulación (ejemplo)
rondas_simuladas = config["simulacion"]["rondas_a_simular"]
modelos_comparados = ["xgboost", "random_forest"]
mejor_modelo = "xgboost"
resultados_evaluacion = {"accuracy": 0.8733, "f1_score": 0.8459, "recall": 0.8112}
ciclos_detectados = [{"inicio": 10, "fin": 22, "patrón": "alto-bajo"}]
anomalías = [{"tipo": "salto", "posición": 57}]

# Visualización
if config["visualizacion"].get("mostrar_grafico"):
    generar_grafico(config["visualizacion"]["archivo_grafico"])

# README
readme_path = os.path.join(carpeta_base, "README.md")
generar_readme(readme_path, config, ciclos_detectados, anomalías, resultados_evaluacion, mejor_modelo, modelos_comparados)
