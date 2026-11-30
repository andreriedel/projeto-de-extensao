# Análise de memória por estrutura de dados

## O que está sendo medido

Quanta memória cada estrutura precisa para guardar a mesma malha.

Atenção: o número não é a RAM que o programa usa ao rodar. Ele sai de uma fórmula, não de um cronômetro: contamos quantas peças de dado cada estrutura armazena e multiplicamos por um tamanho fixo. Fazemos assim porque medir os bytes reais em Python engana (a linguagem compartilha inteiros pequenos e põe um "overhead" em cada objeto, que nada tem a ver com a estrutura).

Contamos só dois tipos de dado:

| Dado guardado | O que é | Tamanho adotado |
|---|---|---:|
| **coordenada** | um ponto $(x, y, z)$ do vértice | **24 bytes** (3 números) |
| **referência** | um número inteiro que aponta para outro elemento (índice de vértice, aresta, face...) | **8 bytes** |

$$\text{bytes\_total} = \text{coordenadas} \times 24 + \text{referências} \times 8$$

Como o resultado depende só do tamanho da malha ($V$ vértices, $E$ arestas, $F$ faces), há um único valor por estrutura, sem repetições nem casos melhor/pior.

---

## Um exemplo (linha do `car.obj`)

O carro tem $V=80$, $E=210$, $F=140$. Veja a Lista de Faces no CSV:

```
face_list,80,210,140,420,0,0,10080,0,10080
```

Lê-se assim: ela guarda 420 coordenadas e 0 referências. As 420 vêm de $3 \times F = 3 \times 140$, porque cada face repete as coordenadas dos seus 3 vértices. Logo:

$$\text{bytes} = 420 \times 24 + 0 \times 8 = 10\,080 \text{ bytes}$$

Compare com a Lista de Vértices-Faces (`...,80,420,0,1920,3360,5280`): ela guarda cada vértice uma vez só (80 coordenadas) e usa 420 referências (3 índices por face) → $80 \times 24 + 420 \times 8 = 5\,280$ bytes. É metade da Lista de Faces, porque não repete coordenadas.

---

## Quanto cada estrutura conta

| Estrutura | Coordenadas | Referências | Por quê |
|---|---|---|---|
| **Lista de Faces** | $3F$ | $0$ | as coordenadas dos 3 vértices de cada face (repetidas) |
| **Vértices-Faces** | $V$ | $3F$ | vértices únicos + 3 índices por face |
| **Adjacência** | $V$ | $2E$ | vértices + vizinhos (cada aresta contada 2×) |
| **Winged-edge** | $V$ | $V + 8E + F$ | 8 ponteiros por aresta + incidências |
| **Half-edge** | $V$ | $V + 10E + F$ | $2E$ meias-arestas × 5 ponteiros + incidências |

> Na implementação em Python, a winged-edge e a half-edge guardam ainda uma cache de incidência por vértice (~$2E$ referências) para facilitar o CRUD. Ela fica fora do `bytes_total` e é registrada à parte, na coluna `referencias_cache`.

---

## As colunas do CSV

Uma linha por estrutura. Usando `winged_edge,80,210,140,80,1900,420,1920,15200,17120`:

| Coluna | Valor no exemplo | Significado |
|---|--:|---|
| `estrutura` | winged_edge | qual estrutura |
| `vertices`, `arestas`, `faces` | 80, 210, 140 | tamanho da malha ($V$, $E$, $F$) |
| `coordenadas` | 80 | nº de pontos $(x,y,z)$ guardados |
| `referencias` | 1900 | nº de índices/ponteiros guardados |
| `referencias_cache` | 420 | referências extras da cache (fora do total) |
| `bytes_coord` | 1920 | `coordenadas × 24` |
| `bytes_ref` | 15200 | `referencias × 8` |
| `bytes_total` | 17120 | `bytes_coord + bytes_ref` - o total do modelo |

---

## O que os números mostram

| Estrutura | Casa (10 V, 24 E, 16 F) | Carro (80 V, 210 E, 140 F) |
|---|--:|--:|
| Lista de Faces | 1.152 B | 10.080 B |
| Vértices-Faces | 624 B | 5.280 B |
| Adjacência | 624 B | 5.280 B |
| Winged-edge | 1.984 B | 17.120 B |
| Half-edge | 2.368 B | 20.480 B |

- A Lista de Faces desperdiça memória repetindo coordenadas.
- A Lista de Vértices-Faces e a de Adjacência são as mais econômicas.
- A Winged-edge e a Half-edge são as mais pesadas: gastam quase tudo em referências, que é o preço de responder rápido às consultas de vizinhança.
- Tudo cresce de forma linear: o carro, cerca de 9× maior que a casa, usa cerca de 9× a memória.

---

## Os gráficos `memoria_house` e `memoria_car`

Há um gráfico por malha (`memoria_house.png` para a casa, `memoria_car.png` para o carro). Os dois têm a mesma forma e só os valores mudam, porque o carro é uma malha maior. Não se lê um contra o outro: cada um mostra as 5 estruturas para aquela malha.

Como ler:

- Cada barra é uma estrutura (as 5, no eixo horizontal).
- A altura da barra é o total de bytes daquela estrutura (o número escrito em cima é o `bytes_total`). O eixo vertical está em bytes.
- Cada barra é dividida em duas cores (barra empilhada), mostrando de onde vêm esses bytes:
  - verde = geometria (as coordenadas dos vértices) = `bytes_coord`;
  - laranja = conectividade (as referências/ponteiros) = `bytes_ref`.
  - A soma das duas partes dá a altura total.

O que dá para ver de cara:

- A barra da Lista de Faces é toda verde: ela só guarda coordenadas (e as repete), sem nenhuma conectividade.
- As barras da Lista de Vértices-Faces e da de Adjacência são as mais baixas, com uma faixa verde fina (poucos vértices únicos) e um pedaço laranja.
- As barras da Winged-edge e da Half-edge são as mais altas e quase todas laranja: quase toda a memória delas vai para os ponteiros.

Comparando os dois arquivos, a casa vai só até ~2.400 B e o carro até ~20.000 B (cerca de 9× mais), mas o desenho das barras é o mesmo. Isso confirma que a proporção entre geometria e conectividade de cada estrutura não depende do tamanho da malha.

> Há ainda um terceiro gráfico, `results/imgs/memoria_escala.png`, que põe a casa e o carro lado a lado em cada estrutura, para mostrar o crescimento de cerca de 9×.

---

## Como reproduzir

```bash
cd results
python bench_memoria.py       # gera <obj>/memoria.csv
cd scripts
python grafico_memoria.py     # gera os gráficos
```

Ou tudo de uma vez: `python rodar_testes.py` (na raiz do núcleo). O código do cálculo está em [`results/bench_memoria.py`](bench_memoria.py).
