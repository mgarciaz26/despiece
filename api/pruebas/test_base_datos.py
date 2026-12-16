"""Pruebas de la capa de base de datos (requieren PostgreSQL: TEST_DATABASE_URL)."""
from aplicacion.almacenes import almacen_de_archivo
from aplicacion.base_datos import crear_tabla, guardar_lote, listar_cortes
from aplicacion.lector_excel import leer_despiece

SANTA_CLARA = almacen_de_archivo("57_Despiece.xlsx")


def test_crear_tabla_dos_veces_no_falla(conexion):
    crear_tabla(conexion)
    crear_tabla(conexion)


def test_guarda_y_lista_los_23_cortes(conexion, archivo_real):
    lote = leer_despiece(archivo_real)
    guardadas = guardar_lote(conexion, lote, SANTA_CLARA)
    listadas = listar_cortes(conexion)
    assert len(guardadas) == 23
    assert [f["id"] for f in listadas] == [f["id"] for f in guardadas]
    assert {f["lote_proceso"] for f in listadas} == {"17840_PG"}
    primera = listadas[0]
    assert (primera["almacen_codigo"], primera["almacen"]) == (57, "Santa Clara")
    assert primera["producto_despiece_id"] == 397
    assert str(primera["kilos"]) == "35.20"


def test_guardar_el_mismo_lote_dos_veces_duplica(conexion, archivo_real):
    lote = leer_despiece(archivo_real)
    guardar_lote(conexion, lote, SANTA_CLARA)
    guardar_lote(conexion, lote, SANTA_CLARA)
    assert len(listar_cortes(conexion)) == 46
