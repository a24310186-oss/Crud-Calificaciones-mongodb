# CRUD de Calificaciones con MongoDB (API REST en Python)

**Institución:** CETI  
**Materia:** Base De Datos II  
**Profesor:** Francisco Javier Medina Garcia

| Integrante | Registro |
|---|---|
| Francisco Daniel Lopez Medina | 24310177 |
| Diego Uriel Sanchez Gutierrez | 24310189 |
| Emilio Alejandro Vazques Vazques | 24310186 |
| Roberto Miramontes Miramontes | 24310174 |

## Descripción general del entregable

Este proyecto es un **back end REST** hecho en **Python con FastAPI** que realiza las cuatro operaciones CRUD sobre una colección de **MongoDB** (`escuela.calificaciones`). La colección contiene las **9,052 actas de calificaciones** del archivo `data/calificaciones.json`, que trae datos de carrera, materia, parciales, faltas, calificación final y situación de cada alumno.

| Operación CRUD | Significado | Endpoint | Método de MongoDB usado |
|---|---|---|---|
| **C**reate | Alta / inserción | `POST /calificaciones` | `insertOne()` |
| **R**ead | Consulta | `GET /calificaciones/{id}` y `GET /calificaciones?registro=&carrera=&situacion=` | `findOne()`, `find()`, `countDocuments()` |
| **U**pdate | Modificación | `PUT /calificaciones/{id}` | `updateOne(..., { $set })` |
| **D**elete | Baja | `DELETE /calificaciones/{id}` | `deleteOne()` |

Para interactuar con el back end se usa **Postman** (colección incluida en `postman/`) o la documentación interactiva de FastAPI en `http://localhost:8000/docs`. Después de cada petición, el resultado se **verifica con consultas directas a la base de datos** en `mongosh`. Además, las pruebas automáticas (`tests/test_crud.py`) hacen la misma comprobación.

## Estructura

```
crud-calificaciones-mongodb/
├── app/
│   ├── main.py          # Endpoints REST (CRUD)
│   ├── schemas.py       # Validación (Pydantic) y traducción de campos API <-> MongoDB
│   └── db.py            # Conexión a MongoDB (variable MONGO_URI)
├── scripts/importar_datos.py   # Carga data/calificaciones.json en MongoDB
├── tests/test_crud.py           # Pruebas: petición HTTP + verificación en la BD
├── postman/CRUD_Calificaciones.postman_collection.json
├── evidencias/                  # Capturas de pantalla
├── data/calificaciones.json     # Datos originales (9,052 documentos)
├── docker-compose.yml           # MongoDB 7 local (opcional)
└── requirements.txt
```

## Cómo ejecutarlo

```bash
# 1. Levantar MongoDB (con Docker, o usar un MongoDB local / Atlas)
docker compose up -d

# 2. Instalar dependencias
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Importar los datos (9,052 documentos)
python scripts/importar_datos.py
#   alternativa: mongoimport --db escuela --collection calificaciones --jsonArray --file data/calificaciones.json

# 4. Iniciar la API
uvicorn app.main:app --reload       # http://localhost:8000/docs

# 5. Pruebas automáticas
pytest -v
```

Para usar otro servidor (por ejemplo, MongoDB Atlas), define `MONGO_URI="mongodb+srv://usuario:pass@cluster/..."` antes de iniciar la API.

## Diseño de la API

Los documentos originales tienen nombres de campo con espacios (`" REGISTRO"`, `"CALIFICACION "`, `"NOMINA PROF "`). Para que el cliente no tenga que escribirlos, la API usa nombres en camelCase (`registro`, `calificacionFinal`, `nominaProfesor`…) y `app/schemas.py` los traduce al guardar y al leer. Así, los documentos nuevos quedan con **la misma estructura** que los importados.

Validaciones:

- Las calificaciones deben estar entre 0 y 100 y las faltas deben ser ≥ 0. Si no se cumple, la API responde `422`.
- Un `id` que no es ObjectId responde `400`. Un documento inexistente responde `404`.
- En `PUT` solo se actualizan los campos enviados (`$set` parcial).

### Ejemplo de cuerpo para `POST /calificaciones`

```json
{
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
    "totalFaltas": 3, "calificacionFinal": 88
  }
}
```

## Pruebas realizadas y correlación con la base de datos

Cada captura muestra arriba la **petición del cliente** y la **respuesta de la API**, y abajo las **consultas en `mongosh`** que comprueban el efecto en la colección.

### 1. CREATE — `POST /calificaciones`
![CREATE](evidencias/01_CREATE_alta.png)

| Antes | Petición | Después |
|---|---|---|
| `countDocuments()` → **9052**; `findOne({" REGISTRO": 999001})` → `null` | `POST` con el JSON del ejemplo → **201 Created** con `id` | `countDocuments()` → **9053**; `findOne` devuelve el documento con el mismo `ObjectId` y `CALIFICACION: 88` |

### 2. READ — `GET /calificaciones/{id}`
![READ](evidencias/02_READ_consulta.png)

La API responde **200** con los mismos valores que devuelve `findOne({ _id: ObjectId(id) })` en `mongosh`. `GET /calificaciones?registro=999001` devuelve `total: 1`, que coincide con `countDocuments({" REGISTRO": 999001})`. La lectura no modifica la colección.

### 3. UPDATE — `PUT /calificaciones/{id}`
![UPDATE](evidencias/03_UPDATE_modificacion.png)

| Campo en MongoDB | Antes | Enviado | Después |
|---|---|---|---|
| `ACTAS.CALIF 3° PARC` | 88 | 98 | **98** |
| `ACTAS.CALIFICACION ` | 88 | 92 | **92** |
| `ACTAS.CALIF 1° PARC` | 85 | (no enviado) | **85** (sin cambio) |

La API responde `modificados: 1`, que corresponde a `modifiedCount` de `updateOne`.

### 4. DELETE — `DELETE /calificaciones/{id}`
![DELETE](evidencias/04_DELETE_baja.png)

La API responde **200** con `eliminados: 1`. En la base, `countDocuments()` regresa de **9053 a 9052**, `findOne` con ese `_id` devuelve `null`, y un nuevo `GET` al mismo id responde **404 Not Found**.

### 5. Pruebas automáticas
![pytest](evidencias/05_pruebas_pytest.png)

`tests/test_crud.py` repite el flujo completo. Después de cada petición HTTP consulta la colección con `pymongo` y comprueba con `assert` que el cambio quedó en la base, por ejemplo que el conteo subió o bajó y que los valores coinciden. También prueba los errores `422`, `400` y `404`. Por defecto corre sobre una base en memoria (`mongomock`). Contra un MongoDB real se ejecuta con:

```bash
MONGO_URI=mongodb://localhost:27017 MONGO_DB=escuela_test pytest -v
```

## Uso con Postman

1. Importa `postman/CRUD_Calificaciones.postman_collection.json`.
2. Ejecuta las peticiones en orden (1 → 5). La petición **1. CREATE** guarda automáticamente el `id` devuelto en la variable `{{id}}`, que usan las demás.
3. Cada petición incluye *tests* de Postman que validan el código de estado y la respuesta. Puedes correr todas juntas con **Run collection**.

## Tecnologías

Python 3.10+ · FastAPI · Pydantic v2 · PyMongo · MongoDB 7 · pytest · Postman
