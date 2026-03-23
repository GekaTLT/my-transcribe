"""PyInstaller runtime hook: подменяет numba заглушкой.

numba тянет за собой coverage, который ломается в PyInstaller-сборке.
Whisper использует только @numba.jit — заглушка делает его no-op декоратором,
и функции работают как обычный Python.
"""

import types
import sys


def _jit(*args, **kwargs):
    """No-op замена numba.jit — возвращает функцию как есть."""
    if args and callable(args[0]):
        return args[0]
    return lambda fn: fn


numba = types.ModuleType("numba")
numba.jit = _jit
sys.modules["numba"] = numba
