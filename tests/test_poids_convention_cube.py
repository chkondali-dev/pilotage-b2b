"""Vérifications assert-based du poids conventionnel / CA global.

Usage : python tests/test_poids_convention_cube.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from data.transforms import load_cube_magasin
from metrics.kpi import poids_convention_cube, mask_tunisair, retirer_tunisair_du_cube

# Cube brut : lignes de total annuel + 2 magasins, dont un jour N-1 au-delà
# du dernier jour N (doit être tronqué).
raw = pd.DataFrame([
    ["TEMPS ATMD", None, None],
    ["CA TTC ART", "Étiquettes de colonnes", None],
    ["Étiquettes de lignes", "16 - MG CITY NABEUL", "61 - BATAM JEAN JAURES"],
    ["2025", None, None],
    ["2025-01-01", 100, 200],
    ["2025-01-02", 100, 200],
    ["2025-01-03", 500, 500],   # jour sans équivalent en N → exclu
    ["2026", None, None],
    ["2026-01-01", 200, 300],
    ["2026-01-02", 200, None],  # case vide → ignorée
], columns=["col0", "col1", "col2"])
code = pd.DataFrame([
    [103, 16, "MG CITY NABEUL", "MG"],
    [105, 61, "BATAM JEAN JAURES", "BATAM"],
], columns=["Code Navision", "Code Business Central", "Unité", "enseigne"])

cube = load_cube_magasin(raw, code)
assert len(cube) == 9, cube
assert set(cube["Jour"]) == {1, 2, 3}
assert set(cube["Enseigne"]) == {"MG", "BATAM"}
assert cube[cube["Année"] == 2026]["CA Magasin"].sum() == 700


def _vc(annee, jour, magasin, enseigne, montant, type_vente="VC.CONV."):
    return {
        "Année": annee, "Mois": 1, "Jour": jour,
        "Date": pd.Timestamp(annee, 1, jour),
        "Magasin": magasin, "Enseigne": enseigne,
        "Montant TTC": montant, "Type vente à crédit": type_vente,
    }


vc = pd.DataFrame([
    _vc(2025, 1, "MG CITY NABEUL", "MG", 20),
    _vc(2025, 1, "BATAM JEAN JAURES", "BATAM", 60),
    _vc(2025, 2, "MG CITY NABEUL", "MG", 20),
    _vc(2025, 2, "BATAM JEAN JAURES", "BATAM", 60),
    _vc(2025, 3, "MG CITY NABEUL", "MG", 250),   # jour exclu de N-1
    _vc(2025, 3, "BATAM JEAN JAURES", "BATAM", 250),
    _vc(2026, 1, "MG CITY NABEUL", "MG", 40),
    _vc(2026, 1, "BATAM JEAN JAURES", "BATAM", 90),
    _vc(2026, 2, "MG CITY NABEUL", "MG", 40),
    _vc(2026, 2, "BATAM JEAN JAURES", "BATAM", 90),
    _vc(2026, 2, "MG CITY NABEUL", "MG", 999, "VC.PARTIC."),  # hors convention
])

r = poids_convention_cube(cube, vc, 2026)
# N : cube 700, VC.CONV. 260 (la ligne VC.PARTIC. est exclue)
assert r["ca_global"] == 700, r["ca_global"]
assert r["ca_conv"] == 260, r["ca_conv"]
assert r["ca_reste"] == 440
assert r["poids_pct"] == 37.1, r["poids_pct"]
# N-1 tronquée au jour 2 : cube 600, convention 160 (pas 1600 / 660)
assert r["ca_global_n1"] == 600, r["ca_global_n1"]
assert r["ca_conv_n1"] == 160, r["ca_conv_n1"]
assert r["poids_n1_pct"] == 26.7, r["poids_n1_pct"]
assert r["ecart_pt"] == 10.4, r["ecart_pt"]
assert r["nb_sans_correspondance"] == 0

_bat = r["par_enseigne"].set_index("Enseigne").loc["BATAM"]
assert _bat["CA global"] == 300 and _bat["CA conv"] == 180
assert r["par_magasin"].set_index("Magasin").loc["MG CITY NABEUL"]["Poids %"] == 20.0

# Sans donnée N : pas de base → NaN, jamais 0 % ou +100 % fictif.
r0 = poids_convention_cube(cube, vc, 2027)
assert pd.isna(r0["poids_pct"]) and pd.isna(r0["ecart_pt"])
assert r0["par_magasin"].empty

# Poids mois par mois : même troncature N-1 (jour 3 exclu) et colonnes N / N-1.
def _row(annee, mois, jour, ca, conv):
    return {
        "Date": pd.Timestamp(annee, mois, jour), "Année": annee, "Mois": mois,
        "Jour": jour, "Magasin": "M1", "Enseigne": "MG",
        "CA Magasin": ca, "Montant TTC": conv, "Type vente à crédit": "VC.CONV.",
    }


_month = pd.DataFrame([
    _row(2025, 1, 1, 100, 10), _row(2025, 1, 3, 500, 500),
    _row(2025, 2, 1, 50, 5), _row(2025, 2, 2, 50, 5), _row(2025, 2, 3, 500, 500),
    _row(2026, 1, 1, 100, 20),
    _row(2026, 2, 1, 100, 25), _row(2026, 2, 2, 100, 25),
])
rm = poids_convention_cube(
    _month[["Date", "Année", "Mois", "Jour", "Magasin", "Enseigne", "CA Magasin"]],
    _month[["Date", "Année", "Mois", "Jour", "Magasin", "Enseigne",
            "Montant TTC", "Type vente à crédit"]],
    2026,
)
pm = rm["par_mois"].set_index("Mois")
assert list(pm.index) == [1, 2], pm
assert pm.loc[1, "CA global"] == 100 and pm.loc[1, "CA conv"] == 20
assert pm.loc[1, "Poids %"] == 20.0 and pm.loc[1, "Poids N-1 %"] == 10.0
assert pm.loc[1, "Écart pt"] == 10.0
assert pm.loc[2, "CA global"] == 200 and pm.loc[2, "CA conv"] == 50
assert pm.loc[2, "Poids %"] == 25.0 and pm.loc[2, "Poids N-1 %"] == 10.0
assert pm.loc[2, "Mois Nom"] == "Fév"
assert rm["poids_pct"] == 23.3 and rm["poids_n1_pct"] == 10.0

# Filtre hors Tunisair : règle partagée et cube ajusté du même montant.
_noms = pd.DataFrame({"Nom": ["TUNIS AIR", "TUNISAIR  HANDLING", "AUTRE CLIENT", None]})
assert mask_tunisair(_noms).tolist() == [True, True, False, False]

_cube_adj = pd.DataFrame([
    {"Année": 2026, "Mois": 1, "Jour": 1, "Magasin": "M1", "CA Magasin": 1000},
    {"Année": 2026, "Mois": 1, "Jour": 2, "Magasin": "M1", "CA Magasin": 500},
])
_vc_adj = pd.DataFrame([
    {"Année": 2026, "Mois": 1, "Jour": 1, "Magasin": "M1", "Nom": "TUNIS AIR",
     "Montant TTC": 100},
    {"Année": 2026, "Mois": 1, "Jour": 1, "Magasin": "M1", "Nom": "AUTRE",
     "Montant TTC": 50},
])
_adj = retirer_tunisair_du_cube(_cube_adj, _vc_adj)
assert list(_adj.columns) == list(_cube_adj.columns)
assert _adj["CA Magasin"].tolist() == [900, 500]
assert retirer_tunisair_du_cube(
    _cube_adj, _vc_adj[_vc_adj["Nom"] == "AUTRE"]
)["CA Magasin"].tolist() == [1000, 500]

_vc_noht = _vc_adj[_vc_adj["Nom"] == "AUTRE"].copy()
_r_ht = poids_convention_cube(_adj, _vc_noht, 2026)
assert _r_ht["ca_global"] == 1400 and _r_ht["ca_conv"] == 50

print("OK — parseur cube, troncature N-1, VC.CONV., poids mois, filtre hors Tunisair")
