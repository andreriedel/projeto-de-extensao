# Gera o executável do site: um único arquivo que embute o Python, o servidor,
# o núcleo (estruturas, benchmarks, malhas de exemplo) e o site já compilado.
# Roda num computador sem Python nem Node instalados: ao abrir, sobe o servidor
# e abre o navegador.
#
#     python gerar_executavel.py         (a partir de website/)
#
# O PyInstaller só gera executável para o sistema em que roda: no Windows sai o
# .exe, no Linux o executável do Linux. Para gerar (não para usar) é preciso, no
# Python, as dependências do backend e o PyInstaller:
#     pip install -r backend/requirements.txt pyinstaller
# e o Node.js para compilar o site. Sem Node, o script usa o site já compilado
# em frontend/dist, se existir (ele é o mesmo em qualquer sistema).
#
# Saída: website/EstruturasDeMalhas.exe (Windows) ou
#        website/EstruturasDeMalhas-linux (Linux)

import os
import shutil
import stat
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))                  # website/
NUCLEO = os.path.normpath(os.path.join(AQUI, "..", "nucleo"))
FRONTEND = os.path.join(AQUI, "frontend")
BACKEND = os.path.join(AQUI, "backend")
SAIDA = AQUI
TEMPORARIA = os.path.join(AQUI, "build_executavel")
WINDOWS = sys.platform == "win32"
NOME = "EstruturasDeMalhas" if WINDOWS else "EstruturasDeMalhas-linux"
ARQUIVO = NOME + ".exe" if WINDOWS else NOME


def apagar(pasta):
    # Apaga a pasta mesmo que o Windows tenha marcado algo nela como somente
    # leitura (o rmtree sozinho falha nesse caso).
    def liberar(funcao, caminho, _erro):
        os.chmod(caminho, stat.S_IWRITE)
        funcao(caminho)

    if not os.path.exists(pasta):
        return
    if sys.version_info >= (3, 12):
        shutil.rmtree(pasta, onexc=liberar)
    else:
        shutil.rmtree(pasta, onerror=liberar)


def compilar_site():
    npm = shutil.which("npm")
    if npm is None:
        if os.path.isfile(os.path.join(FRONTEND, "dist", "index.html")):
            print("      npm não encontrado: usando o site já compilado em frontend/dist.", flush=True)
            return
        sys.exit("Erro: npm não encontrado. Instale o Node.js para compilar o site.")
    if not os.path.isdir(os.path.join(FRONTEND, "node_modules")):
        subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=FRONTEND, check=True)
    subprocess.run([npm, "run", "build"], cwd=FRONTEND, check=True)


def empacotar():
    # Caminhos absolutos: com --specpath, o PyInstaller leria os relativos a
    # partir da pasta temporária.
    def dado(origem, destino):
        return ["--add-data", f"{origem}{os.pathsep}{destino}"]

    comando = [
        sys.executable, "-m", "PyInstaller",
        os.path.join(BACKEND, "iniciar.py"),
        "--name", NOME, "--onefile", "--console", "--noconfirm", "--clean",
        # onde estão os módulos importados pelo backend
        "--paths", BACKEND,
        "--paths", os.path.join(NUCLEO, "data-structures"),
        "--paths", os.path.join(NUCLEO, "results"),
        # o uvicorn escolhe partes de si mesmo em tempo de execução
        "--collect-submodules", "uvicorn",
        *dado(os.path.join(FRONTEND, "dist"), "site"),
        *dado(os.path.join(NUCLEO, "data-structures", "obj"), "obj"),
        "--distpath", SAIDA,
        "--workpath", TEMPORARIA,
        "--specpath", TEMPORARIA,
    ]
    subprocess.run(comando, check=True)
    apagar(TEMPORARIA)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print("[1/2] Compilando o site (npm run build)...", flush=True)
    compilar_site()
    print("[2/2] Empacotando o executável (PyInstaller)...", flush=True)
    empacotar()
    exe = os.path.join(SAIDA, ARQUIVO)
    tamanho = os.path.getsize(exe) / 1024 / 1024
    print(f"Pronto: {exe} ({tamanho:.0f} MB)")


if __name__ == "__main__":
    main()
