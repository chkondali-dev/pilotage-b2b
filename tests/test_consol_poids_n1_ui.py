"""Vérification UI du poids N-1 dans la répartition Magasin.

Usage : python tests/test_consol_poids_n1_ui.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from streamlit.testing.v1 import AppTest

app = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"),
                        default_timeout=240)
app.run()

assert not app.exception, [e.value for e in app.exception]

tables = [d.value for d in app.dataframe if d.value is not None]
repartition = [t for t in tables if "Type" in t.columns and "CA (TND)" in t.columns]
assert repartition, [list(t.columns) for t in tables]
cols = list(repartition[0].columns)
assert {"%", "% N-1", "Écart pt"}.issubset(cols), cols
assert abs(repartition[0]["% N-1"].sum() - 100) < 1, repartition[0]
print("OK — répartition CA par type : poids N-1 et écart en points affichés")
