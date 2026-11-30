# Lista de Adjacência - análise de desempenho

Aqui a malha vira um grafo: uma tabela de vértices e, para cada vértice, a lista dos seus vizinhos (os vértices ligados a ele por uma aresta). Cada aresta aparece duas vezes, uma na lista de cada extremo.

- **Ganho:** a vizinhança de um vértice já vem pronta: listá-la custa só $\mathcal{O}(g)$ (o grau do vértice), sem varrer a malha. É a primeira estrutura boa para consultas de adjacência entre vértices e arestas.
- **Limite central:** ela não representa faces. Guarda apenas a conectividade (o grafo) e não sabe quais ciclos de arestas formam as faces da malha.

Toda operação de aresta tem duas etapas: resolver os 2 vértices em índices (buscando na tabela, $\mathcal{O}(V)$) e depois olhar a lista de vizinhos de um deles ($\mathcal{O}(g)$). Custo típico: $\mathcal{O}(V+g)$.

# Legenda

- $V$ - número de vértices na tabela.
- $E$ - número de arestas (únicas).
- $g$ - grau de um vértice (número de vizinhos); $\sum_i g_i = 2E$, então o grau médio é $\bar g = 2E/V$.
- $c$ - custo de uma operação elementar (comparação, leitura ou escrita); constante.
- $T_b,\ T_i,\ T_r$ - custo total de busca, inserção e remoção, na seção do elemento corrente.
- Sobrescritos: $m$ = melhor caso, $p$ = pior caso, $μ$ = caso médio.
- $\mathcal{O}(\cdot)$ - limite assintótico superior; $\Theta(\cdot)$ - limite justo (melhor = pior = médio).

> Estrutura: `vertices` (tabela de coordenadas) + `adjacency`, onde `adjacency[i]` é a lista dos vizinhos de $i$. Como $g \le V-1$, mantemos $g$ explícito só para deixar claro que a consulta de vizinhança é a parte barata.

---

# Arestas

## Busca

Resolve os 2 vértices ($2\cdot\mathcal{O}(V)$) e procura um no vetor de vizinhos do outro ($\mathcal{O}(g)$). Melhor caso: vértices no início da tabela e vizinho logo no começo da lista. Pior: vértices no fim (ou algum ausente) e vizinho no fim ou inexistente. Médio: em torno da metade.

$$
\begin{aligned}T_b^{m} &= c = \mathcal{O}(1) \\T_b^{p} &= c(2V + g) = \mathcal{O}(V + g) \\T_b^{\mu} &= c\left(2\cdot\frac{V+1}{2} + \frac{g+1}{2}\right) = \mathcal{O}(V + g)\end{aligned}
$$

## Inserção

Resolve (ou cria) os 2 vértices ($\mathcal{O}(V)$ cada, com `append` se ausente), verifica duplicata na lista de vizinhos ($\mathcal{O}(g)$) e liga os dois nas duas listas ($\mathcal{O}(1)$). Melhor caso: aresta duplicada detectada de imediato; pior: aresta nova com vértice(s) inédito(s).

$$
\begin{aligned}T_i^{m} &= c = \mathcal{O}(1) \\T_i^{p} &= c(2V + g) + c = \mathcal{O}(V + g) \\T_i^{\mu} &= c\left(2\cdot\frac{V+1}{2} + \frac{g+1}{2}\right) = \mathcal{O}(V + g)\end{aligned}
$$

## Remoção

Resolve os 2 vértices ($\mathcal{O}(V)$) e remove cada um da lista de vizinhos do outro ($\mathcal{O}(g)$ para localizar; a remoção do vetor desloca o restante, também $\mathcal{O}(g)$). Os vértices são preservados (podem ficar isolados). Melhor/pior análogos à busca.

$$
\begin{aligned}T_r^{m} &= c = \mathcal{O}(1) \\T_r^{p} &= c(2V + g) = \mathcal{O}(V + g) \\T_r^{\mu} &= c\left(2\cdot\frac{V+1}{2} + \frac{g+1}{2}\right) = \mathcal{O}(V + g)\end{aligned}
$$

> **Observação empírica.** Como na Lista de Vértices-Faces, comparar coordenadas (arredondar 3 floats e comparar) é bem mais caro que comparar índices inteiros. Por isso a resolução dos vértices ($\mathcal{O}(V)$) pesa mais que a varredura de vizinhos ($\mathcal{O}(g)$), embora seja essa varredura a vantagem da estrutura. Um dicionário reduziria a resolução a $\mathcal{O}(1)$, deixando cada operação de aresta em $\mathcal{O}(g)$.

---

# Vértices

O vértice tem existência própria na tabela, e a vizinhança dele agora é explícita.

## Busca

Busca linear direta na tabela ($\mathcal{O}(V)$); acesso por índice em $\mathcal{O}(1)$. Listar os vizinhos de um vértice (a consulta natural desta estrutura) é apenas $\mathcal{O}(g)$, contra $\Theta(F)$ nas estruturas baseadas em face.

$$
\begin{aligned}T_b^{m} &= c = \mathcal{O}(1) \\T_b^{p} &= cV = \mathcal{O}(V) \\T_b^{\mu} &= c\cdot\frac{V+1}{2} = \mathcal{O}(V)\end{aligned}
$$

## Inserção

Verifica duplicata na tabela ($\mathcal{O}(V)$) e anexa o vértice (com lista de adjacência vazia).

$$
\begin{aligned}T_i^{m} &= c = \mathcal{O}(1) \\T_i^{p} &= cV + c = \mathcal{O}(V) \\T_i^{\mu} &= c\cdot\frac{V+1}{2} + c = \mathcal{O}(V)\end{aligned}
$$

## Remoção

Remover um vértice exige (1) removê-lo da lista de vizinhos de cada um dos seus $g$ vizinhos ($\mathcal{O}(g)$), (2) tirá-lo da tabela e (3) reindexar: como os índices deslocam, é preciso varrer todas as listas de adjacência ($\mathcal{O}(E)$, pois há $2E$ referências) corrigindo os apontadores. Não há caso favorável.

$$
T_r^{m} = T_r^{p} = T_r^{\mu} = c(V + E) = \mathcal{O}(V + E) \;\Rightarrow\; \Theta(V + E)
$$

---

# Faces

> A lista de adjacência não representa faces. Ela guarda apenas a conectividade (o grafo), perdendo tanto a orientação quanto a informação de quais ciclos são faces da malha.

Não é possível buscar/inserir/remover uma face diretamente. Pior: testar se $\{a,b,c\}$ é uma face verificando as 3 arestas ($\mathcal{O}(g)$ cada) só confirma que os três formam um triângulo no grafo, o que não garante que ele limite uma face da malha (um triângulo do grafo pode não ser face). Reconstruir as faces a partir da adjacência é, em geral, ambíguo/inviável.

---

# Consultas topológicas (operações complexas)

A Lista de Adjacência é feita para a vizinhança: os vizinhos de cada vértice já estão pré-computados. Isso torna locais as consultas de vértice e de aresta, em $\mathcal{O}(g)$, contra $\Theta(F)$ das estruturas baseadas em face. O preço é que as consultas de face são impossíveis (a estrutura não representa faces, só a conectividade do grafo).

| Consulta | Custo | Por quê |
|---|---|---|
| Arestas de um vértice (*one-ring*) | $\mathcal{O}(V+g)$ | resolve o vértice; lê sua lista de vizinhos ($\mathcal{O}(g)$) |
| **Adjacência de arestas** - vizinhas de $\{a,b\}$ | $\mathcal{O}(V+g)$ | resolve $a,b$; une viz($a$) $\cup$ viz($b$), tirando a própria |
| **Adjacência de arestas** - $\{a,b\}$ e $\{c,d\}$ são adjacentes? | $\mathcal{O}(V)$ | resolve os 4 índices; testa vértice comum ($\mathcal{O}(1)$) |
| Faces de uma aresta | - | não representável |
| Faces de um vértice | - | não representável |
| Faces adjacentes a uma face | - | não representável |

> A adjacência de arestas (o exemplo em foco) é o ponto forte: com um *handle* de vértice, listar todas as arestas que tocam um extremo é $\mathcal{O}(g)$, porque a vizinhança já está materializada. Enumerar as arestas adjacentes a $\{a,b\}$ é unir as duas listas de vizinhos, $\mathcal{O}(g)$, contra $\Theta(F)$ nas estruturas baseadas em face. A limitação fica do outro lado: para adjacência face↔face é preciso uma estrutura que represente faces, como a winged-edge ou a half-edge.

> **Medição (10 execuções, µs por chamada).** Arestas de um vértice / adjacência de arestas: 25 / 48 µs (casa) → 76 / 151 µs (carro). O tempo cresce com $V$ (a resolução coord→índice $\mathcal{O}(V)$ domina; o giro é $\mathcal{O}(g)$), não com $F$. Como nunca varre faces, é a mais rápida entre as estruturas que resolvem por coordenadas.

---

# Memória

Armazenam-se $V$ coordenadas + $2E$ referências inteiras (cada aresta duas vezes). Para a casa ($V=10$, $E=24$): 10 coordenadas + 48 referências. Não há custo de faces (nem o benefício delas). O ganho maior é conceitual: a vizinhança fica pré-computada, o que torna as consultas de topologia locais, em $\mathcal{O}(g)$.

---

# Resumo

| Elemento | Operação | Melhor | Pior | Médio |
|----------|----------|--------|------|-------|
| Aresta | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}g)$ | $\mathcal{O}(V{+}g)$ |
| Aresta | Inserção | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}g)$ | $\mathcal{O}(V{+}g)$ |
| Aresta | Remoção | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}g)$ | $\mathcal{O}(V{+}g)$ |
| Vértice | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(V)$ | $\mathcal{O}(V)$ |
| Vértice | Inserção | $\mathcal{O}(1)$ | $\mathcal{O}(V)$ | $\mathcal{O}(V)$ |
| Vértice | Remoção | $\mathcal{O}(V{+}E)$ | $\mathcal{O}(V{+}E)$ | $\mathcal{O}(V{+}E)$ |
| Vizinhança | de 1 vértice | $\mathcal{O}(1)$ | $\mathcal{O}(g)$ | $\mathcal{O}(g)$ |
| Face | qualquer | - | - | - |

> **Face:** não representável; a lista de adjacência guarda apenas a conectividade do grafo.

---

# Teoria × prática

Os tempos abaixo são a média das 10 execuções do benchmark, em µs. Como o modelo teórico só fixa a forma do crescimento, a menos de uma constante $c$ desconhecida, a comparação é feita pela proporção em relação ao pior caso (o que elimina $c$): o pior caso vale $1{,}00$ e o modelo linear prevê médio/pior $=(n{+}1)/2n$ e melhor/pior $\approx 1/n$, com $n=V=10$ (a resolução dos vértices na tabela domina; a varredura de vizinhos, $\mathcal{O}(g)$, é barata).

| Operação | Caso | Classe | Medido (µs) | Prop. medida | Prop. teórica |
|----------|------|--------|------------:|-------------:|-------------:|
| Busca | Melhor | $\mathcal{O}(1)$ | 5,9 | 0,25 | 0,10 |
| Busca | Médio | $\mathcal{O}(V{+}g)$ | 16,5 | 0,71 | 0,55 |
| Busca | Pior | $\mathcal{O}(V{+}g)$ | 23,2 | 1,00 | 1,00 |
| Inserção | Melhor | $\mathcal{O}(1)$ | 6,2 | 0,21 | 0,10 |
| Inserção | Médio | $\mathcal{O}(V{+}g)$ | 15,3 | 0,52 | 0,55 |
| Inserção | Pior | $\mathcal{O}(V{+}g)$ | 29,6 | 1,00 | 1,00 |
| Remoção | Melhor | $\mathcal{O}(1)$ | 6,4 | 0,27 | 0,10 |
| Remoção | Médio | $\mathcal{O}(V{+}g)$ | 15,8 | 0,65 | 0,55 |
| Remoção | Pior | $\mathcal{O}(V{+}g)$ | 24,2 | 1,00 | 1,00 |

A proporção médio/pior medida (~0,52–0,71) fica em torno da teórica, $0{,}55$, com dispersão maior por causa da malha pequena ($V=10$) e do peso variável do grau $g$. A melhor/pior medida (~0,21–0,27) passa da teórica, $1/n \approx 0{,}10$: além do overhead fixo, o melhor caso faz as 2 resoluções de vértice, que não têm como ser evitadas e que o $\mathcal{O}(1)$ assintótico ignora.
