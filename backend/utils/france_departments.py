"""Build 243 — départements français (code, nom, région), source : frontend/src/data/france-locations.js."""
import unicodedata

DEPARTEMENTS = {
    "01": ("Ain", "Auvergne-Rhône-Alpes"),
    "02": ("Aisne", "Hauts-de-France"),
    "03": ("Allier", "Auvergne-Rhône-Alpes"),
    "04": ("Alpes-de-Haute-Provence", "Provence-Alpes-Côte d'Azur"),
    "05": ("Hautes-Alpes", "Provence-Alpes-Côte d'Azur"),
    "06": ("Alpes-Maritimes", "Provence-Alpes-Côte d'Azur"),
    "07": ("Ardèche", "Auvergne-Rhône-Alpes"),
    "08": ("Ardennes", "Grand Est"),
    "09": ("Ariège", "Occitanie"),
    "10": ("Aube", "Grand Est"),
    "11": ("Aude", "Occitanie"),
    "12": ("Aveyron", "Occitanie"),
    "13": ("Bouches-du-Rhône", "Provence-Alpes-Côte d'Azur"),
    "14": ("Calvados", "Normandie"),
    "15": ("Cantal", "Auvergne-Rhône-Alpes"),
    "16": ("Charente", "Nouvelle-Aquitaine"),
    "17": ("Charente-Maritime", "Nouvelle-Aquitaine"),
    "18": ("Cher", "Centre-Val de Loire"),
    "19": ("Corrèze", "Nouvelle-Aquitaine"),
    "21": ("Côte-d'Or", "Bourgogne-Franche-Comté"),
    "22": ("Côtes-d'Armor", "Bretagne"),
    "23": ("Creuse", "Nouvelle-Aquitaine"),
    "24": ("Dordogne", "Nouvelle-Aquitaine"),
    "25": ("Doubs", "Bourgogne-Franche-Comté"),
    "26": ("Drôme", "Auvergne-Rhône-Alpes"),
    "27": ("Eure", "Normandie"),
    "28": ("Eure-et-Loir", "Centre-Val de Loire"),
    "29": ("Finistère", "Bretagne"),
    "2A": ("Corse-du-Sud", "Corse"),
    "2B": ("Haute-Corse", "Corse"),
    "30": ("Gard", "Occitanie"),
    "31": ("Haute-Garonne", "Occitanie"),
    "32": ("Gers", "Occitanie"),
    "33": ("Gironde", "Nouvelle-Aquitaine"),
    "34": ("Hérault", "Occitanie"),
    "35": ("Ille-et-Vilaine", "Bretagne"),
    "36": ("Indre", "Centre-Val de Loire"),
    "37": ("Indre-et-Loire", "Centre-Val de Loire"),
    "38": ("Isère", "Auvergne-Rhône-Alpes"),
    "39": ("Jura", "Bourgogne-Franche-Comté"),
    "40": ("Landes", "Nouvelle-Aquitaine"),
    "41": ("Loir-et-Cher", "Centre-Val de Loire"),
    "42": ("Loire", "Auvergne-Rhône-Alpes"),
    "43": ("Haute-Loire", "Auvergne-Rhône-Alpes"),
    "44": ("Loire-Atlantique", "Pays de la Loire"),
    "45": ("Loiret", "Centre-Val de Loire"),
    "46": ("Lot", "Occitanie"),
    "47": ("Lot-et-Garonne", "Nouvelle-Aquitaine"),
    "48": ("Lozère", "Occitanie"),
    "49": ("Maine-et-Loire", "Pays de la Loire"),
    "50": ("Manche", "Normandie"),
    "51": ("Marne", "Grand Est"),
    "52": ("Haute-Marne", "Grand Est"),
    "53": ("Mayenne", "Pays de la Loire"),
    "54": ("Meurthe-et-Moselle", "Grand Est"),
    "55": ("Meuse", "Grand Est"),
    "56": ("Morbihan", "Bretagne"),
    "57": ("Moselle", "Grand Est"),
    "58": ("Nièvre", "Bourgogne-Franche-Comté"),
    "59": ("Nord", "Hauts-de-France"),
    "60": ("Oise", "Hauts-de-France"),
    "61": ("Orne", "Normandie"),
    "62": ("Pas-de-Calais", "Hauts-de-France"),
    "63": ("Puy-de-Dôme", "Auvergne-Rhône-Alpes"),
    "64": ("Pyrénées-Atlantiques", "Nouvelle-Aquitaine"),
    "65": ("Hautes-Pyrénées", "Occitanie"),
    "66": ("Pyrénées-Orientales", "Occitanie"),
    "67": ("Bas-Rhin", "Grand Est"),
    "68": ("Haut-Rhin", "Grand Est"),
    "69": ("Rhône", "Auvergne-Rhône-Alpes"),
    "70": ("Haute-Saône", "Bourgogne-Franche-Comté"),
    "71": ("Saône-et-Loire", "Bourgogne-Franche-Comté"),
    "72": ("Sarthe", "Pays de la Loire"),
    "73": ("Savoie", "Auvergne-Rhône-Alpes"),
    "74": ("Haute-Savoie", "Auvergne-Rhône-Alpes"),
    "75": ("Paris", "Île-de-France"),
    "76": ("Seine-Maritime", "Normandie"),
    "77": ("Seine-et-Marne", "Île-de-France"),
    "78": ("Yvelines", "Île-de-France"),
    "79": ("Deux-Sèvres", "Nouvelle-Aquitaine"),
    "80": ("Somme", "Hauts-de-France"),
    "81": ("Tarn", "Occitanie"),
    "82": ("Tarn-et-Garonne", "Occitanie"),
    "83": ("Var", "Provence-Alpes-Côte d'Azur"),
    "84": ("Vaucluse", "Provence-Alpes-Côte d'Azur"),
    "85": ("Vendée", "Pays de la Loire"),
    "86": ("Vienne", "Nouvelle-Aquitaine"),
    "87": ("Haute-Vienne", "Nouvelle-Aquitaine"),
    "88": ("Vosges", "Grand Est"),
    "89": ("Yonne", "Bourgogne-Franche-Comté"),
    "90": ("Territoire de Belfort", "Bourgogne-Franche-Comté"),
    "91": ("Essonne", "Île-de-France"),
    "92": ("Hauts-de-Seine", "Île-de-France"),
    "93": ("Seine-Saint-Denis", "Île-de-France"),
    "94": ("Val-de-Marne", "Île-de-France"),
    "95": ("Val-d'Oise", "Île-de-France"),
    "971": ("Guadeloupe", "Guadeloupe"),
    "972": ("Martinique", "Martinique"),
    "973": ("Guyane", "Guyane"),
    "974": ("La Réunion", "La Réunion"),
}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return s.replace("-", " ").replace("'", " ").strip()


_BY_NAME = {_norm(n): c for c, (n, _r) in DEPARTEMENTS.items()}


def department_code(value) -> str | None:
    """Code ("34") depuis un code ou un nom ("Hérault")."""
    if not value:
        return None
    v = str(value).strip()
    if v.upper() in DEPARTEMENTS:
        return v.upper()
    if v.isdigit() and len(v) == 1:
        v = "0" + v
        return v if v in DEPARTEMENTS else None
    return _BY_NAME.get(_norm(v))


def department_info(value):
    """(code, nom, région) ou (None, None, None)."""
    code = department_code(value)
    if not code:
        return None, None, None
    nom, region = DEPARTEMENTS[code]
    return code, nom, region


# Build 327l — départements limitrophes (métropole ; symétrisé à l'import)
_NEIGHBORS_RAW = {
    "01": "38 39 69 71 73 74", "02": "08 51 59 60 77 80", "03": "18 23 42 58 63 71", "04": "05 06 13 26 83 84",
    "05": "04 26 38 73", "06": "04 83", "07": "26 30 38 42 43 48 84", "08": "02 51 55", "09": "11 31 66",
    "10": "21 51 52 77 89", "11": "09 31 34 66 81", "12": "15 30 34 46 48 81 82", "13": "04 30 83 84",
    "14": "27 50 61", "15": "12 19 43 46 63", "16": "17 24 79 86 87", "17": "16 24 33 79 85",
    "18": "03 23 36 41 45 58", "19": "15 23 24 46 63 87", "2A": "2B", "21": "10 39 52 58 70 71 89",
    "22": "29 35 56", "23": "03 18 19 36 63 87", "24": "16 17 19 33 46 47 87", "25": "39 70 90",
    "26": "04 05 07 38 84", "27": "14 28 60 61 76 78 95", "28": "27 41 45 61 72 78 91", "29": "22 56",
    "30": "07 12 13 34 48 84", "31": "09 11 32 65 81 82", "32": "31 40 47 64 65 82", "33": "17 24 40 47",
    "34": "11 12 30 81", "35": "22 44 49 50 53 56", "36": "18 23 37 41 86 87", "37": "36 41 49 72 86",
    "38": "01 05 07 26 42 69 73", "39": "01 21 25 70 71", "40": "32 33 47 64", "41": "18 28 36 37 45 72",
    "42": "03 07 38 43 63 69 71", "43": "07 15 42 48 63", "44": "35 49 56 85", "45": "18 28 41 58 77 89 91",
    "46": "12 15 19 24 47 82", "47": "24 32 33 40 46 82", "48": "07 12 15 30 43", "49": "35 37 44 53 72 79 85 86",
    "50": "14 35 53 61", "51": "02 08 10 52 55 77", "52": "10 21 51 55 70 88", "53": "35 49 50 61 72",
    "54": "55 57 67 88", "55": "08 51 52 54 88", "56": "22 29 35 44", "57": "54 67", "58": "03 18 21 45 71 89",
    "59": "02 62 80", "60": "02 27 76 77 80 95", "61": "14 27 28 50 53 72", "62": "59 80", "63": "03 15 19 23 42 43",
    "64": "32 40 65", "65": "31 32 64", "66": "09 11", "67": "54 57 68 88", "68": "67 88 90", "69": "01 38 42 71",
    "70": "21 25 39 52 88 90", "71": "01 03 21 39 42 58 69", "72": "28 37 41 49 53 61", "73": "01 05 38 74",
    "74": "01 73", "75": "92 93 94", "76": "27 60 80", "77": "02 10 45 51 60 89 91 93 94 95", "78": "27 28 91 92 95",
    "79": "16 17 49 85 86", "80": "02 59 60 62 76", "81": "11 12 31 34 82", "82": "12 31 32 46 47 81",
    "83": "04 06 13", "84": "04 07 13 26 30", "85": "17 44 49 79", "86": "16 36 37 49 79 87",
    "87": "16 19 23 24 36 86", "88": "52 54 55 67 68 70 90", "89": "10 21 45 58 77", "90": "25 68 70 88",
    "91": "28 45 77 78 92 94", "92": "75 78 91 93 94 95", "93": "75 77 92 94 95", "94": "75 77 91 92 93",
    "95": "27 60 77 78 92 93",
}
NEIGHBORS = {}
for _c, _v in _NEIGHBORS_RAW.items():
    for _n in _v.split():
        NEIGHBORS.setdefault(_c, set()).add(_n)
        NEIGHBORS.setdefault(_n, set()).add(_c)


def neighbor_departments(code) -> list:
    return sorted(NEIGHBORS.get(code, ()))
