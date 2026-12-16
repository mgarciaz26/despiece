"""Preparación común de las pruebas que usan PostgreSQL.

Si falta la variable TEST_DATABASE_URL, esas pruebas se omiten (SKIPPED) en lugar de fallar.
"""
import os
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

ARCHIVO_REAL = Path(__file__).parent / "datos" / "57_Despiece.xlsx"


@pytest.fixture
def url_base_de_pruebas(monkeypatch):
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("falta TEST_DATABASE_URL")
    monkeypatch.setenv("DATABASE_URL", url)
    return url


@pytest.fixture
def conexion(url_base_de_pruebas):
    from aplicacion.base_datos import conectar, crear_tabla

    with conectar() as conexion:
        crear_tabla(conexion)
        conexion.execute("TRUNCATE despiece RESTART IDENTITY")
        conexion.commit()
        yield conexion


@pytest.fixture
def cliente(conexion):
    from aplicacion.principal import app

    return TestClient(app)


@pytest.fixture
def archivo_real() -> bytes:
    return ARCHIVO_REAL.read_bytes()
