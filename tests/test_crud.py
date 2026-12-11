"""Pruebas automáticas: cada petición HTTP se verifica consultando directamente MongoDB.

Ejecutar:  pytest -v
Por defecto usan una base en memoria (mongomock). Para correrlas contra un MongoDB real:
    MONGO_URI=mongodb://localhost:27017 MONGO_DB=escuela_test pytest -v
"""
import os

os.environ.setdefault("MONGO_URI", "mongomock://")
os.environ.setdefault("MONGO_DB", "escuela_test")

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from bson import ObjectId  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import get_collection  # noqa: E402
from app.main import app  # noqa: E402
from scripts.importar_datos import cargar  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data" / "calificaciones.json"

NUEVA = {
    "registro": 999001,
    "carrera": "ING. MECATRÓNICA",
    "claveCurso": "MCT9999",
    "claveMateria": "BD-01",
    "nombreMateria": "BASES DE DATOS NO RELACIONALES",
    "situacion": "ORDINARIO",
    "nominaProfesor": 2078,
    "actas": {
        "faltasParcial1": 1, "califParcial1": 85,
        "faltasParcial2": 0, "califParcial2": 90,
        "faltasParcial3": 2, "califParcial3": 88,
        "totalFaltas": 3, "calificacionFinal": 88,
    },
}


@pytest.fixture(scope="module")
def client():
    col = get_collection()
    col.drop()
    col.insert_many(cargar(DATA))
    return TestClient(app)


def test_flujo_crud_completo(client):
    col = get_collection()
    inicial = col.count_documents({})

    # CREATE
    r = client.post("/calificaciones", json=NUEVA)
    assert r.status_code == 201
    _id = r.json()["id"]
    doc = col.find_one({"_id": ObjectId(_id)})
    assert doc[" REGISTRO"] == 999001
    assert doc["ACTAS"]["CALIFICACION "] == 88
    assert col.count_documents({}) == inicial + 1

    # READ
    r = client.get(f"/calificaciones/{_id}")
    assert r.status_code == 200 and r.json()["nombreMateria"] == NUEVA["nombreMateria"]
    r = client.get("/calificaciones", params={"registro": 999001})
    assert r.json()["total"] == 1

    # UPDATE
    r = client.put(f"/calificaciones/{_id}", json={"actas": {"califParcial3": 98, "calificacionFinal": 92}})
    assert r.status_code == 200 and r.json()["modificados"] == 1
    doc = col.find_one({"_id": ObjectId(_id)})
    assert doc["ACTAS"]["CALIF 3° PARC"] == 98
    assert doc["ACTAS"]["CALIFICACION "] == 92
    assert doc["ACTAS"]["CALIF 1° PARC"] == 85  # lo no enviado no cambia

    # DELETE
    r = client.delete(f"/calificaciones/{_id}")
    assert r.status_code == 200 and r.json()["eliminados"] == 1
    assert col.find_one({"_id": ObjectId(_id)}) is None
    assert col.count_documents({}) == inicial
    assert client.get(f"/calificaciones/{_id}").status_code == 404


def test_validaciones(client):
    malo = {**NUEVA, "actas": {**NUEVA["actas"], "calificacionFinal": 150}}
    assert client.post("/calificaciones", json=malo).status_code == 422
    assert client.get("/calificaciones/no-es-id").status_code == 400
    assert client.delete(f"/calificaciones/{ObjectId()}").status_code == 404
