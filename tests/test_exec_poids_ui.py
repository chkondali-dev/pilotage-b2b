"""Vérification UI du filtre d'année local dans Vue Exécutive.

Usage : python tests/test_exec_poids_ui.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from streamlit.testing.v1 import AppTest

app = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"),
                        default_timeout=240)
app.run()

assert not app.exception, [e.value for e in app.exception]
labels = [s.label for s in app.selectbox]
assert "Année (poids)" in labels, labels
assert "Périmètre (poids)" in labels, labels
print("OK — filtres Année (poids) et Périmètre (poids) présents dans le dashboard")
