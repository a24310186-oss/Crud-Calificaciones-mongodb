"""Modelos de entrada/salida y conversión al formato que tiene la colección.

Los documentos originales usan nombres de campo con espacios (por ejemplo "CALIFICACION "
con un espacio al final). La API expone nombres limpios en camelCase y los traduce
al guardar y al leer, para que los documentos nuevos tengan la misma estructura que los
9,052 documentos importados.
"""
from typing import Optional

from pydantic import BaseModel, Field

# nombre en la API -> nombre en MongoDB
CAMPOS = {
    "registro": " REGISTRO",
    "carrera": "CARRERA",
    "claveCurso": "CLAVE DE CURSO",
    "claveMateria": "CLAVE DE MATERIA",
    "nombreMateria": "NOMBRE MATERIA",
    "situacion": "SITUACION",
    "nominaProfesor": "NOMINA PROF ",
}
ACTAS = {
    "faltasParcial1": "FALTAS 1° PARC",
    "califParcial1": "CALIF 1° PARC",
    "faltasParcial2": "FALTAS 2° PARC",
    "califParcial2": "CALIF 2° PARC",
    "faltasParcial3": "FALTAS 3° PARC",
    "califParcial3": "CALIF 3° PARC",
    "totalFaltas": "TOTAL FALTAS",
    "calificacionFinal": "CALIFICACION ",
}

Calif = Field(None, ge=0, le=100)
Faltas = Field(None, ge=0)


class ActasIn(BaseModel):
    faltasParcial1: Optional[int] = Faltas
    califParcial1: Optional[int] = Calif
    faltasParcial2: Optional[int] = Faltas
    califParcial2: Optional[int] = Calif
    faltasParcial3: Optional[int] = Faltas
    califParcial3: Optional[int] = Calif
    totalFaltas: Optional[int] = Faltas
    calificacionFinal: Optional[int] = Calif


class CalificacionCrear(BaseModel):
    registro: int
    carrera: str
    claveCurso: str
    claveMateria: str
    nombreMateria: str
    situacion: str = "ORDINARIO"
    nominaProfesor: int
    actas: ActasIn


class CalificacionActualizar(BaseModel):
    """Todos los campos son opcionales: solo se modifica lo que se envía."""

    carrera: Optional[str] = None
    claveCurso: Optional[str] = None
    claveMateria: Optional[str] = None
    nombreMateria: Optional[str] = None
    situacion: Optional[str] = None
    nominaProfesor: Optional[int] = None
    actas: Optional[ActasIn] = None


def a_documento(data: CalificacionCrear) -> dict:
    d = data.model_dump()
    doc = {CAMPOS[k]: v for k, v in d.items() if k in CAMPOS}
    doc["ACTAS"] = {ACTAS[k]: v for k, v in d["actas"].items()}
    return doc


def a_set(data: CalificacionActualizar) -> dict:
    """Construye el $set de MongoDB con solo los campos enviados."""
    d = data.model_dump(exclude_unset=True)
    cambios = {CAMPOS[k]: v for k, v in d.items() if k in CAMPOS}
    for k, v in (d.get("actas") or {}).items():
        cambios[f"ACTAS.{ACTAS[k]}"] = v
    return cambios


def a_respuesta(doc: dict) -> dict:
    inv = {v: k for k, v in CAMPOS.items()}
    inv_a = {v: k for k, v in ACTAS.items()}
    out = {"id": str(doc["_id"])}
    for k, v in doc.items():
        if k in inv:
            out[inv[k]] = v
    out["actas"] = {inv_a.get(k, k): v for k, v in (doc.get("ACTAS") or {}).items()}
    return out
