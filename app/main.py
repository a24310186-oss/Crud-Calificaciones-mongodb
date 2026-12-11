"""API REST CRUD de calificaciones sobre MongoDB (FastAPI).

Ejecutar:  uvicorn app.main:app --reload
Documentación interactiva:  http://localhost:8000/docs
"""
from typing import Optional

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import FastAPI, HTTPException, Query, Response

from .db import get_collection
from .schemas import (
    CalificacionActualizar,
    CalificacionCrear,
    a_documento,
    a_respuesta,
    a_set,
)

app = FastAPI(title="CRUD Calificaciones - MongoDB", version="1.0.0")


def _oid(id_: str) -> ObjectId:
    try:
        return ObjectId(id_)
    except (InvalidId, TypeError):
        raise HTTPException(status_code=400, detail="id no es un ObjectId válido")


@app.get("/")
def raiz():
    return {"mensaje": "API CRUD de calificaciones", "docs": "/docs"}


# ---------- CREATE (alta / inserción) ----------
@app.post("/calificaciones", status_code=201)
def crear(data: CalificacionCrear, response: Response):
    col = get_collection()
    res = col.insert_one(a_documento(data))
    response.headers["Location"] = f"/calificaciones/{res.inserted_id}"
    return a_respuesta(col.find_one({"_id": res.inserted_id}))


# ---------- READ (consulta) ----------
@app.get("/calificaciones")
def listar(
    registro: Optional[int] = None,
    carrera: Optional[str] = None,
    situacion: Optional[str] = None,
    limit: int = Query(10, ge=1, le=100),
    skip: int = Query(0, ge=0),
):
    filtro = {}
    if registro is not None:
        filtro[" REGISTRO"] = registro
    if carrera:
        filtro["CARRERA"] = {"$regex": carrera, "$options": "i"}
    if situacion:
        filtro["SITUACION"] = situacion
    col = get_collection()
    total = col.count_documents(filtro)
    docs = col.find(filtro).skip(skip).limit(limit)
    return {"total": total, "resultados": [a_respuesta(d) for d in docs]}


@app.get("/calificaciones/{id}")
def obtener(id: str):
    doc = get_collection().find_one({"_id": _oid(id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Calificación no encontrada")
    return a_respuesta(doc)


# ---------- UPDATE (modificación) ----------
@app.put("/calificaciones/{id}")
def actualizar(id: str, data: CalificacionActualizar):
    cambios = a_set(data)
    if not cambios:
        raise HTTPException(status_code=400, detail="No se enviaron campos para actualizar")
    col = get_collection()
    res = col.update_one({"_id": _oid(id)}, {"$set": cambios})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Calificación no encontrada")
    return {
        "modificados": res.modified_count,
        "calificacion": a_respuesta(col.find_one({"_id": _oid(id)})),
    }


# ---------- DELETE (baja) ----------
@app.delete("/calificaciones/{id}")
def eliminar(id: str):
    res = get_collection().delete_one({"_id": _oid(id)})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Calificación no encontrada")
    return {"eliminados": res.deleted_count, "id": id}
