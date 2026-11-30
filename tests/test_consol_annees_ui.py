"""Vérification UI du filtre Année(s) dans la consolidation Magasin.

Usage : python tests/test_consol_annees_ui.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from streamlit.testing.v1 import AppTest

app = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"),
                        default_timeout=240)
app.run()

assert not app.exception, [e.value for e in app.exception]
ms_labels = [w.label for w in app.multiselect]
assert "Année(s)" in ms_labels, ms_labels
date_labels = [w.label for w in app.date_input]
assert "Période" not in date_labels, date_labels
print("OK — consolidation Magasin : filtre Année(s) à la place de Période")
