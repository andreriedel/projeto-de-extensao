# Lista de Vértices-Faces - análise de desempenho

Agora há duas listas: uma tabela de vértices (cada coordenada guardada uma única vez) e uma lista de faces em que cada face guarda apenas os 3 índices dos seus vértices na tabela.

- **Ganho sobre a Lista de Faces:** acaba a repetição de coordenadas, e o vértice passa a ter identidade própria (um índice).
- **Ainda falta:** informação de vizinhança. Perguntas do tipo "quais faces tocam esta aresta/vértice?" continuam exigindo varrer a lista de faces.

Toda operação de face tem duas etapas: primeiro resolver cada coordenada para o seu índice (buscando na tabela de vértices, $\mathcal{O}(V)$), depois procurar na lista de faces ($\mathcal{O}(F)$). Por isso o custo típico é $\mathcal{O}(V+F)$. Mantemos $V$ e $F$ separados para deixar claro onde o custo nasce (numa malha triangular fechada vale $F \approx 2V$, então as duas parcelas são da mesma ordem).

# Legenda

- $V$ - número de vértices na tabela.
- $F$ - número de faces armazenadas.
- $g$ - grau de um vértice (nº de arestas/faces incidentes); $k$ - nº de arestas de uma face ($k=3$ em malha triangular).
- $c$ - custo de uma operação elementar (comparação, leitura ou escrita); constante.
- $T_b,\ T_i,\ T_r$ - custo total de busca, inserção e remoção, na seção do elemento corrente.
- Sobrescritos: $m$ = melhor caso, $p$ = pior caso, $μ$ = caso médio.
- $\mathcal{O}(\cdot)$ - limite assintótico superior; $\Theta(\cdot)$ - limite justo (melhor = pior = médio).

---

# Faces

## Busca

Resolve os 3 vértices na tabela ($3\cdot\mathcal{O}(V)$) e compara o conjunto de índices contra as $F$ faces ($\mathcal{O}(F)$). No melhor caso os vértices estão no início da tabela e a face é a primeira. No pior caso os vértices estão no fim (ou algum ausente) e a face é a última ou inexistente. No caso médio, resolução e varredura giram em torno da metade.

$$
\begin{aligned}T_b^{m} &= c = \mathcal{O}(1) \\T_b^{p} &= c(3V + F) = \mathcal{O}(V + F) \\T_b^{\mu} &= c\left(3\cdot\frac{V+1}{2} + \frac{F+1}{2}\right) = \mathcal{O}(V + F)\end{aligned}
$$

## Inserção

Resolve (ou cria) os 3 vértices (cada um: busca linear $\mathcal{O}(V)$ e, se ausente, um `append`), verifica duplicata varrendo as faces ($\mathcal{O}(F)$) e anexa. O melhor caso é a duplicata detectada de imediato; o pior é uma face nova com vértice(s) inédito(s), varrendo tabela e faces por inteiro.

$$
\begin{aligned}T_i^{m} &= c = \mathcal{O}(1) \\T_i^{p} &= c(3V + F) + c = \mathcal{O}(V + F) \\T_i^{\mu} &= c\left(3\cdot\frac{V+1}{2} + \frac{F+1}{2}\right) = \mathcal{O}(V + F)\end{aligned}
$$

## Remoção

Resolve os 3 vértices ($\mathcal{O}(V)$), localiza a face ($\mathcal{O}(F)$) e a exclui por troca com o último elemento ($\mathcal{O}(1)$). Os vértices são preservados (podem virar órfãos): removê-los da tabela exigiria reindexar todas as faces, e o primitivo desta operação é a face. Melhor caso: vértices e face logo no início; pior: no fim ou inexistentes.

$$
\begin{aligned}T_r^{m} &= c = \mathcal{O}(1) \\T_r^{p} &= c(3V + F) + c = \mathcal{O}(V + F) \\T_r^{\mu} &= c\left(3\cdot\frac{V+1}{2} + \frac{F+1}{2}\right) = \mathcal{O}(V + F)\end{aligned}
$$

> **Observação empírica.** Como comparar coordenadas (arredondar 3 floats e formar uma tupla) é bem mais caro que comparar índices inteiros, na prática a etapa de resolução dos vértices ($\mathcal{O}(V)$) costuma pesar mais que a varredura de faces ($\mathcal{O}(F)$), ainda que ambas sejam lineares. Isso sugere acelerar a resolução com um dicionário coordenada→índice ($\mathcal{O}(1)$ amortizado), o que reduziria as operações de face a $\mathcal{O}(F)$.

---

# Arestas

> Operações conceituais: a estrutura opera sobre faces. As arestas continuam implícitas (pares de índices de vértice dentro de cada face) e sem índice próprio, exatamente como na Lista de Faces.

## Busca

Localizar uma aresta equivale a varrer as faces: melhor caso na primeira, pior na última ou ausente, médio em torno da metade. A consulta de adjacência ("quais faces compartilham esta aresta?") não pode parar na primeira ocorrência, porque precisa achar também a segunda face; isso força $\Theta(F)$.

$$
\begin{aligned}T_b^{m} &= c = \mathcal{O}(1) \\T_b^{p} &= cF = \mathcal{O}(F) \\T_b^{\mu} &= c\cdot\frac{F+1}{2} = \mathcal{O}(F)\end{aligned}
$$

## Inserção

A aresta surge junto da face; o custo é o da inserção de face.

$$
\begin{aligned}T_i^{m} &= c = \mathcal{O}(1) \\T_i^{p} &= c(3V + F) + c = \mathcal{O}(V + F) \\T_i^{\mu} &= \mathcal{O}(V + F)\end{aligned}
$$

## Remoção

Remover uma aresta exige alterar todas as faces que a contêm; sem índice, é obrigatório inspecionar as $F$ faces, sem parada antecipada. Melhor, pior e médio coincidem.

$$
T_r^{m} = T_r^{p} = T_r^{\mu} = cF = \mathcal{O}(F) \;\Rightarrow\; \Theta(F)
$$

---

# Vértices

> Diferente da Lista de Faces, aqui o vértice tem existência própria na tabela, o que muda a análise a seu favor.

## Busca

Testar existência ou obter o índice de um vértice é uma busca linear direta na tabela ($\mathcal{O}(V)$), sem varrer faces. E o acesso às coordenadas por índice é $\mathcal{O}(1)$ (indexação de array), algo que nem existia na Lista de Faces.

$$
\begin{aligned}T_b^{m} &= c = \mathcal{O}(1) \\T_b^{p} &= cV = \mathcal{O}(V) \\T_b^{\mu} &= c\cdot\frac{V+1}{2} = \mathcal{O}(V)\end{aligned}
$$

## Inserção

Inserir um vértice único: verifica duplicata na tabela ($\mathcal{O}(V)$) e anexa. Melhor caso: duplicata na 1ª posição; pior: vértice novo (varre a tabela toda e anexa).

$$
\begin{aligned}T_i^{m} &= c = \mathcal{O}(1) \\T_i^{p} &= cV + c = \mathcal{O}(V) \\T_i^{\mu} &= c\cdot\frac{V+1}{2} + c = \mathcal{O}(V)\end{aligned}
$$

## Remoção

Remover um vértice é a operação mais cara da estrutura: é preciso (1) achar e remover todas as faces incidentes (varrer as $F$ faces) e (2) remover o vértice da tabela e reindexar os índices das faces sobreviventes que apontam para posições deslocadas, outra varredura de $F$ faces. Não há caso favorável.

$$
T_r^{m} = T_r^{p} = T_r^{\mu} = c(V + F) = \mathcal{O}(V + F) \;\Rightarrow\; \Theta(V + F)
$$

---

# Consultas topológicas (operações complexas)

> Faces de uma aresta, faces/arestas de um vértice, faces vizinhas de uma face e adjacência de arestas. Elas estão no programa (opção 7 do menu, "Consultas topológicas") e foram medidas pelo benchmark de topologia.

Em relação à Lista de Faces, ganha-se identidade de vértice (a tabela) e comparação por índice inteiro, que é barata; mas não há índice reverso (nem vértice→faces, nem aresta→faces). Assim, cada consulta resolve os vértices envolvidos ($\mathcal{O}(V)$) e depois varre as faces ($\Theta(F)$): a mesma classe da Lista de Faces, com constante menor. As adjacências continuam não locais.

| Consulta | Custo | Por quê |
|---|---|---|
| Faces de uma aresta | $\mathcal{O}(V+F)$ | resolve os 2 vértices; varre faces, confirma as 2 |
| Faces de um vértice (*star*) | $\mathcal{O}(V+F)$ | resolve o vértice; varre as faces |
| Arestas de um vértice | $\mathcal{O}(V+F)$ | idem; coleta as arestas das faces incidentes |
| Faces adjacentes a uma face | $\mathcal{O}(V+F)$ | localiza a face; para cada aresta, acha a outra |
| **Adjacência de arestas** (vizinhas de uma aresta) | $\mathcal{O}(V+F)$ | resolve os extremos; varre para enumerar |

> Nenhuma consulta é local: falta o índice reverso que as estruturas com vizinhança explícita oferecem. O teste booleano "duas faces dadas compartilham a aresta $\{a,b\}$?" é $\mathcal{O}(1)$ por índice, mas depende de já ter as duas faces em mãos.

> **Medição (10 execuções, µs por chamada).** Guardar vértices únicos e comparar por índices inteiros deixa as consultas ~3–4× mais rápidas que na lista sem tabela de vértices: casa ~28–118 µs, carro ~120–555 µs. O custo continua $\Theta(F)$ e cresce com a malha.

---

# Memória

O principal ganho desta estrutura sobre a Lista de Faces é acabar com a repetição de coordenadas: cada vértice é guardado uma vez só na tabela, e as faces guardam apenas 3 índices inteiros. Armazenam-se $V$ coordenadas + $3F$ índices, contra $3F$ cópias de coordenadas na Lista de Faces. Para a casa ($V=10$, $F=16$): 10 coordenadas contra 48, cerca de $4{,}8\times$ menos coordenadas.

---

# Resumo

| Elemento | Operação | Melhor | Pior | Médio |
|----------|----------|--------|------|-------|
| Face | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}F)$ | $\mathcal{O}(V{+}F)$ |
| Face | Inserção | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}F)$ | $\mathcal{O}(V{+}F)$ |
| Face | Remoção | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}F)$ | $\mathcal{O}(V{+}F)$ |
| Aresta | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ |
| Aresta | Inserção | $\mathcal{O}(1)$ | $\mathcal{O}(V{+}F)$ | $\mathcal{O}(V{+}F)$ |
| Aresta | Remoção | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ |
| Vértice | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(V)$ | $\mathcal{O}(V)$ |
| Vértice | Inserção | $\mathcal{O}(1)$ | $\mathcal{O}(V)$ | $\mathcal{O}(V)$ |
| Vértice | Remoção | $\mathcal{O}(V{+}F)$ | $\mathcal{O}(V{+}F)$ | $\mathcal{O}(V{+}F)$ |

---

# Teoria × prática

Os tempos abaixo são a média das 10 execuções do benchmark, em µs. Como o modelo teórico só fixa a forma do crescimento, a menos de uma constante $c$ desconhecida, a comparação é feita pela proporção em relação ao pior caso (o que elimina $c$): o pior caso vale $1{,}00$ e o modelo linear prevê médio/pior $=(n{+}1)/2n$ e melhor/pior $\approx 1/n$, com $n=V=10$ (a resolução linear dos vértices na tabela domina o custo, porque comparar coordenadas é caro).

| Operação | Caso | Classe | Medido (µs) | Prop. medida | Prop. teórica |
|----------|------|--------|------------:|-------------:|-------------:|
| Busca | Melhor | $\mathcal{O}(1)$ | 11,9 | 0,30 | 0,10 |
| Busca | Médio | $\mathcal{O}(V{+}F)$ | 24,6 | 0,62 | 0,55 |
| Busca | Pior | $\mathcal{O}(V{+}F)$ | 40,0 | 1,00 | 1,00 |
| Inserção | Melhor | $\mathcal{O}(1)$ | 10,9 | 0,24 | 0,10 |
| Inserção | Médio | $\mathcal{O}(V{+}F)$ | 24,3 | 0,53 | 0,55 |
| Inserção | Pior | $\mathcal{O}(V{+}F)$ | 46,0 | 1,00 | 1,00 |
| Remoção | Melhor | $\mathcal{O}(1)$ | 12,0 | 0,30 | 0,10 |
| Remoção | Médio | $\mathcal{O}(V{+}F)$ | 25,2 | 0,64 | 0,55 |
| Remoção | Pior | $\mathcal{O}(V{+}F)$ | 39,5 | 1,00 | 1,00 |

A proporção médio/pior medida (~0,53–0,64) acompanha a teórica, $0{,}55$, o que confirma o regime linear. Já a melhor/pior medida (~0,24–0,30) fica bem acima da teórica, $1/n \approx 0{,}10$: além do overhead fixo por chamada, o melhor caso ainda faz as 3 resoluções de vértice, que não têm como ser evitadas. É um trabalho que o $\mathcal{O}(1)$ assintótico ignora e que pesa muito numa malha pequena.
