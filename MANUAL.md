# Manual de uso - Estruturas de dados para malhas poligonais

Este projeto implementa, em Python puro (só a biblioteca padrão), cinco estruturas de dados clássicas da computação gráfica para representar malhas poligonais. Todas são construídas a partir do mesmo arquivo `.obj`, e cada uma pode ser explorada num programa interativo de terminal, medida em benchmarks e comparada com a sua análise assintótica. O código fica em `nucleo/`; este manual e as análises ficam na raiz do projeto. O site (`website/`) usa o mesmo núcleo e tem o seu próprio guia, o [README do site](website/README.md).

| # | Estrutura | Arquivo | O que busca/insere/remove |
|---|-----------|---------|---------------------------|
| 1 | Lista de Faces | `face_list.py` | face |
| 2 | Lista de Vértices-Faces | `vertex_face_list.py` | face |
| 3 | Lista de Adjacência | `adjacency_list.py` | aresta |
| 4 | Winged-edge | `winged_edge.py` | aresta |
| 5 | Half-edge | `half_edge.py` | face |

## 1. Requisitos

- **Python 3.8 ou superior.** As estruturas, o leitor de `.obj` e os benchmarks usam apenas a biblioteca padrão; não há nada a instalar para usá-los.
- **matplotlib**, apenas para gerar os gráficos (`pip install matplotlib`). Sem ele, os benchmarks rodam normalmente e só a etapa de gráficos é pulada.

Os comandos deste manual partem da pasta `nucleo/`, salvo indicação em contrário.

## 2. Organização das pastas

```
MANUAL.md                   este manual
analise-assintotica/        análise teórica de cada estrutura (um .md por estrutura)
nucleo/                     o código (comandos deste manual partem daqui)
  rodar_testes.py           roda todos os benchmarks e gera todos os gráficos
  data-structures/          código das estruturas
    obj/                    malhas de teste (house.obj, car.obj)
    obj_loader.py           leitor e validador de arquivos .obj
    face_list.py ... half_edge.py   as 5 estruturas
    main.py                 menu para escolher uma estrutura
    estruturas.py           registro das 5 estruturas
    comum/                  código compartilhado (entrada, medição, benchmark, menu)
  results/                  resultados medidos, uma pasta por malha
    bench_topologia.py      benchmark das consultas topológicas
    bench_memoria.py        análise de memória
    memoria.md              explicação da análise de memória
    house/, car/            CSVs e gráficos (imgs/) de cada malha
    imgs/                   gráficos que comparam as malhas entre si
    scripts/                geradores de gráficos (matplotlib)
  testes/                   testes automáticos (python -m unittest discover -s testes -v)
website/                    o site (backend FastAPI + frontend React) e os executáveis
```

## 3. As malhas de teste

As malhas ficam em `data-structures/obj/`, no formato Wavefront OBJ.

| Malha | Vértices | Arestas | Faces | Partes | Para que serve |
|-------|---------:|--------:|------:|-------:|----------------|
| `house.obj` | 10 | 24 | 16 | 1 | casa simples, fácil de conferir à mão |
| `car.obj` | 80 | 210 | 140 | 5 | malha maior, para ver como os tempos crescem |

Para conferir uma malha (tamanho, fórmula de Euler, se é fechada e o que a limpeza mudou):

```
cd data-structures
python obj_loader.py car
```

Para usar uma malha própria, coloque o arquivo `.obj` em `data-structures/obj/` (ele passa a aparecer na lista de escolha de todos os programas) ou informe o caminho completo do arquivo. Qualquer `.obj` exportado por um programa de modelagem serve, desde que as 5 estruturas consigam representá-lo. Ao carregar, a malha passa por uma limpeza automática, igual em todos os programas e no site:

- polígonos com mais de 3 vértices são divididos em triângulos;
- vértices com a mesma coordenada são unidos num só (arquivos exportados costumam repetir vértices nas costuras de textura);
- faces degeneradas (com vértice repetido), faces repetidas e vértices que nenhuma face usa são descartados;
- o sentido das faces é corrigido quando é inconsistente (só na Winged-edge e na Half-edge, que precisam disso).

Os ajustes feitos aparecem na tela ao carregar. A malha é recusada, com o motivo, se o arquivo tiver uma linha malformada (o aviso mostra o número da linha), se alguma aresta estiver em 3 ou mais faces ou se a malha não for orientável (como uma faixa de Möbius): a Winged-edge e a Half-edge não representam esses casos. Malhas com borda (abertas, com buracos) e com várias partes são aceitas.

## 4. Programa interativo

Abra o menu principal e escolha a estrutura:

```
cd data-structures
python main.py
```

Ou abra uma estrutura diretamente:

```
python face_list.py
python vertex_face_list.py
python adjacency_list.py
python winged_edge.py
python half_edge.py
```

O programa pergunta qual `.obj` carregar (Enter usa `house.obj`; pode-se digitar `car` ou `car.obj`). Em seguida mostra a descrição da estrutura, a legenda de vértices (`V0`, `V1`, ...) e o conteúdo carregado.

### 4.1 Menu

| Opção | Listas (estruturas 1–3) | Winged-edge e Half-edge |
|-------|-------------------------|-------------------------|
| 1 | Buscar | Buscar |
| 2 | Inserir | Inserir |
| 3 | Remover | Remover |
| 4 | Listar o conteúdo | Listar o conteúdo |
| 5 | Legenda de vértices | Consultas topológicas |
| 6 | Estatísticas (memória) | Legenda de vértices |
| 7 | Consultas topológicas | Estatísticas (memória) |
| 0 | Sair | Sair |

Toda busca, inserção, remoção e consulta mostra o tempo de execução daquela operação.

### 4.2 Como informar vértices, arestas e faces

Cada vértice pode ser dado pelo **rótulo** da legenda ou pelas **coordenadas**. Vértices são separados por `;`.

| Entrada | Exemplo com rótulos | Exemplo com coordenadas |
|---------|---------------------|-------------------------|
| vértice | `V0` | `0,0,0` |
| aresta (2 vértices) | `V0;V1` | `0,0,0; 4,0,0` |
| face (3 vértices) | `V0;V2;V1` | `0,0,0; 4,4,0; 4,0,0` |

A ordem dos vértices não importa: `V0;V2;V1` e `V1;V0;V2` são a mesma face. Vértices criados por uma inserção ganham um rótulo novo (por exemplo `V10`) e podem ser usados em seguida pelo rótulo.

### 4.3 Consultas topológicas

São as perguntas sobre vizinhança que motivam as estruturas mais elaboradas:

| Consulta | Listas de faces (1, 2) | Adjacência (3) | Winged-edge e Half-edge (4, 5) |
|----------|:---:|:---:|:---:|
| Faces de uma aresta | ✓ | - | ✓ |
| Faces de um vértice | ✓ | - | ✓ |
| Arestas de um vértice | ✓ | ✓ | ✓ |
| Faces vizinhas de uma face | ✓ | - | ✓ |
| Arestas vizinhas de uma aresta | ✓ | ✓ | ✓ |

A Lista de Adjacência guarda só vértices e arestas, por isso não responde às consultas sobre faces. A Winged-edge tem ainda a consulta "as 4 asas de uma aresta", e a Lista de Adjacência a consulta "duas arestas são adjacentes?". Na Winged-edge e na Half-edge, "faces vizinhas" recebe o número da face (ex.: `0`), e não os seus vértices.

### 4.4 O que as operações fazem na malha

- Uma inserção cria os vértices que ainda não existem; uma remoção nunca apaga vértices (eles podem ficar sem faces ou sem arestas).
- Inserir algo que já existe, ou remover algo que não existe, não altera nada e é avisado.
- Na Winged-edge, uma aresta inserida entra "sem face", e remover uma aresta deixa abertas as faces que ela fechava. Na Half-edge, uma face inserida com vértices novos fica sem vizinhas. Manter a malha sempre fechada exigiria operações mais complexas (os operadores de Euler), fora do escopo deste projeto.

As alterações valem só enquanto o programa está aberto; o arquivo `.obj` nunca é modificado.

## 5. Benchmarks

### 5.1 Tudo de uma vez

```
python rodar_testes.py                          # todas as malhas, 10 execuções
python rodar_testes.py car                      # só o carro
python rodar_testes.py house car --runs 5 --reps 500
```

Para cada malha, o script mede as 5 estruturas, as consultas topológicas e a memória, mostra um resumo no terminal e, no fim, gera todos os gráficos. `--runs` é o número de execuções completas (padrão 10) e `--reps` o número de repetições de cada operação em cada execução (padrão 2000). Os CSVs da malha medida são sobrescritos. A rodada completa leva alguns minutos.

### 5.2 Benchmarks separados

Busca, inserção e remoção de uma estrutura:

```
cd data-structures
python face_list.py --benchmark car.obj 1        # execução nº 1, 2000 repetições
python face_list.py --benchmark car.obj 2 500    # execução nº 2, 500 repetições
```

Cada chamada acrescenta uma execução ao CSV, de modo que várias chamadas com números diferentes formam a série usada nos gráficos.

Consultas topológicas e memória:

```
cd results
python bench_topologia.py                 # todas as malhas, 10 execuções
python bench_topologia.py house.obj 5     # só a casa, 5 execuções
python bench_memoria.py
```

### 5.3 O que é medido

- **Busca, inserção e remoção**, em três casos: melhor (o primeiro elemento da estrutura), médio (cada elemento da malha, em sequência) e pior (um elemento que não existe, ou um elemento novo, no caso da inserção). Antes de cada repetição a estrutura é restaurada ao estado original, e o resultado é o tempo médio por operação.
- **Consultas topológicas:** cada consulta é feita sobre todos os elementos da malha, e o resultado é o tempo médio por consulta.
- **Memória:** não é medida pelo relógio. É calculada a partir do número de vértices, arestas e faces, contando 24 bytes por coordenada e 8 bytes por referência. O documento `nucleo/results/memoria.md` explica o modelo em detalhe.

Tempos de microbenchmark variam com a carga da máquina. A comparação mais confiável é a ordem de grandeza entre estruturas e entre malhas medidas na mesma rodada; para números estáveis, rode com o computador na tomada e sem outros programas pesados abertos.

## 6. Resultados e gráficos

Para cada malha, `results/<malha>/` contém:

| Arquivo | Conteúdo |
|---------|----------|
| `<estrutura>.csv` | tempos de busca/inserção/remoção (colunas `run, operacao, caso, ..., tempo_medio_ns`) |
| `topologia.csv` | tempos das consultas topológicas |
| `memoria.csv` | bytes de geometria e de conectividade por estrutura |
| `imgs/estrutura_<estrutura>.png` | as 3 operações de uma estrutura, nos 3 casos |
| `imgs/operacao_<operação>.png` | uma operação comparada entre as 5 estruturas |
| `imgs/topologia.png` | as consultas topológicas comparadas entre as estruturas |
| `imgs/memoria_<malha>.png` | memória de cada estrutura, separando coordenadas e referências |

`results/imgs/memoria_escala.png` compara a memória entre as malhas. Os tempos estão em microssegundos (µs), e as barras de erro mostram a variação entre as execuções.

Para refazer só os gráficos, a partir dos CSVs existentes:

```
cd results/scripts
python grafico_por_estrutura.py
python grafico_por_operacao.py
python grafico_topologia.py
python grafico_memoria.py
```

## 7. Análise assintótica

A pasta [`analise-assintotica/`](analise-assintotica/), na raiz do projeto, tem um documento por estrutura, com o custo teórico de cada operação (melhor, médio e pior caso), das consultas topológicas e da memória, e uma seção que confronta a teoria com os tempos medidos. Os documentos usam fórmulas em LaTeX e podem ser lidos em qualquer visualizador de Markdown com suporte a KaTeX/MathJax (como o GitHub ou o VS Code).

## 8. Para quem vai modificar o código

Cada arquivo de estrutura tem três partes: a **classe da estrutura** (só dados e algoritmos), a classe de **benchmark** (quais elementos usar como casos de teste e como copiar e restaurar o estado) e a classe da **CLI** (listagem, mensagens, estatísticas e consultas). O roteiro comum fica em `data-structures/comum/`: `benchmark.py` define `BenchmarkCRUD` e `cli.py` define `CLIEstrutura`, e as estruturas só preenchem os passos que mudam (padrão Template Method).

Para acrescentar uma 6ª estrutura:

1. Crie o arquivo com a classe da estrutura (métodos `from_obj`, `search`, `insert` e `remove`) e as subclasses de `BenchmarkCRUD` e `CLIEstrutura`, seguindo uma das existentes como modelo.
2. Registre-a na lista `ESTRUTURAS` de `data-structures/estruturas.py`. Com isso ela aparece no `main.py` e no `rodar_testes.py`.
3. Para incluí-la também nas análises transversais, acrescente-a em `results/bench_topologia.py`, `results/bench_memoria.py` e na lista `STRUCTURES` de `results/scripts/_dados.py` (com uma cor).

Convenções do código: português nos nomes, comentários e mensagens; comentários com `#`; biblioteca padrão apenas (matplotlib só em `results/scripts/`); coordenadas comparadas com 6 casas decimais.

### 8.1 Testes automáticos

Depois de mudar o código, rode os testes (a partir de `nucleo/`, levam poucos segundos):

```
python -m unittest discover -s testes -v
```

Eles conferem:

- a leitura, a limpeza e as recusas de malhas (`test_carregamento.py`), inclusive que a casa e o carro não mudam com a limpeza;
- as respostas das consultas topológicas das 5 estruturas, comparadas com uma conta por força bruta, na casa, no carro e em malhas incomuns: triângulo solto, tetraedro, malha com buraco, dois triângulos presos por um vértice, arquivo no formato do Blender etc. (`test_consultas.py`);
- que os benchmarks rodam em todas essas malhas e que o modelo de memória dá os números das análises (`test_benchmarks.py`).

As malhas de teste ficam em `testes/malhas_teste.py`; para cobrir um caso novo, basta acrescentá-lo lá.

## 9. Problemas comuns

| Sintoma | Causa e solução |
|---------|-----------------|
| Acentos ou `µ` aparecem trocados no terminal do Windows | Os programas já ajustam a saída para UTF-8. Se persistir, rode `chcp 65001` antes ou use o Windows Terminal. |
| `Arquivo não encontrado` ao escolher a malha | O nome deve existir em `data-structures/obj/` (com ou sem `.obj`), ou ser o caminho completo do arquivo. |
| `Malha recusada (...): ...` | O motivo vem na mensagem: uma linha malformada do arquivo (com o número dela), uma aresta em 3 ou mais faces ou uma malha não orientável. Veja a seção 3. |
| `(gráficos não gerados: matplotlib não está instalado)` | Instale com `pip install matplotlib`; os CSVs já foram gravados. |
| `Entrada inválida: ...` | Confira o formato da seção 4.2: separador `;`, 2 vértices para aresta, 3 para face, todos distintos. |
| Winged-edge ou Half-edge com faces sem vizinhas logo ao carregar | A malha tem borda (não é fechada), o que é permitido: do outro lado da borda fica "sem face". Confira com `python obj_loader.py <malha>`. |

## 10. O site e os executáveis

Além dos programas de terminal, o projeto tem um site que recebe um `.obj` qualquer, roda as mesmas medições do núcleo (de 1 a 100 execuções) e desenha os gráficos no navegador. Ele importa o núcleo, sem duplicá-lo, e pode ser aberto por um executável único para Windows ou para Linux. Como rodar, a API e como gerar os executáveis estão no [README do site](website/README.md).
