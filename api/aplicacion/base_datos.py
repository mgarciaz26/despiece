"""Acceso a PostgreSQL: conexión, tabla `despiece`, guardar y listar cortes."""
import os
import time

import psycopg
from psycopg.rows import dict_row

from aplicacion.almacenes import Almacen
from aplicacion.lector_excel import LoteDespiece

INTENTOS_DE_CONEXION = 10
SEGUNDOS_ENTRE_INTENTOS = 1

CREAR_TABLA = """
CREATE TABLE IF NOT EXISTS despiece (
    id                   bigserial PRIMARY KEY,
    almacen_codigo       integer        NOT NULL,
    almacen              text           NOT NULL,
    lote_proceso         text           NOT NULL,
    fecha                date           NOT NULL,
    producto_despiece_id integer        NOT NULL,
    producto_despiece    text           NOT NULL,
    unidades             integer        NOT NULL,
    kilos                numeric(12, 2) NOT NULL,
    cargado_en           timestamptz    NOT NULL DEFAULT now()
)
"""

INSERTAR_CORTE = """
INSERT INTO despiece (almacen_codigo, almacen, lote_proceso, fecha, producto_despiece_id, producto_despiece, unidades, kilos)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
RETURNING *
"""


def conectar() -> psycopg.Connection:
    """Abre una conexión usando DATABASE_URL; reintenta unos segundos por si la base aún está arrancando."""
    url = os.environ["DATABASE_URL"]
    for intento in range(1, INTENTOS_DE_CONEXION + 1):
        try:
            return psycopg.connect(url, row_factory=dict_row)
        except psycopg.OperationalError:
            if intento == INTENTOS_DE_CONEXION:
                raise
            time.sleep(SEGUNDOS_ENTRE_INTENTOS)


def crear_tabla(conexion: psycopg.Connection) -> None:
    conexion.execute(CREAR_TABLA)
    conexion.commit()


def guardar_lote(conexion: psycopg.Connection, lote: LoteDespiece, almacen: Almacen) -> list[dict]:
    """Guarda todos los cortes en una sola transacción: o entran todos o no entra ninguno."""
    with conexion.transaction():
        filas = [
            conexion.execute(
                INSERTAR_CORTE,
                (almacen.codigo, almacen.nombre, lote.lote_proceso, lote.fecha,
                 c.producto_despiece_id, c.producto_despiece, c.unidades, c.kilos),
            ).fetchone()
            for c in lote.cortes
        ]
    conexion.commit()
    return filas


def listar_cortes(conexion: psycopg.Connection) -> list[dict]:
    return conexion.execute("SELECT * FROM despiece ORDER BY id").fetchall()
