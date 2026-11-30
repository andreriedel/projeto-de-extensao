# Lista de Faces - análise de desempenho

A representação mais simples de uma malha: uma lista em que cada face guarda diretamente as coordenadas dos seus 3 vértices. Não há tabela de vértices nem de arestas, só a lista de faces.

- **Vantagem:** é fácil de entender e de montar.
- **Preço:** as coordenadas de um vértice compartilhado ficam repetidas em cada face que o usa, e a estrutura não guarda nenhuma informação de vizinhança. Como não existe índice de nada, quase toda operação precisa percorrer a lista inteira; daí o custo $\mathcal{O}(F)$, que cresce na proporção do número de faces.

> **Como ler esta análise.** Cada operação é medida em três cenários: **melhor caso** (o alvo aparece logo), **pior caso** (o alvo é o último ou não existe) e **caso médio**. Na notação, $\mathcal{O}(F)$ quer dizer "o tempo cresce na proporção de $F$"; $\Theta(F)$ quer dizer que os três cenários são $\mathcal{O}(F)$ (não há atalho possível).

# Legenda

- $F$ - número de faces armazenadas.
- $g$ - grau de um vértice (nº de arestas/faces incidentes); $k$ - nº de arestas de uma face ($k=3$ em malha triangular).
- $c$ - custo de uma operação elementar (comparação, leitura ou escrita); constante.
- $n$ - número de inserções consecutivas (usado no custo amortizado).
- $T_b,\ T_i,\ T_r$ - custo total de busca, inserção e remoção, na seção do elemento corrente.
- Sobrescritos: $m$ = melhor caso, $p$ = pior caso, $μ$ = caso médio.
- $\mathcal{O}(\cdot)$ - limite assintótico superior; $\Theta(\cdot)$ - limite justo (melhor = pior = médio).

---

# Faces

## Busca

No melhor caso, a face procurada é a primeira examinada e a varredura para imediatamente. No pior caso, ela é a última ou está ausente, exigindo percorrer todas as $F$ entradas. No caso médio, supondo presença e posição uniforme, encontra-se após aproximadamente metade da lista.

$$
\begin{aligned}T_b^{m} &= c = \mathcal{O}(1) \\T_b^{p} &= cF = \mathcal{O}(F) \\T_b^{\mu} &= c\cdot\frac{F+1}{2} = \mathcal{O}(F)\end{aligned}
$$

## Inserção

A inserção rejeita faces duplicadas, e para isso executa uma busca antes de anexar. O custo é, portanto, dominado por essa busca linear, e não pelo `append` em si. No melhor caso a duplicata aparece já na primeira face e a busca para de imediato. No pior caso a face é nova (ou duplica a última), obrigando a varrer todas as $F$ faces antes de anexar. No caso médio, para a carga típica de inserir faces novas, a busca percorre em torno de metade da lista.

$$
\begin{aligned}T_i^{m} &= c = \mathcal{O}(1) \\T_i^{p} &= cF + c = \mathcal{O}(F) \\T_i^{\mu} &= c\cdot\frac{F+1}{2} + c = \mathcal{O}(F)\end{aligned}
$$

## Remoção

A remoção é uma busca seguida de uma exclusão por troca com o último elemento (custo constante). Logo, o comportamento acompanha o da busca: ótimo se a face é achada de imediato, linear se é a última ou inexistente.

$$
\begin{aligned}T_r^{m} &= c + c = \mathcal{O}(1) \\T_r^{p} &= cF + c = \mathcal{O}(F) \\T_r^{\mu} &= c\cdot\frac{F+1}{2} + c = \mathcal{O}(F)\end{aligned}
$$

---

# Arestas

> As operações abaixo são análises conceituais: a Lista de Faces opera, na prática, apenas sobre faces (a interface só oferece busca/inserção/remoção de face). Arestas e vértices não têm existência própria nesta estrutura, então o que se analisa aqui é o custo de tratá-los a partir das faces.

## Busca

Arestas são implícitas (pares de vértices de uma face). Localizar uma aresta equivale a varrer as faces: melhor caso na primeira face, pior caso na última ou ausente, médio em torno da metade. Já a consulta de adjacência típica ("quais faces compartilham esta aresta?") não pode parar na primeira ocorrência, porque precisa achar também a segunda face; isso força $\Theta(F)$.

$$
\begin{aligned}T_b^{m} &= c = \mathcal{O}(1) \\T_b^{p} &= cF = \mathcal{O}(F) \\T_b^{\mu} &= c\cdot\frac{F+1}{2} = \mathcal{O}(F)\end{aligned}
$$

## Inserção

Não há contabilidade de arestas: a aresta surge junto da face. O custo é, portanto, o mesmo da inserção de face, inclusive a busca de duplicata que a domina.

$$
\begin{aligned}T_i^{m} &= c = \mathcal{O}(1) \\T_i^{p} &= cF + c = \mathcal{O}(F) \\T_i^{\mu} &= c\cdot\frac{F+1}{2} + c = \mathcal{O}(F)\end{aligned}
$$

## Remoção

Remover uma aresta exige modificar todas as faces que a contêm. Como não há índice, é preciso inspecionar as $F$ faces sem parada antecipada: não existe caso favorável. Melhor, pior e médio coincidem.

$$
\begin{aligned}T_r^{m} = T_r^{p} = T_r^{\mu} = cF = \mathcal{O}(F) \;\Rightarrow\; \Theta(F)\end{aligned}
$$

---

# Vértices

## Busca

Um vértice pode estar em várias faces. Para localizar uma ocorrência (ou testar existência), varre-se a lista: melhor caso na primeira face, pior na última ou ausente, médio em torno da metade. Listar todas as ocorrências, porém, é $\Theta(F)$.

$$
\begin{aligned}T_b^{m} &= c = \mathcal{O}(1) \\T_b^{p} &= cF = \mathcal{O}(F) \\T_b^{\mu} &= c\cdot\frac{F+1}{2} = \mathcal{O}(F)\end{aligned}
$$

## Inserção

O vértice não tem existência independente; ele entra no modelo apenas como parte de uma face anexada. Custo idêntico ao da inserção de face, dominado pela busca de duplicata.

$$
\begin{aligned}T_i^{m} &= c = \mathcal{O}(1) \\T_i^{p} &= cF + c = \mathcal{O}(F) \\T_i^{\mu} &= c\cdot\frac{F+1}{2} + c = \mathcal{O}(F)\end{aligned}
$$

## Remoção

Remover um vértice obriga a localizar e tratar todas as faces que o utilizam, e, pela redundância, atualizar cada cópia. Sem índice, todas as $F$ faces devem ser inspecionadas; não há caso favorável. (O mesmo $\Theta(F)$ vale para "mover" um vértice, pela necessidade de reescrever todas as cópias.)

$$
\begin{aligned}T_r^{m} = T_r^{p} = T_r^{\mu} = cF = \mathcal{O}(F) \;\Rightarrow\; \Theta(F)\end{aligned}
$$

---

# Consultas topológicas (operações complexas)

> As perguntas de adjacência que uma estrutura de malha deve responder: faces de uma aresta, faces/arestas de um vértice, faces vizinhas de uma face e adjacência de arestas. Na Lista de Faces, elas estão no programa (opção 7 do menu, "Consultas topológicas") e foram medidas pelo benchmark de topologia.

A Lista de Faces não guarda vizinhança nem identidade de vértice (as coordenadas se repetem e não há tabela de vértices ou de arestas). Por isso toda consulta cai numa varredura completa das $F$ faces, comparando coordenadas (o que é caro), e as adjacências não podem parar na primeira ocorrência (é preciso achar as duas faces, ou todas as incidências). Todas custam, portanto, $\Theta(F)$: é o pior desempenho entre as cinco estruturas, porque nenhuma consulta é local.

| Consulta | Custo | Por quê |
|---|---|---|
| Faces de uma aresta | $\Theta(F)$ | varre as faces; confirma as 2 que contêm a aresta |
| Faces de um vértice (*star*) | $\Theta(F)$ | varre as faces; testa os 3 vértices de cada |
| Arestas de um vértice | $\Theta(F)$ | varre; coleta as 2 arestas em cada face incidente |
| Faces adjacentes a uma face | $\Theta(F)$ | localiza a face e, para cada aresta, acha a outra face |
| **Adjacência de arestas** (vizinhas de uma aresta) | $\Theta(F)$ | varre para enumerar as arestas que tocam um extremo |

> O teste booleano "duas arestas dadas compartilham um vértice?" é $\mathcal{O}(1)$ (comparação direta de coordenadas), mas enumerar as arestas adjacentes ou qualquer relação face↔aresta exige a varredura $\Theta(F)$.

> **Medição (10 execuções, µs por chamada).** Os tempos confirmam o $\Theta(F)$ com comparação de coordenadas cara: na casa ($F=16$) as consultas custam ~200–500 µs; no carro ($F=140$), ~900–2230 µs. Elas crescem com a malha. É a estrutura mais lenta em todas as consultas: na pergunta das faces vizinhas de uma face, uma estrutura com vizinhança explícita chega a ser ~100× (casa) a ~1800× (carro) mais rápida. Os valores absolutos de um microbenchmark oscilam entre execuções; o que se mantém é a ordem de grandeza.

---

# Resumo

| Elemento | Operação | Melhor | Pior | Médio |
|----------|----------|--------|------|-------|
| Face | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ |
| Face | Inserção | $\mathcal{O}(1)$ | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ |
| Face | Remoção | $\mathcal{O}(1)$ | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ |
| Aresta | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ |
| Aresta | Inserção | $\mathcal{O}(1)$ | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ |
| Aresta | Remoção | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ |
| Vértice | Busca | $\mathcal{O}(1)$ | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ |
| Vértice | Inserção | $\mathcal{O}(1)$ | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ |
| Vértice | Remoção | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ | $\mathcal{O}(F)$ |

---

# Teoria × prática

Os tempos abaixo são a média das 10 execuções do benchmark, em µs. Como o modelo teórico só fixa a forma do crescimento, a menos de uma constante $c$ desconhecida, a comparação é feita pela proporção em relação ao pior caso (o que elimina $c$): o pior caso vale $1{,}00$ e o modelo linear prevê médio/pior $=(n{+}1)/2n$ e melhor/pior $\approx 1/n$, com $n=F=16$ (a varredura das faces domina o custo).

| Operação | Caso | Classe | Medido (µs) | Prop. medida | Prop. teórica |
|----------|------|--------|------------:|-------------:|-------------:|
| Busca | Melhor | $\mathcal{O}(1)$ | 9,7 | 0,12 | 0,06 |
| Busca | Médio | $\mathcal{O}(F)$ | 45,4 | 0,57 | 0,53 |
| Busca | Pior | $\mathcal{O}(F)$ | 80,1 | 1,00 | 1,00 |
| Inserção | Melhor | $\mathcal{O}(1)$ | 9,5 | 0,12 | 0,06 |
| Inserção | Médio | $\mathcal{O}(F)$ | 49,3 | 0,62 | 0,53 |
| Inserção | Pior | $\mathcal{O}(F)$ | 79,6 | 1,00 | 1,00 |
| Remoção | Melhor | $\mathcal{O}(1)$ | 9,7 | 0,13 | 0,06 |
| Remoção | Médio | $\mathcal{O}(F)$ | 44,3 | 0,57 | 0,53 |
| Remoção | Pior | $\mathcal{O}(F)$ | 77,0 | 1,00 | 1,00 |

A proporção médio/pior medida (~0,57–0,62) acompanha de perto a teórica, $0{,}53$, o que confirma o regime linear. Já a melhor/pior medida (~0,12) fica acima do teórico $1/n \approx 0{,}06$: o caso $\mathcal{O}(1)$ ainda paga um custo fixo por chamada (overhead do cronômetro e construção da chave de consulta) que a análise assintótica ignora e que pesa mais quanto menor a malha.
