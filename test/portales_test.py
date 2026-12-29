"""Precios que cambian en Huspy y ficheros para portales (30/12/2026).  python3 test/portales_test.py"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
import portales, red_al_dia  # noqa: E402

lista = [{'ref': 'PT-ALC-02', 'precio': 215900}, {'ref': 'PT-MAD-06', 'precio': 175000}, {'ref': 'PT-MAD-07', 'precio': 2299000}]
cambiados, raros = red_al_dia.poner_precios(lista, {'PT-ALC-02': 189000, 'PT-MAD-06': 175000, 'PT-MAD-07': 229900, 'PT-XXX-01': 5})
assert [c['ref'] for c in cambiados] == ['PT-ALC-02'] and lista[0]['precio'] == 189000
assert [r['ref'] for r in raros] == ['PT-MAD-07'] and lista[2]['precio'] == 2299000, 'un salto raro no se publica'

vivas = portales.casas()
van, pines = [c for c in vivas if portales.va_a_portales(c[0])], portales.para_pinterest(vivas)
assert van and pines
portales.comprobar(portales.kyero(van), portales.pinterest(pines), len(van), len(pines))
print(f'bien: {len(van)} casas para portales, {len(pines)} pines')
