# Ponte para o código do núcleo.
#
# O site não duplica as estruturas nem os benchmarks: importa-os direto de
# nucleo/data-structures e nucleo/results. Este módulo só coloca essas
# duas pastas no sys.path; importe-o antes de qualquer módulo do núcleo.

import os
import sys

_AQUI = os.path.dirname(os.path.abspath(__file__))                       # website/backend
NUCLEO = os.path.normpath(os.path.join(_AQUI, "..", "..", "nucleo"))
DATA_STRUCTURES = os.path.join(NUCLEO, "data-structures")
RESULTS = os.path.join(NUCLEO, "results")

for _pasta in (DATA_STRUCTURES, RESULTS):
    if _pasta not in sys.path:
        sys.path.insert(0, _pasta)
