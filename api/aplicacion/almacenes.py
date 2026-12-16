"""Almacenes: el número al inicio del nombre del archivo (57_Despiece.xlsx) indica el almacén."""
import re
from dataclasses import dataclass

from aplicacion.lector_excel import ErrorArchivo


@dataclass(frozen=True)
class Almacen:
    codigo: int
    nombre: str


ALMACENES = {
    57: Almacen(57, "Santa Clara"),
    58: Almacen(58, "Santa Catalina"),
    59: Almacen(59, "Santa Teresa"),
    60: Almacen(60, "Santa Ana"),
}

# Solo los códigos conocidos (así «057_…» o «56_…» no pasan) y nada antes ni después del nombre.
_NOMBRE_VALIDO = re.compile(
    "(" + "|".join(str(codigo) for codigo in ALMACENES) + r")_Despiece\.xlsx", re.IGNORECASE
)


def almacen_de_archivo(nombre_archivo: str | None) -> Almacen:
    """Devuelve el almacén que indica el nombre del archivo; si el nombre no es exacto, lanza ErrorArchivo."""
    coincidencia = _NOMBRE_VALIDO.fullmatch(nombre_archivo or "")
    if coincidencia is None:
        nombres = [f"{codigo}_Despiece.xlsx" for codigo in ALMACENES]
        raise ErrorArchivo(
            "Archivo no válido: el nombre debe ser " + ", ".join(nombres[:-1]) + " o " + nombres[-1]
            + " (el número indica el almacén)."
        )
    return ALMACENES[int(coincidencia.group(1))]
