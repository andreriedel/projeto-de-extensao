# Winged-edge (aresta alada) - análise de desempenho

A primeira estrutura que guarda vizinhança explícita. A informação se concentra na aresta: cada aresta guarda 8 ponteiros, que são seus 2 vértices, suas 2 faces (esquerda e direita) e as 4 arestas vizinhas nessas faces (as "asas").

- **Ganho:** com esses ponteiros, as consultas de vizinhança viram caminhadas locais (seguir ponteiros), e não varreduras. Ex.: as 2 faces de uma aresta em $\mathcal{O}(1)$; as arestas/faces ao redor de um vértice em $\mathcal{O}(g)$.
- **Preço:** mais memória (8 ponteiros por aresta) e mutações mais delicadas: ao inserir ou remover, é preciso religar as asas das arestas vizinhas.

O primitivo das operações é a aresta. Na prática, como resolvemos coordenadas por busca linear ($\mathcal{O}(V)$), esse passo costuma dominar o tempo; as caminhadas por ponteiros ($\mathcal{O}(g)$) são baratas.

# Legenda

- $V$ - número de vértices na tabela.
- $E$ - número de arestas (únicas) na tabela de arestas.
- $F$ - número de faces na tabela de faces.
- $g$ - grau de um vértice (nº de arestas incidentes); $\sum_i g_i = 2E$, logo o grau médio é $\bar g = 2E/V$.
- $k$ - grau de uma face (nº de arestas da fronteira); em malha triangular $k=3$ (constante).
- $c$ - custo de uma operação elementar (comparação, leitura ou escrita); constante.
- $T_b,\ T_i,\ T_r$ - custo total de busca, inserção e remoção, na seção do elemento corrente.
- Sobrescritos: $m$ = melhor caso, $p$ = pior caso, $μ$ = caso médio.
- $\mathcal{O}(\cdot)$ - limite assintótico superior; $\Theta(\cdot)$ - limite justo (melhor = pior = médio).

> **As três tabelas.** `vertices[i]` = (coordenadas, uma aresta incidente); `edges[j]` = os 8 ponteiros (`ini`, `fim`, `esq`, `dir` e as 4 asas `pre_esq`/`suc_esq`/`pre_dir`/`suc_dir`); `faces[f]` = uma aresta da fronteira.

> **Grau médio.** Numa malha triangular fechada, o grau médio é $\bar g = 2E/V \approx 6$, praticamente constante. Por isso, na prática, os termos $\mathcal{O}(g)$ e $\mathcal{O}(k=3)$ se comportam como $\mathcal{O}(1)$, e quem domina o tempo é a resolução dos vértices, $\mathcal{O}(V)$.

---

# Arestas

É o primitivo da estrutura. Cada aresta guarda, além dos 2 vértices e das 2 faces, as 4 asas (predecessora/sucessora em cada face), o que torna as consultas de vizinhança locais.

## Busca

Resolve os 2 vértices ($2\cdot\mathcal{O}(V)$) e, a partir da aresta incidente de um extremo, gira em torno do vértice seguindo as asas até encontrar a aresta cujo outro extremo é o segundo vértice, em $\mathcal{O}(g)$. Melhor caso: vértices no início da tabela e aresta achada de imediato. Pior: vértices no fim (ou algum ausente) e giro completo. Médio: em torno da metade.

$$
\begin{aligned}
T_b^{m} &= c = \mathcal{O}(1) \\
T_b^{p} &= c(2V + g) = \mathcal{O}(V + g) \\
T_b^{\mu} &= c\left(2\cdot\tfrac{V+1}{2} + \tfrac{g+1}{2}\right) = \mathcal{O}(V + g)
\end{aligned}
$$

> Com um *handle* direto (o índice da aresta já conhecido), a busca é $\mathcal{O}(1)$, e é assim que os algoritmos internos consultam a estrutura.

## Inserção

Resolve (ou cria) os 2 vértices ($\mathcal{O}(V)$), anexa o registro da aresta e religa as asas: para manter a invariante (cada aresta na fronteira de suas duas faces), atualiza os ponteiros predecessor/sucessor das arestas vizinhas nas duas faces afetadas, com $\mathcal{O}(g)$ operações locais. Melhor caso: aresta duplicada detectada no giro; pior: aresta nova com vértice(s) inédito(s).

$$
\begin{aligned}
T_i^{m} &= c = \mathcal{O}(1) \\
T_i^{p} &= c(2V + g) + c = \mathcal{O}(V + g) \\
T_i^{\mu} &= c\left(2\cdot\tfrac{V+1}{2} + \tfrac{g+1}{2}\right) = \mathcal{O}(V + g)
\end{aligned}
$$

> **Ressalva de coerência topológica.** Inserir uma aresta *isolada* não é bem definido na winged-edge: a invariante exige que toda aresta separe duas faces. A inserção coerente acontece pelos operadores de Euler (por exemplo, dividir uma face em duas), que criam a aresta junto com as faces resultantes. O custo $\mathcal{O}(V+g)$ acima já conta o religamento local dessas asas; a parte $\mathcal{O}(V)$ é a resolução dos vértices, que domina na prática.

## Remoção

Resolve a aresta ($\mathcal{O}(V+g)$) e a retira dos dois ciclos de face, reconectando as 4 asas vizinhas ($\mathcal{O}(g)$). O registro fica marcado como removido na tabela ($\mathcal{O}(1)$), sem deslocar as outras arestas, e os poucos ponteiros que apontavam para ele (as asas das vizinhas e a aresta de referência das faces e dos vértices) são religados ($\mathcal{O}(g)$). Vértices e faces são preservados. Melhor e pior casos são análogos aos da busca.

$$
\begin{aligned}
T_r^{m} &= c = \mathcal{O}(1) \\
T_r^{p} &= c(2V + g) = \mathcal{O}(V + g) \\
T_r^{\mu} &= c\left(2\cdot\tfrac{V+1}{2} + \tfrac{g+1}{2}\right) = \mathcal{O}(V + g)
\end{aligned}
$$

> Remover uma aresta funde suas duas faces (ou abre um buraco); a operação coerente é o operador de Euler inverso ao da inserção. O religamento continua local, $\mathcal{O}(g)$.

---

# Consultas topológicas (a vantagem da estrutura)

A winged-edge existe para isto: dado um *handle*, as adjacências saem em tempo local, sem varrer tabelas. A Lista de Adjacência responde à vizinhança de vértice, mas não à de face; a winged-edge cobre as quatro perguntas clássicas.

| Consulta (com *handle*) | Custo | Como |
|---|---|---|
| As 2 faces de uma aresta | $\mathcal{O}(1)$ | ler `esq`/`dir` |
| As $k$ arestas/vértices de uma face | $\mathcal{O}(k)$ | seguir asas pela fronteira |
| As 3 faces adjacentes a um triângulo | $\mathcal{O}(k)=\mathcal{O}(1)$ | `dir`/`esq` de cada aresta |
| Arestas incidentes a um vértice | $\mathcal{O}(g)$ | girar pelas asas em torno do vértice |
| Faces incidentes a um vértice | $\mathcal{O}(g)$ | idem, coletando `esq`/`dir` |
| **Adjacência de arestas** - as 4 vizinhas nas 2 faces | $\mathcal{O}(1)$ | ler as asas `pre_esq`/`suc_esq`/`pre_dir`/`suc_dir` |
| **Adjacência de arestas** - todas as que tocam um extremo | $\mathcal{O}(g)$ | girar as asas em torno de cada extremo |
| Duas arestas são adjacentes? | $\mathcal{O}(1)$ | comparar os extremos `ini`/`fim` |

Numa estrutura sem vizinhança explícita, essas consultas custariam $\mathcal{O}(E)$ ou $\mathcal{O}(F)$ (uma varredura). A adjacência de arestas, aqui, é imediata: as 4 asas são, por definição, as arestas vizinhas dentro de cada face. A Lista de Adjacência dá o mesmo *one-ring* de vértice em $\mathcal{O}(g)$, mas só a winged-edge acrescenta a isso a adjacência de faces.

> **Medição (10 execuções, µs por chamada).** Com *handle de índice*, as consultas levam poucos microssegundos e quase não crescem com a malha: faces de um vértice 10/4, arestas de um vértice 3/2, faces vizinhas 5/1 µs (casa/carro), coerente com $\mathcal{O}(g)/\mathcal{O}(1)$. Por *coordenadas*, elas pagam a resolução $\mathcal{O}(V)$ (faces de uma aresta 47/144). Como esse custo fica constante enquanto o de uma lista de faces cresce com $F$, a vantagem em faces vizinhas de uma face vai de ~96× (casa) a ~1800× (carro).

---

# Vértices

O vértice tem existência própria (coordenadas + aresta incidente).

## Busca

Busca linear na tabela ($\mathcal{O}(V)$); acesso por índice em $\mathcal{O}(1)$. A vizinhança (arestas/faces incidentes) sai em $\mathcal{O}(g)$ pelo giro das asas.

$$
\begin{aligned}
T_b^{m} &= c = \mathcal{O}(1) \\
T_b^{p} &= cV = \mathcal{O}(V) \\
T_b^{\mu} &= c\cdot\tfrac{V+1}{2} = \mathcal{O}(V)
\end{aligned}
$$

## Inserção

Verifica duplicata na tabela ($\mathcal{O}(V)$) e anexa o vértice (com aresta incidente `None`, até ele participar de alguma aresta).

$$
\begin{aligned}
T_i^{m} &= c = \mathcal{O}(1) \\
T_i^{p} &= cV + c = \mathcal{O}(V) \\
T_i^{\mu} &= c\cdot\tfrac{V+1}{2} + c = \mathcal{O}(V)
\end{aligned}
$$

## Remoção

Remover um vértice exige (1) remover suas $g$ arestas incidentes (cada uma religando asas, $\mathcal{O}(g)$) e (2) tirá-lo da tabela e reindexar todas as referências a índices deslocados, que são os campos `ini`/`fim` das $E$ arestas ($\mathcal{O}(E)$). Não há caso favorável.

$$
T_r^{m} = T_r^{p} = T_r^{\mu} = c(V + E) = \mathcal{O}(V + E) \;\Rightarrow\; \Theta(V + E)
$$

---

# Faces

A face tem existência própria (uma aresta incidente da fronteira). Diferente do que acontece na Lista de Adjacência, aqui a face é representável e navegável.

## Busca

Localizar uma face por *handle* e enumerar sua fronteira é $\mathcal{O}(k)$. Localizá-la pelo conjunto de vértices exige resolver os $k$ vértices ($\mathcal{O}(V)$) e varrer a tabela de faces confirmando a fronteira ($\mathcal{O}(F\cdot k)$, com $k$ constante em malha triangular). Melhor caso: primeira face; pior: última ou ausente.

$$
\begin{aligned}
T_b^{m} &= c = \mathcal{O}(1) \\
T_b^{p} &= c(V + F) = \mathcal{O}(V + F) \\
T_b^{\mu} &= c\left(\tfrac{V+1}{2} + \tfrac{F+1}{2}\right) = \mathcal{O}(V + F)
\end{aligned}
$$

## Inserção / Remoção

Inserir uma face é o operador de Euler que cria suas $k$ arestas (ou reaproveita as existentes) e religa as asas ao longo da nova fronteira: $\mathcal{O}(k)$ local, além de resolver/criar os vértices ($\mathcal{O}(V)$). Remover é o inverso ($\mathcal{O}(k)$ local + $\mathcal{O}(V+k)$ de resolução), com saída do registro por troca com o último ($\mathcal{O}(1)$).

$$
\begin{aligned}
T_{i}^{p} = T_{r}^{p} &= c(V + k) = \mathcal{O}(V + k) \\
&\xrightarrow{\;k=3\;} \mathcal{O}(V)
\end{aligned}
$$

---

# Memória

Armazenam-se $V$ coordenadas + $V$ ponteiros de aresta incidente, a tabela de arestas com 8 ponteiros por aresta ($8E$) e $F$ ponteiros de aresta incidente. O total é $\approx V + 8E + F$ referências além das coordenadas. Para a casa ($V=10$, $E=24$, $F=16$): 10 coordenadas + 10 + 192 + 16 = 218 referências. É uma estrutura pesada em memória; esse é o preço da adjacência explícita, que ela devolve na forma de consultas topológicas locais.

---

# Resumo

| Elemento | Operação | Melhor | Pior | Médio |
|----------|----------|--------|------|-------|
| Aresta | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}g)$ | $\mathcal{O}(V{+}g)$ |
| Aresta | Inserção | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}g)$ | $\mathcal{O}(V{+}g)$ |
| Aresta | Remoção | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}g)$ | $\mathcal{O}(V{+}g)$ |
| Face | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}F)$ | $\mathcal{O}(V{+}F)$ |
| Face | Inserção/Remoção | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}k)$ | $\mathcal{O}(V{+}k)$ |
| Vértice | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(V)$ | $\mathcal{O}(V)$ |
| Vértice | Inserção | $\mathcal{O}(1)$ | $\mathcal{O}(V)$ | $\mathcal{O}(V)$ |
| Vértice | Remoção | $\mathcal{O}(V{+}E)$ | $\mathcal{O}(V{+}E)$ | $\mathcal{O}(V{+}E)$ |
| Adjacência | face↔face, vértice↔* | $\mathcal{O}(1)$ | $\mathcal{O}(g)$ | $\mathcal{O}(g)$ |

> **Diferença para a Lista de Adjacência:** a winged-edge representa faces e responde à adjacência face↔face em $\mathcal{O}(1)$, ao custo de $8E$ ponteiros e de mutações que precisam religar asas.

---

# Teoria × prática

Os tempos abaixo são a média das 10 execuções do benchmark, em µs. Como o modelo teórico só fixa a forma do crescimento, a menos de uma constante $c$ desconhecida, a comparação é feita pela proporção em relação ao pior caso (o que elimina $c$): o pior caso vale $1{,}00$ e o modelo linear prevê médio/pior $=(n{+}1)/2n$ e melhor/pior $\approx 1/n$, com $n=V=10$ (a resolução coordenada→índice na tabela domina; o teste local nas arestas incidentes, $\mathcal{O}(g)$, é barato).

| Operação | Caso | Classe | Medido (µs) | Prop. medida | Prop. teórica |
|----------|------|--------|------------:|-------------:|-------------:|
| Busca | Melhor | $\mathcal{O}(1)$ | 11,8 | 0,25 | 0,10 |
| Busca | Médio | $\mathcal{O}(V{+}g)$ | 33,2 | 0,71 | 0,55 |
| Busca | Pior | $\mathcal{O}(V{+}g)$ | 46,7 | 1,00 | 1,00 |
| Inserção | Melhor | $\mathcal{O}(1)$ | 14,5 | 0,26 | 0,10 |
| Inserção | Médio | $\mathcal{O}(V{+}g)$ | 33,7 | 0,61 | 0,55 |
| Inserção | Pior | $\mathcal{O}(V{+}g)$ | 55,4 | 1,00 | 1,00 |
| Remoção | Melhor | $\mathcal{O}(1)$ | 14,1 | 0,36 | 0,10 |
| Remoção | Médio | $\mathcal{O}(V{+}g)$ | 34,4 | 0,87 | 1,00 |
| Remoção | Pior | $\mathcal{O}(V{+}g)$ | 39,6 | 1,00 | 1,00 |

A proporção médio/pior medida (~0,61–0,87) fica em torno da teórica, $0{,}55$, com dispersão grande por causa da malha pequena ($V=10$) e do peso variável do grau $g$: o pior caso de inserção cria vértices inéditos, o que empurra a sua razão para baixo, enquanto a busca e a remoção, sobre vértices já existentes, ficam mais altas. A melhor/pior medida (~0,25–0,36) passa da teórica, $1/n \approx 0{,}10$: além do overhead fixo por chamada, o melhor caso faz as 2 resoluções de vértice, que não têm como ser evitadas e que o $\mathcal{O}(1)$ assintótico ignora. No carro ($V=80$), com mais margem de escala, as razões se aproximam do modelo: médio/pior ≈ 0,44–0,54 e melhor/pior ≈ 0,04–0,05, esta última bem mais perto de $1/n = 0{,}0125$.

> **Comparação com a Lista de Adjacência.** Como previsto, o CRUD de aresta tem a mesma classe, $\mathcal{O}(V+g)$, e tempos da mesma ordem: a winged-edge não é mais rápida para inserir ou remover arestas. A vantagem dela está nas consultas topológicas (face↔face em $\mathcal{O}(1)$, *one-ring* pelas asas), que a Lista de Adjacência nem oferece.
