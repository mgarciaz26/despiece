"""Pruebas de los endpoints (requieren PostgreSQL: TEST_DATABASE_URL)."""
from io import BytesIO

from openpyxl import Workbook

TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def subir(cliente, contenido: bytes, nombre="57_Despiece.xlsx"):
    return cliente.post("/despiece/cargar", files={"archivo": (nombre, contenido, TIPO_XLSX)})


def excel_con_kilos(kilos) -> bytes:
    libro = Workbook()
    hoja = libro.active
    for fila in [["LoteProceso", "L1"], ["Fecha", __import__("datetime").datetime(2026, 11, 3)], [None],
                 ["ProductoDespiece_Id", "ProductoDespiece", "Unidades", "Kilos"], [1, "PIERNA", 1, kilos]]:
        hoja.append(fila)
    memoria = BytesIO()
    libro.save(memoria)
    return memoria.getvalue()


def test_version(cliente):
    respuesta = cliente.get("/version")
    assert respuesta.status_code == 200
    assert respuesta.json()["servicio"] == "api"


def test_subir_el_archivo_real_guarda_23(cliente, archivo_real):
    respuesta = subir(cliente, archivo_real)
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["guardados"] == 23
    assert len(cuerpo["filas"]) == 23


def test_subir_dos_veces_lista_46(cliente, archivo_real):
    subir(cliente, archivo_real)
    subir(cliente, archivo_real)
    assert len(cliente.get("/despiece").json()["filas"]) == 46


def test_lo_que_no_es_excel_da_400_y_no_guarda(cliente):
    respuesta = subir(cliente, b"a,b\n1,2")
    assert respuesta.status_code == 400
    assert "Excel" in respuesta.json()["detail"]
    assert cliente.get("/despiece").json()["filas"] == []


def test_kilos_con_texto_da_400_y_no_guarda(cliente):
    respuesta = subir(cliente, excel_con_kilos("12,5 kg"))
    assert respuesta.status_code == 400
    assert "fila 5" in respuesta.json()["detail"]
    assert cliente.get("/despiece").json()["filas"] == []


def test_archivo_muy_grande_da_413(cliente):
    respuesta = subir(cliente, b"0" * (5 * 1024 * 1024 + 1))
    assert respuesta.status_code == 413
    assert cliente.get("/despiece").json()["filas"] == []


def test_kilos_nan_o_desbordados_dan_400_y_no_guardan(cliente):
    for kilos in ("NaN", 1e10):
        respuesta = subir(cliente, excel_con_kilos(kilos))
        assert respuesta.status_code == 400, kilos
        assert "fila 5" in respuesta.json()["detail"]
    assert cliente.get("/despiece").json()["filas"] == []


def test_el_almacen_sale_del_nombre_del_archivo(cliente, archivo_real):
    respuesta = subir(cliente, archivo_real, nombre="60_Despiece.xlsx")
    assert respuesta.status_code == 200
    assert {(f["almacen_codigo"], f["almacen"]) for f in respuesta.json()["filas"]} == {(60, "Santa Ana")}
    assert {(f["almacen_codigo"], f["almacen"]) for f in cliente.get("/despiece").json()["filas"]} == {(60, "Santa Ana")}


def test_un_nombre_incorrecto_da_400_y_no_guarda(cliente, archivo_real):
    for nombre in ("despiece.xlsx", "56_Despiece.xlsx", "57_Despiece (1).xlsx"):
        respuesta = subir(cliente, archivo_real, nombre=nombre)
        assert respuesta.status_code == 400, nombre
        assert "Archivo no válido" in respuesta.json()["detail"]
    assert cliente.get("/despiece").json()["filas"] == []


def test_salud_crea_el_esquema_y_confirma_la_base(cliente, conexion):
    conexion.execute("DROP TABLE despiece")
    conexion.commit()
    respuesta = cliente.get("/salud")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"base_datos": "ok", "tabla": "despiece", "filas": 0}
    assert conexion.execute("SELECT count(*) AS n FROM despiece").fetchone()["n"] == 0


def test_salud_cuenta_las_filas_guardadas(cliente, archivo_real):
    subir(cliente, archivo_real)
    assert cliente.get("/salud").json()["filas"] == 23


def test_salud_sin_base_de_datos_da_503(monkeypatch):
    from fastapi.testclient import TestClient

    from aplicacion import base_datos
    from aplicacion.principal import app

    monkeypatch.setenv("DATABASE_URL", "postgresql://nadie:nada@127.0.0.1:1/ninguna")
    monkeypatch.setattr(base_datos, "INTENTOS_DE_CONEXION", 1)
    respuesta = TestClient(app).get("/salud")
    assert respuesta.status_code == 503
    assert "base de datos" in respuesta.json()["detail"]
