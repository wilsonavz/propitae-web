"""Ficheros para portales y Pinterest (30/12/2026).  python3 test/portales_test.py"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
import portales  # noqa: E402

vivas = portales.casas()
van, pines = [c for c in vivas if portales.va_a_portales(c[0])], portales.para_pinterest(vivas)
assert van and pines
portales.comprobar(portales.kyero(van), portales.pinterest(pines), len(van), len(pines))
print(f'bien: {len(van)} casas para portales, {len(pines)} pines')
