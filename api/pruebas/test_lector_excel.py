"""Pruebas del lector del Excel de despiece."""
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path

import time

import pytest
from openpyxl import Workbook

from aplicacion.lector_excel import Corte, ErrorArchivo, leer_despiece

ARCHIVO_REAL = Path(__file__).parent / "datos" / "57_Despiece.xlsx"
ENCABEZADOS = ["ProductoDespiece_Id", "ProductoDespiece", "Unidades", "Kilos"]


def armar_libro(cortes, *, filas_arriba=0, con_lote=True, con_fecha=True, con_encabezados=True, encabezados=None) -> bytes:
    """Arma un .xlsx en memoria con el mismo formato que el real."""
    libro = Workbook()
    hoja = libro.active
    filas = [[None]] * filas_arriba
    if con_lote:
        filas.append(["LoteProceso", "17840_PG"])
    if con_fecha:
        filas.append(["Fecha", datetime(2026, 11, 3)])
    filas += [["ProductoCarcasa_Id", 411], ["KilosCarcasa", 4456.1], [None]]
    if con_encabezados:
        filas.append(encabezados or ENCABEZADOS)
    filas += cortes
    for fila in filas:
        hoja.append(fila)
    memoria = BytesIO()
    libro.save(memoria)
    return memoria.getvalue()


CORTES_MINIMOS = [[397, "PIERNA", 1, 35.2], [403, "PANCETA", 1, 935.2]]


def test_lee_el_archivo_real():
    lote = leer_despiece(ARCHIVO_REAL.read_bytes())
    assert lote.lote_proceso == "17840_PG"
    assert lote.fecha == date(2026, 11, 3)
    assert len(lote.cortes) == 23
    assert lote.cortes[0] == Corte(397, "PIERNA ENTERA DE CERDO C/HUESO C/PIEL", 1, Decimal("35.2"), 9)
    assert sum(c.kilos for c in lote.cortes) == Decimal("4490.2")


def test_encuentra_los_encabezados_por_texto():
    normal = leer_despiece(armar_libro(CORTES_MINIMOS))
    desplazado = leer_despiece(armar_libro(CORTES_MINIMOS, filas_arriba=3))
    assert [c.producto_despiece_id for c in desplazado.cortes] == [397, 403]
    assert desplazado.cortes[0].fila_excel == normal.cortes[0].fila_excel + 3


def test_ignora_filas_vacias_al_final():
    lote = leer_despiece(armar_libro(CORTES_MINIMOS + [[None, None, None, None], [None]]))
    assert len(lote.cortes) == 2


def test_rechaza_lo_que_no_es_excel():
    with pytest.raises(ErrorArchivo, match="Excel"):
        leer_despiece(b"a,b\n1,2")


def test_rechaza_sin_encabezados_del_detalle():
    with pytest.raises(ErrorArchivo, match="ProductoDespiece_Id"):
        leer_despiece(armar_libro(CORTES_MINIMOS, con_encabezados=False))


@pytest.mark.parametrize("faltante", ["con_lote", "con_fecha"])
def test_rechaza_sin_lote_o_sin_fecha(faltante):
    with pytest.raises(ErrorArchivo, match="LoteProceso|Fecha"):
        leer_despiece(armar_libro(CORTES_MINIMOS, **{faltante: False}))


@pytest.mark.parametrize("kilos", ["12,5 kg", None])
def test_rechaza_kilos_con_texto_o_vacios(kilos):
    # en el libro armado: 4 filas del bloque + 1 vacía + encabezado = el primer corte cae en la fila 7
    with pytest.raises(ErrorArchivo, match=r"fila 7"):
        leer_despiece(armar_libro([[397, "PIERNA", 1, kilos]]))


def test_rechaza_archivo_sin_cortes():
    with pytest.raises(ErrorArchivo, match="cortes"):
        leer_despiece(armar_libro([]))


def test_rechaza_encabezados_incompletos():
    with pytest.raises(ErrorArchivo, match="Unidades|Kilos"):
        leer_despiece(armar_libro(CORTES_MINIMOS, encabezados=["ProductoDespiece_Id", "x", "y", "z"]))


def test_lee_las_columnas_por_su_nombre_aunque_cambien_de_orden():
    cambiado = ["ProductoDespiece_Id", "ProductoDespiece", "Kilos", "Unidades"]
    lote = leer_despiece(armar_libro([[397, "PIERNA", 12.5, 3]], encabezados=cambiado))
    assert (lote.cortes[0].unidades, lote.cortes[0].kilos) == (3, Decimal("12.50"))


@pytest.mark.parametrize("corte", [
    [397.5, "PIERNA", 1, 1],              # id con decimales: no se trunca en silencio
    [397, "PIERNA", 1.9, 1],              # unidades con decimales
    [True, "PIERNA", 1, 1],               # booleano
    [397, "PIERNA", 1, "NaN"],            # NaN envenenaría el total
    [397, "PIERNA", 1, 1e10],             # no cabe en numeric(12,2)
    [397, "PIERNA", 3e9, 1],              # no cabe en integer
    [3e9, "PIERNA", 1, 1],
    [397, "PIERNA", -3, 1],               # negativos
    [397, "PIERNA", 1, -5],
    [397, "", 1, 1],                      # nombre vacío
])
def test_rechaza_valores_invalidos_indicando_la_fila(corte):
    with pytest.raises(ErrorArchivo, match="fila 7"):
        leer_despiece(armar_libro([corte]))


def test_redondea_los_kilos_como_lo_muestra_excel():
    assert leer_despiece(armar_libro([[1, "A", 1, 1.005]])).cortes[0].kilos == Decimal("1.01")


def test_una_celda_lejana_no_agota_la_memoria():
    libro = Workbook()
    hoja = libro.active
    for fila in [["LoteProceso", "L1"], ["Fecha", datetime(2026, 11, 3)], [None], ENCABEZADOS, [1, "A", 1, 1]]:
        hoja.append(fila)
    hoja["Z200000"] = "x"
    memoria = BytesIO()
    libro.save(memoria)
    assert len(memoria.getvalue()) < 10_000          # el archivo es diminuto
    inicio = time.monotonic()
    with pytest.raises(ErrorArchivo, match="filas"):
        leer_despiece(memoria.getvalue())
    assert time.monotonic() - inicio < 5
