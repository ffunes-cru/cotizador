"""@file
Propiedades del configurador (issue #53, invariantes 1 y 2): matrices y selecciones de accesorios al azar.

Hypothesis arma matrices de una máquina con hasta siete accesorios, cada uno en grupos de opción única (`:u`),
exclusión (`:e`, `:et`) e inclusión (`:i`, `:it`), las importa y elige selecciones al azar. Lo que el módulo
decide se compara con las reglas escritas en docs/importador.md, implementadas de nuevo acá y por separado
(_coherente() y _valida()), con el habilitante de una inclusión por grupo: `:it` habilita a los `:i` de ese grupo.

- Importador: acepta la matriz si y solo si sus reglas son coherentes.
- Inv. 1: el servidor acepta una selección si y solo si cumple las reglas; la selección inicial (los ESTANDAR) de
  una matriz aceptada siempre las cumple.
- Inv. 2: una selección aceptada deja en la cotización la máquina y exactamente los accesorios elegidos, con su
  cantidad, y el configurador la reconstruye igual al editarla.
"""
from collections import Counter

from odoo.tests import tagged

from .common import HEADER, CotizadorCase, analyze_matrix, find_config
from .propiedades import ajustes, deshacer, informar, intentar, requiere_hypothesis, st

## Grupos de reglas disponibles: (nombre, tipo).
GRUPOS = (('U1', 'u'), ('U2', 'u'), ('E1', 'e'), ('E2', 'e'), ('I1', 'i'), ('I2', 'i'))
## Cantidad de las filas que se cotizan por línea (Calc_param = ATR_Lineas): la configuración es de 16 líneas.
LINEAS = 16

if st:
    @st.composite
    def matrices(draw):
        """Accesorios de una máquina: nombre, ESTANDAR, reglas `[(grupo, sufijo)]`, precio y si va por línea."""
        accesorios = []
        for indice in range(draw(st.integers(1, 7))):
            reglas = []
            for grupo, tipo in draw(st.lists(st.sampled_from(GRUPOS), unique=True, max_size=3)):
                sufijo = {'u': 'u', 'e': draw(st.sampled_from(['e', 'e', 'et'])),
                          'i': draw(st.sampled_from(['i', 'i', 'it']))}[tipo]
                reglas.append((grupo, sufijo))
            accesorios.append({
                'nombre': f'Acc {indice + 1}',
                'estandar': draw(st.booleans()),
                'reglas': reglas,
                'precio': draw(st.integers(0, 500)),
                'por_linea': draw(st.booleans()),
            })
        # Al azar, casi todas las matrices son incoherentes: la mitad se repara para probar reglas ricas
        if draw(st.booleans()):
            _reparar(accesorios)
        return accesorios


def _reparar(accesorios):
    """Corrige lo más común que hace incoherente una matriz al azar (ver _coherente()), sin garantizarlo."""
    for acc in accesorios:
        opcion = next((r for r in acc['reglas'] if r[1] == 'u'), None)
        if opcion:
            acc['reglas'] = [r for r in acc['reglas'] if r == opcion or r[1] in ('e', 'et')]
        elif any(s == 'it' for _g, s in acc['reglas']):
            acc['reglas'] = [r for r in acc['reglas'] if r[1] != 'i']
    for grupo, tipo in GRUPOS:
        miembros = [acc for acc, _s in _miembros(accesorios, grupo)]
        estandar = [acc for acc in miembros if acc['estandar']]
        if tipo == 'u' and miembros:
            for acc in estandar[1:]:
                acc['estandar'] = False
            if not estandar:
                miembros[0]['estandar'] = True
        elif tipo == 'e':
            for acc in estandar[1:]:  # el ESTANDAR de una opción única no se toca: sale de la exclusión
                if any(s == 'u' for _g, s in acc['reglas']):
                    acc['reglas'] = [r for r in acc['reglas'] if r[0] != grupo]
                else:
                    acc['estandar'] = False
        elif tipo == 'i' and not any(acc['estandar'] for acc, s in _miembros(accesorios, grupo) if s == 'it'):
            for acc, sufijo in _miembros(accesorios, grupo):
                if sufijo == 'i':
                    acc['estandar'] = False


def _csv(accesorios):
    """@return Matriz CSV de la máquina `Prop` (16 líneas, 52 cm) con esos accesorios."""
    filas = ['Prop,BASE,1000,,,,,,16 Lineas,52 cm']
    for acc in accesorios:
        filas.append(','.join([
            'Prop', 'ESTANDAR' if acc['estandar'] else 'OPCIONAL', '', acc['nombre'], str(acc['precio']),
            'ATR_Lineas' if acc['por_linea'] else '', '|'.join(f'{g}:{s}' for g, s in acc['reglas']), '', '', '']))
    return HEADER + '\n'.join(filas) + '\n'


def _miembros(accesorios, grupo):
    """@return Accesorios del grupo, cada uno con su sufijo en ese grupo: [(accesorio, sufijo)]."""
    return [(acc, sufijo) for acc in accesorios for g, sufijo in acc['reglas'] if g == grupo]


def _coherente(accesorios):
    """Reglas de docs/importador.md (§4): lo que una matriz tiene que cumplir para importarse.

    - Un miembro de una opción única puede estar además en exclusiones, pero no en una inclusión ni en otra opción.
    - Un habilitante (`:it`) de una inclusión no puede depender (`:i`) de otra (issue #53).
    - Cada opción única tiene exactamente un ESTANDAR; una exclusión, como máximo uno.
    - Un ESTANDAR que depende de una inclusión tiene su habilitante también ESTANDAR (o es el habilitante).

    @return True si la matriz es coherente.
    """
    for acc in accesorios:
        tipos = [s for _g, s in acc['reglas']]
        if 'u' in tipos and (tipos.count('u') > 1 or {'i', 'it'} & set(tipos)):
            return False
        if 'it' in tipos and 'i' in tipos:
            return False
    for grupo, tipo in GRUPOS:
        miembros = _miembros(accesorios, grupo)
        estandar = [acc for acc, _s in miembros if acc['estandar']]
        if not miembros:
            continue
        if tipo == 'u' and len(estandar) != 1:
            return False
        if tipo == 'e' and len(estandar) > 1:
            return False
        if tipo == 'i':
            habilitante_estandar = any(acc['estandar'] for acc, s in miembros if s == 'it')
            if any(acc['estandar'] and s == 'i' and not habilitante_estandar for acc, s in miembros):
                return False
    return True


def _valida(accesorios, elegidos):
    """Reglas de una selección: una de cada opción única, como máximo una de cada exclusión y ningún `:i` de un
    grupo sin un `:it` de ese mismo grupo.

    @param elegidos Nombres de los accesorios elegidos.
    @return True si la selección cumple las reglas.
    """
    for grupo, tipo in GRUPOS:
        miembros = _miembros(accesorios, grupo)
        if not miembros:
            continue
        en_grupo = [(acc, s) for acc, s in miembros if acc['nombre'] in elegidos]
        if tipo == 'u' and len(en_grupo) != 1:
            return False
        if tipo == 'e' and len(en_grupo) > 1:
            return False
        if tipo == 'i' and any(s == 'i' for _a, s in en_grupo) and not any(s == 'it' for _a, s in en_grupo):
            return False
    return True


@tagged('post_install', '-at_install')
@requiere_hypothesis
class TestPropiedadesConfigurador(CotizadorCase):

    def test_reglas_de_accesorios(self):
        self.assertIsNotNone(st, 'COTIZADOR_EXIGIR_HYPOTHESIS está activo y Hypothesis no está instalado')
        from hypothesis import given
        env = self.env
        estadisticas = Counter()

        @ajustes(500)
        @given(accesorios=matrices(), datos=st.data())
        def propiedad(accesorios, datos):
            with deshacer(env):
                asistente = analyze_matrix(env, _csv(accesorios))
                coherente = _coherente(accesorios)
                assert asistente.has_errors != coherente, (
                    f'el importador {"rechaza" if asistente.has_errors else "acepta"} una matriz '
                    f'{"coherente" if coherente else "incoherente"}:\n{_csv(accesorios)}\n{asistente.analysis_summary}')
                if not coherente:
                    estadisticas['matriz incoherente: rechazada'] += 1
                    return
                asistente.action_import()
                config = find_config(env, 'Prop', '16 Lineas', '52 cm')
                linea_de = {line.product_id.name: line for line in config.accessory_line_ids}
                assert set(linea_de) == {acc['nombre'] for acc in accesorios}

                estandar = {acc['nombre'] for acc in accesorios if acc['estandar']}
                assert _valida(accesorios, estandar), 'la selección inicial (los ESTANDAR) no cumple las reglas'
                al_azar = datos.draw(st.sampled_from([True, True, True, False]), label='al azar')
                elegidos = set(datos.draw(st.sets(st.sampled_from(sorted(linea_de))), label='elegidos')
                               if al_azar else estandar)
                seleccion = env['sembradora.config.accessory.line'].union(*(linea_de[n] for n in elegidos))

                hecha, _ = intentar(env, estadisticas, 'validar selección',
                                    lambda: config._check_accessory_selection(seleccion))
                assert hecha == _valida(accesorios, elegidos), (
                    f'el servidor {"acepta" if hecha else "rechaza"} {sorted(elegidos)}, que '
                    f'{"no " if hecha else ""}cumple las reglas:\n{_csv(accesorios)}')
                if not hecha:
                    return

                order = self._order()
                hecha, _ = intentar(env, estadisticas, 'agregar configuración',
                                    lambda: order._cotizador_add_configuration(config, seleccion))
                assert hecha, 'el servidor validó la selección y después no la agregó'
                productos = order.order_line.filtered(lambda l: not l.display_type)
                maquina = productos.filtered(lambda l: l.product_id.product_tmpl_id == config.modelo_id)
                assert len(maquina) == 1 and maquina.product_uom_qty == 1
                cantidades = {line.product_id.name: line.product_uom_qty for line in productos - maquina}
                esperadas = {acc['nombre']: LINEAS if acc['por_linea'] else 1
                             for acc in accesorios if acc['nombre'] in elegidos}
                assert cantidades == esperadas, f'accesorios en la cotización {cantidades}, esperados {esperadas}'
                [datos_maquina] = order._cotizador_machines_data()
                assert datos_maquina['config_id'] == config.id and not datos_maquina['missing']
                assert set(datos_maquina['selected_line_ids']) == set(seleccion.ids), \
                    'el configurador no reconstruye la selección al editar la máquina'

        propiedad()
        informar('Configurador', estadisticas)
        self.assertGreater(estadisticas['agregar configuración: hecha'], 50, 'casi no se probaron selecciones válidas')
        self.assertGreater(estadisticas['validar selección: rechazada'], 20, 'casi no se probaron selecciones inválidas')
