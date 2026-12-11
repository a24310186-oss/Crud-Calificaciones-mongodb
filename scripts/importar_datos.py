"""Importa data/calificaciones.json a la colección escuela.calificaciones.

Uso:  python scripts/importar_datos.py [ruta_json]
(Equivale a: mongoimport --db escuela --collection calificaciones --jsonArray --file data/calificaciones.json)
"""
import json
import sys
from pathlib import Path

from bson import ObjectId

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db import get_collection  # noqa: E402


def cargar(ruta):
    docs = json.load(open(ruta, encoding="utf-8-sig"))  # el archivo trae BOM
    for d in docs:
        if isinstance(d.get("_id"), dict) and "$oid" in d["_id"]:
            d["_id"] = ObjectId(d["_id"]["$oid"])
    return docs


def main(ruta="data/calificaciones.json"):
    col = get_collection()
    col.drop()
    col.insert_many(cargar(ruta))
    col.create_index(" REGISTRO")
    print(f"Documentos importados: {col.count_documents({})}")


if __name__ == "__main__":
    main(*sys.argv[1:])
