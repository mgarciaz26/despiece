"""API del despiece: sube un Excel, guarda los cortes en PostgreSQL y los lista."""
import os

import psycopg
from fastapi import FastAPI, HTTPException, UploadFile

from aplicacion.almacenes import almacen_de_archivo
from aplicacion.base_datos import conectar, crear_tabla, guardar_lote, listar_cortes
from aplicacion.lector_excel import ErrorArchivo, leer_despiece

TAMANO_MAXIMO_BYTES = 5 * 1024 * 1024

app = FastAPI(title="API de despiece")


def _con_base_de_datos():
    try:
        conexion = conectar()
    except psycopg.OperationalError as error:
        raise HTTPException(status_code=503, detail="La base de datos no está disponible.") from error
    crear_tabla(conexion)
    return conexion


@app.get("/version")
def version() -> dict:
    return {"servicio": "api", "version": os.environ.get("APP_VERSION", "dev")}


@app.get("/salud")
def salud() -> dict:
    """Despliega el esquema (crea la tabla si falta) y confirma que la base responde: lo usa el pipeline tras desplegar."""
    with _con_base_de_datos() as conexion:
        filas = conexion.execute("SELECT count(*) AS n FROM despiece").fetchone()["n"]
    return {"base_datos": "ok", "tabla": "despiece", "filas": filas}


@app.post("/despiece/cargar")
def cargar_despiece(archivo: UploadFile) -> dict:
    try:
        almacen = almacen_de_archivo(archivo.filename)   # primero el nombre: es lo más barato de comprobar
    except ErrorArchivo as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    contenido = archivo.file.read(TAMANO_MAXIMO_BYTES + 1)
    if len(contenido) > TAMANO_MAXIMO_BYTES:
        raise HTTPException(status_code=413, detail="El archivo supera el máximo de 5 MB.")
    try:
        lote = leer_despiece(contenido)
    except ErrorArchivo as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    with _con_base_de_datos() as conexion:
        filas = guardar_lote(conexion, lote, almacen)
    return {"guardados": len(filas), "filas": filas}


@app.get("/despiece")
def listar_despiece() -> dict:
    with _con_base_de_datos() as conexion:
        return {"filas": listar_cortes(conexion)}
