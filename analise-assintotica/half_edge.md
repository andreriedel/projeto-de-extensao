# Half-edge (meia-aresta) - análise de desempenho

Uma evolução da winged-edge que elimina a ambiguidade "esquerda/direita". Cada aresta é dividida em duas meias-arestas gêmeas, orientadas em sentidos opostos; cada meia-aresta pertence a uma única face e guarda poucos ponteiros: `origin` (de onde parte), `twin` (a gêmea, na face vizinha), `next` (a próxima na mesma face) e `face` (mais `prev`, opcional).

- **Ganho:** percorrer uma face é sempre seguir `next`, e ir para a face vizinha é sempre `twin`, sem testar orientação. As consultas de vizinhança custam $\mathcal{O}(1)$ (face vizinha) ou $\mathcal{O}(g)$ (giro ao redor do vértice).
- **Preço:** guarda $H = 2E$ meias-arestas (o dobro do número de arestas).

O primitivo das operações é a face (identificada pelo seu conjunto de vértices). Como nas outras estruturas, resolver coordenadas por busca linear ($\mathcal{O}(V)$) é o passo que domina o tempo.

# Legenda

- $V$ - número de vértices na tabela.
- $E$ - número de arestas (únicas) da malha.
- $H$ - número de meias-arestas; em malha 2-variedade fechada $H = 2E$.
- $F$ - número de faces na tabela de faces.
- $g$ - grau de um vértice (nº de arestas incidentes); $\sum_i g_i = 2E$, logo $\bar g = 2E/V$.
- $k$ - grau de uma face (nº de meias-arestas da fronteira); em malha triangular $k=3$.
- $c$ - custo de uma operação elementar (comparação, leitura ou escrita); constante.
- $T_b,\ T_i,\ T_r$ - custo total de busca, inserção e remoção, na seção do elemento corrente.
- Sobrescritos: $m$ = melhor caso, $p$ = pior caso, $μ$ = caso médio.
- $\mathcal{O}(\cdot)$ - limite assintótico superior; $\Theta(\cdot)$ - limite justo (melhor = pior = médio).

> **As tabelas (DCEL).** `vertices[i]` = (coordenadas, uma meia-aresta que parte dele); `half_edges[h]` = (`origin`, `twin`, `next`, `face` e, opcional, `prev`): 4 a 5 ponteiros por meia-aresta, contra os 8 da winged-edge; `faces[f]` = uma meia-aresta da fronteira.

> **Grau médio.** Como na winged-edge, o grau médio $\bar g \approx 6$ e $k=3$ são praticamente constantes em malha fechada; então $\mathcal{O}(g)$ e $\mathcal{O}(k)$ agem como $\mathcal{O}(1)$, e quem domina é a resolução, $\mathcal{O}(V)$.

---

# Faces

É o primitivo natural. Uma face é o ciclo de meias-arestas ligado por `next`.

## Busca

Por *handle* (índice da face ou de uma meia-aresta da fronteira), enumerar a face é seguir `next` até fechar o ciclo: $\mathcal{O}(k)$. Pelo conjunto de vértices, resolve os $k$ vértices ($\mathcal{O}(V)$) e varre a tabela de faces confirmando a fronteira ($\mathcal{O}(F\cdot k)$, $k$ constante). Melhor caso: primeira face; pior: última ou ausente; médio: metade.

$$
\begin{aligned}
T_b^{m} &= c = \mathcal{O}(1) \\
T_b^{p} &= c(V + F) = \mathcal{O}(V + F) \\
T_b^{\mu} &= c\left(\tfrac{V+1}{2} + \tfrac{F+1}{2}\right) = \mathcal{O}(V + F)
\end{aligned}
$$

## Inserção

Resolve (ou cria) os $k$ vértices ($\mathcal{O}(V)$), cria as $k$ meias-arestas da face, liga o ciclo por `next` e aponta `face` ($\mathcal{O}(k)$). O passo delicado é emparelhar os gêmeos (`twin`): cada nova meia-aresta procura a oposta (com `origin`/destino trocados). Sem dicionário, isso é uma varredura das meias-arestas existentes, $\mathcal{O}(H)$ por gêmeo e $\mathcal{O}(H\cdot k)$ no total. Melhor caso: face duplicada detectada cedo; pior: face nova varrendo tudo.

$$
\begin{aligned}
T_i^{m} &= c = \mathcal{O}(1) \\
T_i^{p} &= c(V + H) = \mathcal{O}(V + H) \\
T_i^{\mu} &= c\left(\tfrac{V+1}{2} + \tfrac{H+1}{2}\right) = \mathcal{O}(V + H)
\end{aligned}
$$

> **Com um índice (aresta→meia-aresta)**, o emparelhamento de gêmeos cai a $\mathcal{O}(1)$ amortizado, deixando a inserção em $\mathcal{O}(V + k)$. Um dicionário eliminaria a varredura; mantemos a busca linear (sem dicionário) para usar o mesmo método em toda a análise.

## Remoção

Resolve a face ($\mathcal{O}(V+F)$ ou $\mathcal{O}(k)$ por *handle*), desfaz o ciclo de suas $k$ meias-arestas e ajusta os `twin` das gêmeas (para `null`/face externa), um trabalho local de $\mathcal{O}(k)$. Os registros ficam marcados como removidos na tabela ($\mathcal{O}(1)$ cada), sem deslocar os demais, e os poucos ponteiros que os referenciavam são ajustados.

$$
\begin{aligned}
T_r^{m} &= c = \mathcal{O}(1) \\
T_r^{p} &= c(V + F) = \mathcal{O}(V + F) \\
T_r^{\mu} &= c\left(\tfrac{V+1}{2} + \tfrac{F+1}{2}\right) = \mathcal{O}(V + F)
\end{aligned}
$$

---

# Consultas topológicas (a vantagem da estrutura)

Como cada meia-aresta aponta "para a frente" e pertence a uma só face, as adjacências saem por caminhadas de ponteiros sem testes de orientação, de um jeito mais limpo que na winged-edge.

| Consulta (com *handle*) | Custo | Como |
|---|---|---|
| Face vizinha por uma aresta | $\mathcal{O}(1)$ | `he.twin.face` |
| As $k$ meias-arestas/vértices de uma face | $\mathcal{O}(k)$ | seguir `he.next` até fechar |
| Destino de uma meia-aresta | $\mathcal{O}(1)$ | `he.next.origin` |
| Meias-arestas que **saem** de um vértice | $\mathcal{O}(g)$ | girar `he = he.twin.next` |
| Faces ao redor de um vértice (*one-ring*) | $\mathcal{O}(g)$ | idem, coletando `he.face` |
| **Adjacência de arestas** - as vizinhas na face | $\mathcal{O}(1)$ | `he.next`/`he.prev` (e as da gêmea via `twin`) |
| **Adjacência de arestas** - todas as que tocam um extremo | $\mathcal{O}(g)$ | girar `twin.next` em cada extremo |
| Duas arestas são adjacentes? | $\mathcal{O}(1)$ | comparar `origin`/destino |

O movimento básico é o giro em torno do vértice, `he.twin.next`, que percorre o *one-ring* sem varredura. A adjacência de arestas sai por `next`/`prev` (mesma face) ou pelo giro (todas as que tocam um extremo), e a face vizinha sai por `twin.face`. Tudo é local, sem os testes de esquerda/direita da winged-edge.

> **Medição (10 execuções, µs por chamada).** Como na winged-edge, por *handle* as consultas são $\mathcal{O}(g)/\mathcal{O}(1)$ e quase não crescem com a malha (faces de um vértice 7/2, faces vizinhas 2/1 µs, casa/carro); por *coordenadas*, pagam $\mathcal{O}(V)$ (faces de uma aresta 50/138). Nas faces vizinhas de uma face, ela é ~200× (casa) a ~1750× (carro) mais rápida que uma lista de faces. A vantagem cresce porque o seu custo fica constante e o da lista de faces sobe com $F$.

---

# Meias-arestas / Arestas

## Busca

Localizar a meia-aresta $u\to w$: resolve os 2 vértices ($\mathcal{O}(V)$) e gira em torno de $u$ por `twin.next` até achar a de destino $w$, em $\mathcal{O}(g)$.

$$
\begin{aligned}
T_b^{m} &= c = \mathcal{O}(1) \\
T_b^{p} &= c(2V + g) = \mathcal{O}(V + g) \\
T_b^{\mu} &= c\left(2\cdot\tfrac{V+1}{2} + \tfrac{g+1}{2}\right) = \mathcal{O}(V + g)
\end{aligned}
$$

## Inserção / Remoção

Meias-arestas não existem soltas: nascem e morrem com a face (um par de gêmeos é criado ou retirado ao inserir ou remover a fronteira). O custo é o das operações de face; o religamento por `twin`/`next` é local, $\mathcal{O}(k)$.

$$
T_i \sim T_i^{\text{face}} = \mathcal{O}(V + H), \qquad
T_r \sim T_r^{\text{face}} = \mathcal{O}(V + F)
$$

---

# Vértices

## Busca

Busca linear na tabela ($\mathcal{O}(V)$); acesso por índice $\mathcal{O}(1)$. O *one-ring* (arestas/faces incidentes) sai em $\mathcal{O}(g)$ pelo giro `twin.next`.

$$
\begin{aligned}
T_b^{m} &= c = \mathcal{O}(1) \\
T_b^{p} &= cV = \mathcal{O}(V) \\
T_b^{\mu} &= c\cdot\tfrac{V+1}{2} = \mathcal{O}(V)
\end{aligned}
$$

## Inserção

Verifica duplicata na tabela ($\mathcal{O}(V)$) e anexa o vértice (com meia-aresta de saída `None` até ele participar de alguma face).

$$
\begin{aligned}
T_i^{m} &= c = \mathcal{O}(1) \\
T_i^{p} &= cV + c = \mathcal{O}(V) \\
T_i^{\mu} &= c\cdot\tfrac{V+1}{2} + c = \mathcal{O}(V)
\end{aligned}
$$

## Remoção

Remover um vértice exige (1) remover as faces do seu *one-ring* ($g$ faces, religando gêmeos, $\mathcal{O}(g\cdot k)$) e (2) tirá-lo da tabela e reindexar o campo `origin` das $H$ meias-arestas ($\mathcal{O}(H)$). Não há caso favorável.

$$
T_r^{m} = T_r^{p} = T_r^{\mu} = c(V + H) = \mathcal{O}(V + H) \;\Rightarrow\; \Theta(V + H)
$$

---

# Memória

Armazenam-se $V$ coordenadas + $V$ ponteiros de saída, a tabela de meias-arestas com $H=2E$ registros de 4–5 ponteiros cada ($4H$ a $5H$) e $F$ ponteiros. O total é $\approx V + 5\cdot 2E + F$. Para a casa ($V=10$, $E=24$, $F=16$): 10 coordenadas + 10 + $5\cdot 48$ + 16 = 276 referências na versão com `prev` (sem `prev`, $\approx 228$). É comparável à winged-edge: tem mais registros ($2E$ meias-arestas contra $E$ arestas), porém menos ponteiros por registro, e não tem a ambiguidade esquerda/direita.

---

# Resumo

| Elemento | Operação | Melhor | Pior | Médio |
|----------|----------|--------|------|-------|
| Face | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}F)$ | $\mathcal{O}(V{+}F)$ |
| Face | Inserção | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}H)$ | $\mathcal{O}(V{+}H)$ |
| Face | Remoção | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}F)$ | $\mathcal{O}(V{+}F)$ |
| Meia-aresta | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}g)$ | $\mathcal{O}(V{+}g)$ |
| Meia-aresta | Inser./Remoç. | - | $\mathcal{O}(V{+}H)$ | $\mathcal{O}(V{+}H)$ |
| Vértice | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(V)$ | $\mathcal{O}(V)$ |
| Vértice | Inserção | $\mathcal{O}(1)$ | $\mathcal{O}(V)$ | $\mathcal{O}(V)$ |
| Vértice | Remoção | $\mathcal{O}(V{+}H)$ | $\mathcal{O}(V{+}H)$ | $\mathcal{O}(V{+}H)$ |
| Adjacência | `twin.face`, *one-ring* | $\mathcal{O}(1)$ | $\mathcal{O}(g)$ | $\mathcal{O}(g)$ |

> **Half-edge × Winged-edge:** a classe assintótica é a mesma em quase tudo, mas a half-edge troca os 8 ponteiros ambíguos por meias-arestas orientadas "para a frente": a travessia é sempre por `next` e o vizinho é sempre por `twin`, sem testar esquerda/direita. O emparelhamento de gêmeos na inserção ($\mathcal{O}(H)$ sem índice) é onde a busca linear mais pesa.

---

# Teoria × prática

Os tempos abaixo são a média das 10 execuções do benchmark, em µs. Como o modelo teórico só fixa a forma do crescimento, a menos de uma constante $c$ desconhecida, a comparação é feita pela proporção em relação ao pior caso (o que elimina $c$): o pior caso vale $1{,}00$ e o modelo linear prevê médio/pior $=(n{+}1)/2n$ e melhor/pior $\approx 1/n$, com $n=V=10$ (a resolução coordenada→índice e a varredura das faces dominam).

| Operação | Caso | Classe | Medido (µs) | Prop. medida | Prop. teórica |
|----------|------|--------|------------:|-------------:|-------------:|
| Busca | Melhor | $\mathcal{O}(1)$ | 24,7 | 0,20 | 0,10 |
| Busca | Médio | $\mathcal{O}(V{+}F)$ | 70,6 | 0,57 | 0,55 |
| Busca | Pior | $\mathcal{O}(V{+}F)$ | 123,4 | 1,00 | 1,00 |
| Inserção | Melhor | $\mathcal{O}(1)$ | 27,9 | 0,16 | 0,10 |
| Inserção | Médio | $\mathcal{O}(V{+}F)$ | 75,1 | 0,43 | 0,55 |
| Inserção | Pior | $\mathcal{O}(V{+}F)$ | 173,2 | 1,00 | 1,00 |
| Remoção | Melhor | $\mathcal{O}(1)$ | 31,9 | 0,29 | 0,10 |
| Remoção | Médio | $\mathcal{O}(V{+}F)$ | 73,8 | 0,67 | 1,00 |
| Remoção | Pior | $\mathcal{O}(V{+}F)$ | 110,6 | 1,00 | 1,00 |

A proporção médio/pior medida (~0,43–0,67) acompanha a teórica, $0{,}55$, o que confirma o regime linear. A melhor/pior (~0,16–0,29) fica acima de $1/n \approx 0{,}10$ por causa do overhead fixo, somado às 3 resoluções de vértice que o melhor caso não tem como evitar. No carro ($V=80$), as razões se aproximam mais do modelo: médio/pior ≈ 0,47–0,52 e melhor/pior ≈ 0,03–0,04 (perto de $1/n = 0{,}0125$).

> **Nota sobre o termo $\mathcal{O}(H)$ da inserção.** O benchmark não exercita o emparelhamento de gêmeos: o pior caso de inserção cria uma face de vértices inéditos (desconectada), sem gêmeos a emparelhar, e o caso médio insere faces já existentes (rejeitadas por duplicata após a varredura $\mathcal{O}(F)$). Por isso a inserção medida escala como $\mathcal{O}(V+F)$, igual à busca. O custo $\mathcal{O}(H)$ só apareceria ao costurar uma face nova a uma malha existente (com gêmeos a parear), cenário que fica fora do benchmark.

> **Comparação com a Lista de Vértices-Faces.** O CRUD de face tem a mesma classe, $\mathcal{O}(V+F)$, e tempos da mesma ordem: a half-edge não acelera as operações de face. A vantagem dela está na consulta topológica (face↔face em $\mathcal{O}(1)$ por `twin.face`, *one-ring* em $\mathcal{O}(g)$ por `twin.next`), que as estruturas mais simples não oferecem. Em relação à winged-edge, ela entrega a mesma capacidade topológica com uma travessia mais simples (sempre `next`/`twin`, sem testar esquerda/direita).
