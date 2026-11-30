# Menu principal: escolhe uma das 5 estruturas e abre o programa interativo dela.
#
#     python main.py

from comum.medicao import configurar_saida
from estruturas import ESTRUTURAS, criar_cli


def main():
    configurar_saida()
    print("\n========== ESTRUTURAS DE DADOS PARA MALHAS ==========")
    for i, r in enumerate(ESTRUTURAS, start=1):
        print(f"  {i}) {r.nome}")
    print("  0) Sair\n")
    try:
        op = input("Escolha uma estrutura: ").strip()
    except EOFError:
        return
    if op == "0":
        return
    if not op.isdigit() or not 1 <= int(op) <= len(ESTRUTURAS):
        print("  Opção inválida.")
        return
    criar_cli(ESTRUTURAS[int(op) - 1].chave).executar()


if __name__ == "__main__":
    main()
