# Inicia o site num só comando: sobe o servidor e abre o navegador.
#
#     python iniciar.py                  (a partir de website/backend)
#     python iniciar.py --sem-navegador  (só o servidor, sem abrir o navegador)
#
# Precisa do site compilado (website/frontend/dist, gerado por `npm run build`).
# É também o ponto de entrada do executável gerado por website/gerar_executavel.py.
# Para encerrar, feche a janela (ou Ctrl+C).

import multiprocessing
import os
import socket
import sys
import threading
import time
import webbrowser

PORTA_PREFERIDA = 8000


def _porta_livre():
    # A porta 8000 se estiver livre; senão, qualquer uma que o sistema der.
    for porta in (PORTA_PREFERIDA, 0):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", porta))
            except OSError:
                continue
            return s.getsockname()[1]
    raise RuntimeError("nenhuma porta livre")


def _abrir_quando_pronto(url, porta):
    # Espera o servidor aceitar conexões e só então abre o navegador.
    for _ in range(200):
        try:
            with socket.create_connection(("127.0.0.1", porta), timeout=0.2):
                break
        except OSError:
            time.sleep(0.1)
    webbrowser.open(url)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    # Importados aqui, e não no topo: os processos de medição reexecutam este
    # arquivo e não precisam do servidor.
    import uvicorn
    import app as modulo_app

    porta = _porta_livre()
    url = f"http://127.0.0.1:{porta}/"
    print("Estruturas de dados para malhas poligonais", flush=True)
    if not os.path.isdir(modulo_app._DIST):
        print("Aviso: o site não está compilado; rode `npm run build` em website/frontend.", flush=True)
    print(f"Servidor rodando em {url}", flush=True)
    print("Para encerrar, feche esta janela ou aperte Ctrl+C.", flush=True)

    if "--sem-navegador" not in sys.argv:
        threading.Thread(target=_abrir_quando_pronto, args=(url, porta), daemon=True).start()
    uvicorn.run(modulo_app.app, host="127.0.0.1", port=porta, log_level="warning")


if __name__ == "__main__":
    # No executável, cada processo de medição é o próprio .exe reexecutado;
    # freeze_support() o desvia para a medição em vez de subir outro servidor.
    multiprocessing.freeze_support()
    main()
