"""Lectura del Excel de despiece (bloque del lote + detalle de cortes)."""
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from io import BytesIO

from openpyxl import load_workbook

ENCABEZADOS_DETALLE = ("ProductoDespiece_Id", "ProductoDespiece", "Unidades", "Kilos")
MAX_FILAS = 5000          # un despiece real tiene decenas de filas; esto corta archivos con celdas «lejanas»
MAX_COLUMNAS = 10
ENTERO_MAXIMO = 2_147_483_647   # cabe en integer de PostgreSQL
KILOS_MAXIMO = Decimal("9999999999.99")   # cabe en numeric(12,2)


class ErrorArchivo(ValueError):
    """El archivo no tiene el formato esperado. El mensaje se muestra tal cual al usuario."""


@dataclass(frozen=True)
class Corte:
    producto_despiece_id: int
    producto_despiece: str
    unidades: int
    kilos: Decimal
    fila_excel: int


@dataclass(frozen=True)
class LoteDespiece:
    lote_proceso: str
    fecha: date
    cortes: list[Corte]


def _leer_filas(contenido: bytes) -> list[tuple]:
    """Lee la hoja activa en modo streaming (no carga el libro entero en memoria) con un tope de filas."""
    try:
        libro = load_workbook(BytesIO(contenido), read_only=True, data_only=True)
    except Exception as error:  # openpyxl lanza distintos tipos según cómo esté dañado el archivo
        raise ErrorArchivo("El archivo no es un Excel (.xlsx) válido.") from error
    try:
        filas = []
        for fila in libro.active.iter_rows(max_col=MAX_COLUMNAS, values_only=True):
            if len(filas) >= MAX_FILAS:
                raise ErrorArchivo(f"El archivo tiene demasiadas filas (el máximo es {MAX_FILAS}).")
            filas.append(tuple(fila) + (None,) * (MAX_COLUMNAS - len(fila)))
        return filas
    except ErrorArchivo:
        raise
    except Exception as error:
        raise ErrorArchivo("El archivo no es un Excel (.xlsx) válido.") from error
    finally:
        libro.close()


def _texto(valor) -> str:
    return "" if valor is None else str(valor).strip()


def _leer_bloque_lote(filas: list[tuple]) -> tuple[str, date]:
    valores = {_texto(fila[0]): fila[1] for fila in filas}
    lote = _texto(valores.get("LoteProceso"))
    if not lote:
        raise ErrorArchivo("Falta el dato «LoteProceso» en la primera columna del archivo.")
    fecha = valores.get("Fecha")
    if isinstance(fecha, datetime):
        fecha = fecha.date()
    if not isinstance(fecha, date):
        raise ErrorArchivo("Falta el dato «Fecha» o no es una fecha válida.")
    return lote, fecha


def _columnas_del_detalle(fila: tuple) -> dict[str, int]:
    """Posición de cada encabezado, buscada por su texto (así el orden de las columnas no importa)."""
    posiciones = {_texto(celda).lower(): i for i, celda in enumerate(fila) if _texto(celda)}
    faltan = [n for n in ENCABEZADOS_DETALLE if n.lower() not in posiciones]
    if faltan:
        raise ErrorArchivo("Faltan encabezados del detalle: " + ", ".join(f"«{n}»" for n in faltan) + ".")
    return {n: posiciones[n.lower()] for n in ENCABEZADOS_DETALLE}


def _entero(valor, nombre: str) -> int:
    if isinstance(valor, bool):
        raise ValueError(f"«{nombre}» debe ser un número entero")
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    elif isinstance(valor, str) and re.fullmatch(r"\d+", valor.strip()):
        valor = int(valor.strip())
    if not isinstance(valor, int) or not 0 <= valor <= ENTERO_MAXIMO:
        raise ValueError(f"«{nombre}» debe ser un número entero entre 0 y {ENTERO_MAXIMO}")
    return valor


def _kilos(valor) -> Decimal:
    if isinstance(valor, bool):
        raise ValueError("«Kilos» debe ser un número")
    try:
        numero = Decimal(str(valor).strip())
    except InvalidOperation:
        raise ValueError("«Kilos» debe ser un número") from None
    if not numero.is_finite():
        raise ValueError("«Kilos» debe ser un número")
    if not 0 <= numero <= KILOS_MAXIMO:
        raise ValueError(f"«Kilos» debe estar entre 0 y {KILOS_MAXIMO}")
    return numero.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _convertir_corte(fila: tuple, columnas: dict[str, int], numero_fila: int) -> Corte:
    nombre = _texto(fila[columnas["ProductoDespiece"]])
    try:
        if not nombre:
            raise ValueError("«ProductoDespiece» no puede estar vacío")
        return Corte(
            producto_despiece_id=_entero(fila[columnas["ProductoDespiece_Id"]], "ProductoDespiece_Id"),
            producto_despiece=nombre,
            unidades=_entero(fila[columnas["Unidades"]], "Unidades"),
            kilos=_kilos(fila[columnas["Kilos"]]),
            fila_excel=numero_fila,
        )
    except ValueError as error:
        raise ErrorArchivo(f"La fila {numero_fila} no es válida: {error}.") from error


def leer_despiece(contenido: bytes) -> LoteDespiece:
    """Lee el lote y sus cortes. Lanza ErrorArchivo si el formato no es el esperado."""
    filas = _leer_filas(contenido)

    indice_encabezado = next(
        (i for i, fila in enumerate(filas) if any(_texto(c) == ENCABEZADOS_DETALLE[0] for c in fila)), None
    )
    if indice_encabezado is None:
        raise ErrorArchivo(f"No se encontró la fila de encabezados del detalle («{ENCABEZADOS_DETALLE[0]}»).")

    columnas = _columnas_del_detalle(filas[indice_encabezado])
    lote_proceso, fecha = _leer_bloque_lote(filas[:indice_encabezado])

    cortes = []
    for indice in range(indice_encabezado + 1, len(filas)):
        fila = filas[indice]
        if all(_texto(fila[posicion]) == "" for posicion in columnas.values()):
            continue
        cortes.append(_convertir_corte(fila, columnas, indice + 1))
    if not cortes:
        raise ErrorArchivo("El archivo no tiene cortes debajo de los encabezados.")
    return LoteDespiece(lote_proceso=lote_proceso, fecha=fecha, cortes=cortes)
