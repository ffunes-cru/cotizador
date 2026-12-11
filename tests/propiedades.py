"""@file
Base común de las pruebas basadas en propiedades (Hypothesis) del cotizador (issue #53).

Una prueba basada en propiedades no prueba un caso pensado por alguien: Hypothesis arma cientos de datos o de
secuencias de operaciones al azar y, después de cada una, verifica que se cumplan los invariantes del módulo. Si
alguna los rompe, la achica hasta el caso mínimo que los rompe y lo muestra.

Hypothesis no es dependencia del módulo: si no está instalado, estas pruebas se saltean. En el CI se instala y
`COTIZADOR_EXIGIR_HYPOTHESIS=1` hace que su ausencia sea un error. Variables de entorno:

- `COTIZADOR_HYPOTHESIS_EJEMPLOS`: cantidad de ejemplos o secuencias de cada prueba (si no, la de cada una).
- `COTIZADOR_HYPOTHESIS_AL_AZAR=1`: datos distintos en cada corrida. Por defecto son siempre los mismos, para que el
  CI no falle un día sí y otro no.
- `COTIZADOR_HYPOTHESIS_MOTIVOS=1`: en las estadísticas, además, el motivo de cada rechazo.
"""
import contextlib
import logging
import os
import unittest

from odoo.exceptions import UserError

try:
    from hypothesis import HealthCheck, settings, strategies as st
except ImportError:
    st = None

_logger = logging.getLogger(__name__)

## Con esta variable, que falte Hypothesis es un error (el CI la activa).
EXIGIR = bool(os.environ.get('COTIZADOR_EXIGIR_HYPOTHESIS'))

## Decorador de las clases de prueba: sin Hypothesis se saltean, salvo que el CI lo exija.
requiere_hypothesis = unittest.skipUnless(st or EXIGIR, 'Hypothesis no está instalado (pip install hypothesis)')


def ajustes(ejemplos, pasos=None):
    """Configuración de Hypothesis de una prueba.

    @param ejemplos Cantidad de ejemplos por defecto (COTIZADOR_HYPOTHESIS_EJEMPLOS la reemplaza).
    @param pasos Operaciones por secuencia, en las máquinas de estado.
    @return hypothesis.settings.
    """
    valores = {
        'max_examples': int(os.environ.get('COTIZADOR_HYPOTHESIS_EJEMPLOS', ejemplos)),
        'derandomize': not os.environ.get('COTIZADOR_HYPOTHESIS_AL_AZAR'),
        'deadline': None,
        'database': None,
        'suppress_health_check': list(HealthCheck),
    }
    if pasos:
        valores['stateful_step_count'] = pasos
    return settings(**valores)


@contextlib.contextmanager
def deshacer(env):
    """Corre un ejemplo en un savepoint que se deshace al terminar, pase lo que pase.

    @param env Entorno de la prueba.
    """
    punto = env.cr.savepoint()
    try:
        yield
    finally:
        punto.close(rollback=True)
        env.invalidate_all()


def intentar(env, estadisticas, nombre, operacion):
    """Ejecuta una operación en un savepoint. Un rechazo de negocio (UserError y sus derivadas: ValidationError,
    AccessError, MissingError) deshace la operación y es un resultado válido; cualquier otra excepción es un error
    del módulo y hace fallar la prueba.

    @param env Entorno de la prueba.
    @param estadisticas Counter con las operaciones hechas y rechazadas.
    @param nombre Nombre de la operación, para las estadísticas.
    @param operacion Función sin argumentos.
    @return (True, resultado) si se hizo; (False, error) si se rechazó.
    """
    try:
        with env.cr.savepoint():
            resultado = operacion()
    except UserError as error:
        env.invalidate_all()
        estadisticas[f'{nombre}: rechazada'] += 1
        if os.environ.get('COTIZADOR_HYPOTHESIS_MOTIVOS'):
            estadisticas[f'  motivo de {nombre}: {str(error)[:100]}'] += 1
        return False, error
    env.invalidate_all()
    estadisticas[f'{nombre}: hecha'] += 1
    return True, resultado


def informar(prueba, estadisticas):
    """Deja en el log lo que exploró una prueba.

    @param prueba Nombre de la prueba.
    @param estadisticas Counter de la prueba.
    """
    _logger.info('%s, casos explorados:\n%s', prueba,
                 '\n'.join(f'  {n:6} {clave}' for clave, n in sorted(estadisticas.items())))
