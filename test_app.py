from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "¡Hola, Giuli! El servidor Flask está funcionando correctamente."

if __name__ == "__main__":
    app.run(debug=True)
import streamlit as st

st.set_page_config(page_title="Panel Auge", layout="centered")

st.title("🔮 Panel de Simulación - Auge Bot")
st.subheader("Bienvenida, Giuli 🧠")
st.markdown("Este panel te permite visualizar y simular ciclos del sistema *Auge*. ¡Explorá y ajustá los parámetros para descubrir patrones!")

# Entrada numérica
rondas = st.slider("Seleccioná cantidad de rondas a analizar", min_value=10, max_value=100, value=30, step=10)

# Botón para simular
if st.button("🔁 Simular ciclo"):
    st.success(f"Simulación de {rondas} rondas ejecutada correctamente.")
    st.line_chart([((i * 7) % 37) for i in range(rondas)])

# Sección informativa
st.markdown("---")
st.info("Esta es una versión inicial. Pronto podrás integrar tu modelo de predicción con XGBoost y visualizar ciclos en tiempo real.")

# Footer
st.caption("Versión 0.1 - Auge Bot powered by Giuli ⚙️")
