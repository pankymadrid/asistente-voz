# Kuruf, asistente de voz accesible (nombre provisorio)
# Copyright (C) 2026 Punky y colaboradores
# Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
"""El instalador de Linux elige el .deb más nuevo por versión (sort -V), no como texto:
con 0.2.5, 0.2.9 y 0.2.10 en la carpeta debe elegir 0.2.10.

Ejecutar desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe -m unittest discover -s pruebas -v
"""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_asistente import nuevo_nucleo  # noqa: F401 (prepara ASISTENTE_DATOS)

from asistente.configuracion import PROYECTO  # noqa: E402

sys.path.insert(0, str(PROYECTO / "empaquetar"))
import construir_deb  # noqa: E402


class PruebaEligeDebMasNuevo(unittest.TestCase):
    def test_usa_sort_v(self):
        self.assertIn("| sort -V | tail -n 1)", construir_deb.INSTALAR_SH)
        self.assertNotIn("| sort | tail", construir_deb.INSTALAR_SH)

    @unittest.skipUnless(shutil.which("bash"), "hace falta bash")
    def test_elige_0_2_10(self):
        """Corre la línea DEB= del instalador real en una carpeta con .deb falsos."""
        linea = next(l for l in construir_deb.INSTALAR_SH.splitlines() if l.startswith("DEB="))
        carpeta = Path(tempfile.mkdtemp()) / "pendrive con espacios"
        carpeta.mkdir()
        for v in ("0.2.5", "0.2.9", "0.2.10"):
            (carpeta / f"kuruf_{v}-1_amd64.deb").write_bytes(b"falso")
        r = subprocess.run([shutil.which("bash"), "-c", f'cd "$1" && {linea} && echo "$DEB"',
                            "prueba", carpeta.as_posix()], capture_output=True, timeout=30)
        self.assertEqual(r.stdout.decode().strip(), "kuruf_0.2.10-1_amd64.deb")


if __name__ == "__main__":
    unittest.main()
