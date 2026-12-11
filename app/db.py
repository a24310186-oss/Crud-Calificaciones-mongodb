"""Conexión a MongoDB.

La URI se toma de la variable de entorno MONGO_URI (por defecto mongodb://localhost:27017).
Si MONGO_URI vale "mongomock://", se usa una base de datos en memoria (solo para pruebas).
"""
import os

from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGO_DB", "escuela")
COLLECTION = os.getenv("MONGO_COLLECTION", "calificaciones")

_client = None


def get_client():
    global _client
    if _client is None:
        if MONGO_URI.startswith("mongomock://"):
            import mongomock

            _client = mongomock.MongoClient()
        else:
            _client = MongoClient(MONGO_URI)
    return _client


def get_collection():
    return get_client()[DB_NAME][COLLECTION]
