from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout
import sys

app = QApplication(sys.argv)
ventana = QWidget()
ventana.setWindowTitle("🧪 Test PyQt5")

layout = QVBoxLayout()
layout.addWidget(QLabel("✅ Si ves esto, la GUI funciona"))
ventana.setLayout(layout)

ventana.show()
sys.exit(app.exec_())
