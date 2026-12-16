"""Pruebas del almacén que indica el nombre del archivo (57_Despiece.xlsx, 58_…, 59_…, 60_…)."""
import pytest

from aplicacion.almacenes import Almacen, almacen_de_archivo
from aplicacion.lector_excel import ErrorArchivo


@pytest.mark.parametrize("nombre, codigo, almacen", [
    ("57_Despiece.xlsx", 57, "Santa Clara"),
    ("58_Despiece.xlsx", 58, "Santa Catalina"),
    ("59_Despiece.xlsx", 59, "Santa Teresa"),
    ("60_Despiece.xlsx", 60, "Santa Ana"),
])
def test_el_numero_del_nombre_indica_el_almacen(nombre, codigo, almacen):
    assert almacen_de_archivo(nombre) == Almacen(codigo, almacen)


def test_no_distingue_mayusculas():
    assert almacen_de_archivo("57_despiece.XLSX").codigo == 57


@pytest.mark.parametrize("nombre", [
    "despiece.xlsx",              # sin número
    "56_Despiece.xlsx",           # almacén que no existe
    "61_Despiece.xlsx",
    "057_Despiece.xlsx",          # ceros de más
    "57_Despiece (1).xlsx",       # copia que agrega el navegador al descargar de nuevo
    "57_Despiece.xls",            # formato antiguo
    "57_Despiece.xlsx.exe",
    "x57_Despiece.xlsx",
    "57-Despiece.xlsx",
    "57_Despiece_final.xlsx",
    "../57_Despiece.xlsx",        # con ruta
    "",
    None,                          # el cliente no envió nombre
])
def test_rechaza_nombres_incorrectos(nombre):
    with pytest.raises(ErrorArchivo, match="Archivo no válido"):
        almacen_de_archivo(nombre)


def test_el_mensaje_dice_que_nombres_se_aceptan():
    with pytest.raises(ErrorArchivo) as error:
        almacen_de_archivo("otro.xlsx")
    for esperado in ("57_Despiece.xlsx", "58_Despiece.xlsx", "59_Despiece.xlsx", "60_Despiece.xlsx"):
        assert esperado in str(error.value)
