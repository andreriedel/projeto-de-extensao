# Site - gráficos a partir de um .obj

O site recebe um arquivo `.obj`, roda nele as mesmas medições do projeto (pasta `nucleo/`) e desenha os gráficos no navegador: busca, inserção e remoção (por operação e por estrutura), consultas topológicas e memória.

- **backend/** - API em Python (FastAPI). Não reimplementa nada: importa as estruturas e os benchmarks de `nucleo/`.
- **frontend/** - interface em React (Vite). Os gráficos são SVG desenhados pelo próprio site, sem biblioteca de gráficos.

## Executável (Windows)

`EstruturasDeMalhas.exe` (nesta pasta) é o site inteiro num só arquivo: Python, servidor, núcleo, malhas de exemplo e o site compilado. Roda num computador sem Python nem Node instalados.

- Dê dois cliques. Abre uma janela preta com o endereço do servidor (normalmente http://127.0.0.1:8000/) e, em seguida, o navegador já na página.
- Se a porta 8000 estiver ocupada, ele usa outra e mostra qual na janela.
- Para encerrar, feche a janela.
- Na primeira vez, o Windows pode mostrar o aviso "O Windows protegeu o computador", porque o arquivo não tem assinatura digital: clique em "Mais informações" e depois em "Executar assim mesmo".

Para gerar o executável de novo (depois de mudar o código), a partir de `website/`:

```
pip install -r backend/requirements.txt pyinstaller
python gerar_executavel.py
```

O script compila o site (`npm run build`, precisa do Node.js) e empacota tudo com o PyInstaller em `EstruturasDeMalhas.exe`, nesta pasta. O ponto de entrada é `backend/iniciar.py`, que também serve para rodar o site sem o executável: `python iniciar.py` (a partir de `backend/`, com o site já compilado).

## Executável (Linux)

`EstruturasDeMalhas-linux` é o mesmo site num só arquivo, para Linux em processador x86-64 (o comum em PCs). Também roda sem Python nem Node instalados.

- Num terminal, na pasta do arquivo: `./EstruturasDeMalhas-linux`. Ele mostra o endereço do servidor (normalmente http://127.0.0.1:8000/) e abre o navegador, se houver interface gráfica.
- Se o arquivo não abrir por falta de permissão, rode antes `chmod +x EstruturasDeMalhas-linux`.
- Sem interface gráfica, use `./EstruturasDeMalhas-linux --sem-navegador`. O site só atende nesse próprio computador (127.0.0.1).
- Para encerrar, aperte Ctrl+C ou feche o terminal.

O PyInstaller só gera executável para o sistema em que roda, então o do Linux precisa ser gerado numa máquina Linux (ou no WSL, o Linux do Windows), com Python 3.10 ou mais novo. A partir de `website/`:

```
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt pyinstaller
python gerar_executavel.py
```

Sem Node.js na máquina, o script usa o site já compilado em `frontend/dist`, que é o mesmo em qualquer sistema (pode ser copiado do Windows). O executável funciona em distribuições com a mesma versão da glibc da máquina em que foi gerado, ou mais nova. Para ele servir no maior número de distribuições, gere numa distribuição mais antiga, como o Ubuntu 22.04.

## Requisitos

- Python 3.10 ou mais novo, com `pip install -r backend/requirements.txt` (FastAPI e Uvicorn).
- Node.js 18 ou mais novo (só para desenvolver ou compilar o frontend).

## Rodar em desenvolvimento

Em dois terminais:

```
cd website/backend
uvicorn app:app --reload --port 8000
```

```
cd website/frontend
npm install        # só na primeira vez
npm run dev        # abre em http://localhost:5173
```

O Vite repassa as chamadas `/api` para o backend na porta 8000.

## Rodar só com o backend

```
cd website/frontend
npm run build      # gera website/frontend/dist/
cd ../backend
uvicorn app:app --port 8000
```

Com a pasta `dist/` presente, o backend serve o site em http://localhost:8000.

## Como funciona

1. **Envio.** O navegador lê o `.obj` e manda o texto para `POST /api/analises`, ou escolhe um exemplo de `nucleo/data-structures/obj/`. O servidor só grava o arquivo e põe a análise na fila; o identificador dela é criado pelo navegador, para dar para cancelar até durante o envio.
2. **Preparação** (`backend/malha.py`). Já no processo da análise, o arquivo passa pelo `carregar_malha` do núcleo, a mesma leitura dos programas de terminal (detalhes na seção 3 de `MANUAL.md`):
   - polígonos viram triângulos;
   - vértices com a mesma coordenada são unidos;
   - faces degeneradas, faces repetidas e vértices soltos são descartados;
   - a malha é recusada, com o motivo, se tiver linha malformada (com o número da linha), aresta em 3 ou mais faces ou não for orientável.

   O site só monta o resumo mostrado na página. Não há limite de triângulos (só o de 20 MB por arquivo). As estruturas leem o mesmo arquivo e o limpam do mesmo jeito ao carregar.
3. **Medição** (`backend/analise.py`). O formulário oferece 1, 3, 5, 10 ou 100 execuções completas (a API aceita de 1 a 100). Para cada execução, o backend chama `BenchmarkCRUD.medir` das 5 estruturas, por meio do registro `estruturas.py`, e depois `bench_topologia.medir`. A memória vem de `bench_memoria.calcular`. O resultado é a média e o desvio-padrão entre as execuções.
   - A preparação e a medição rodam num processo separado do servidor. Numa thread, os tempos saíam até 2× maiores.
   - Só uma análise roda por vez, para uma não atrapalhar o cronômetro da outra.
   - O número de repetições segue o tamanho da malha: repetições × faces fica em torno de 50.000 por execução. A casa usa 2.000 repetições, como no núcleo, e o carro, cerca de 350. Acima de 5.000 faces fica no mínimo de 10 repetições, e o tempo passa a crescer na proporção do tamanho: cada execução leva de 5 a 10 s até umas 5.000 faces, cerca de 30 s com 10.000 e de 1 a 2 min com 50.000. O total é esse tempo vezes o número de execuções: com 100, a casa leva cerca de 7 min e o carro cerca de 9 min.
4. **Progresso e resultado.** O frontend consulta `GET /api/analises/{id}` até a análise terminar e desenha os gráficos. O botão "Baixar dados (JSON)" salva os números.
5. **Cancelamento.** O botão "Cancelar", no cartão de progresso, interrompe o envio se ele ainda estiver a caminho e chama `DELETE /api/analises/{id}`. O servidor tira a análise da fila ou encerra o processo dela, em qualquer etapa. Se o cancelamento chegar antes do arquivo, o arquivo é descartado quando chega.

Os tempos absolutos dependem da máquina e da carga do momento. O que se compara com segurança é a ordem de grandeza entre as estruturas.

## Testes

A partir de `website/` (cerca de 15 s):

```
python -m unittest discover -s testes -v
```

Eles conferem o preparo da malha (resumo, inclusive de uma malha acima de 50.000 triângulos), uma análise completa, a API de ponta a ponta (inclusive o limite de 100 execuções) e o cancelamento (na fila, durante a medição, com o processo de fato encerrado, e antes de o envio chegar). A API é testada com um servidor de verdade, numa thread, e a medição roda num processo separado, como no uso normal. A limpeza e a validação das malhas e as respostas das estruturas têm os testes do núcleo (`nucleo/testes`).

Depois de mudar o código do núcleo ou do site, gere o executável de novo (`python gerar_executavel.py`). Ele guarda uma cópia do código, e as mudanças só chegam a ele assim.
