// Os gráficos de uma análise concluída, os mesmos do núcleo (results/scripts/):
// por operação, por estrutura, consultas topológicas e memória.

import { useState } from 'react'
import CartaoGrafico from './CartaoGrafico.jsx'
import { ESTRUTURAS, OPERACOES, CASOS, CONSULTAS, PARTES_MEMORIA } from '../constantes.js'
import { bytes, numero, unidadeDeTempo, tempoLegivel } from '../formatos.js'

// Lista de medições -> objeto aninhado pelas chaves dadas.
function indexar(lista, chaves) {
  const raiz = {}
  for (const item of lista) {
    let no = raiz
    chaves.slice(0, -1).forEach((c) => {
      no[item[c]] = no[item[c]] || {}
      no = no[item[c]]
    })
    no[item[chaves[chaves.length - 1]]] = item
  }
  return raiz
}

// Funções `valor` e `formatar` de um gráfico de tempo: o eixo usa a unidade
// que melhor serve ao maior valor do gráfico; cada valor escrito (rótulo, dica,
// tabela) usa a sua própria unidade. Devolve [valor, formatar, unidade do eixo].
function tempos(grupos, series, buscar) {
  let maior = 0
  grupos.forEach((g) => series.forEach((s) => {
    const m = buscar(s, g)
    if (m) maior = Math.max(maior, m.media_ns + m.desvio_ns)
  }))
  const unidade = unidadeDeTempo(maior)
  const valor = (s, g) => {
    const m = buscar(s, g)
    if (!m) return null
    return { v: m.media_ns / unidade.divisor, erro: m.desvio_ns / unidade.divisor }
  }
  const formatar = (v) => tempoLegivel(v * unidade.divisor)
  return [valor, formatar, unidade.sufixo]
}

function GraficoDeTempo({ grupos, series, buscar, eixo, ...resto }) {
  const [valor, formatar, unidade] = tempos(grupos, series, buscar)
  return (
    <CartaoGrafico
      grupos={grupos} series={series} valor={valor} formatar={formatar}
      eixo={`${eixo} (${unidade})`} {...resto}
    />
  )
}

function baixarJson(analise) {
  const dados = { malha: analise.malha, ...analise.resultado }
  const blob = new Blob([JSON.stringify(dados, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = analise.malha.nome.replace(/\.obj$/i, '') + '-resultados.json'
  a.click()
  URL.revokeObjectURL(url)
}

export default function Resultados({ analise, aoRecomecar }) {
  const [visao, setVisao] = useState('estruturas')
  const { malha, resultado } = analise
  const par = resultado.parametros
  const crud = indexar(resultado.crud, ['estrutura', 'operacao', 'caso'])
  const topo = indexar(resultado.topologia, ['estrutura', 'consulta'])
  const memoria = indexar(resultado.memoria, ['estrutura'])
  const tamanho = `${numero(malha.vertices)} V; ${numero(malha.arestas)} A; ${numero(malha.faces)} F`

  return (
    <>
      <div className="cartao barra-resultados">
        <p>
          Média de <strong>{par.execucoes}</strong> execuç{par.execucoes === 1 ? 'ão' : 'ões'},
          {' '}com <strong>{numero(par.repeticoes)}</strong> repetições por caso
          {' '}e até <strong>{numero(par.chamadas)}</strong> chamadas por consulta.
          {par.repeticoes < 2000 && ' (Menos que as 2.000 do núcleo, para a malha caber no tempo.)'}
          {' '}As barras de erro mostram o desvio-padrão entre as execuções.
        </p>
        <div className="acoes">
          <button type="button" className="botao-secundario" onClick={() => baixarJson(analise)}>Baixar dados (JSON)</button>
          <button type="button" className="botao" onClick={aoRecomecar}>Analisar outra malha</button>
        </div>
      </div>

      <nav className="sumario" aria-label="Seções dos resultados">
        <a href="#crud">Busca, inserção e remoção</a>
        <a href="#topologia">Consultas topológicas</a>
        <a href="#memoria">Memória</a>
      </nav>

      <section id="crud" className="secao">
        <h2>Busca, inserção e remoção</h2>
        <p className="texto-apoio">
          Tempo médio de uma operação sobre o primitivo de cada estrutura (face ou aresta).
          Melhor caso: o primeiro elemento da tabela; caso médio: elementos de toda a malha;
          pior caso: um elemento que não existe (busca e remoção) ou um novo (inserção).
        </p>
        <div className="alternador" role="group" aria-label="Como agrupar">
          <button type="button" aria-pressed={visao === 'estruturas'} onClick={() => setVisao('estruturas')}>
            Comparar estruturas
          </button>
          <button type="button" aria-pressed={visao === 'casos'} onClick={() => setVisao('casos')}>
            Comparar casos
          </button>
        </div>

        {visao === 'estruturas' ? (
          <div className="pilha">
            {OPERACOES.map((op) => (
              <GraficoDeTempo
                key={op.chave}
                titulo={`${op.nome} - comparação entre estruturas`}
                subtitulo={`${malha.nome} (${tamanho})`}
                eixo="Tempo médio por operação"
                grupos={CASOS} series={ESTRUTURAS}
                buscar={(s, g) => crud[s.chave]?.[op.chave]?.[g.chave]}
              />
            ))}
          </div>
        ) : (
          <>
            <p className="texto-apoio">Cada gráfico tem a sua própria escala.</p>
            <div className="grade-graficos">
              {ESTRUTURAS.map((est) => (
                <GraficoDeTempo
                  key={est.chave}
                  titulo={est.nome}
                  subtitulo={`Primitivo: ${est.primitivo}`}
                  eixo="Tempo médio por operação"
                  grupos={OPERACOES} series={CASOS}
                  buscar={(s, g) => crud[est.chave]?.[g.chave]?.[s.chave]}
                />
              ))}
            </div>
          </>
        )}
      </section>

      <section id="topologia" className="secao">
        <h2>Consultas topológicas</h2>
        <p className="texto-apoio">
          Tempo médio por chamada de cada consulta de vizinhança. As listas de faces varrem a
          malha inteira, Θ(F); a winged-edge e a half-edge seguem ponteiros, O(1) ou O(grau).
        </p>
        <GraficoDeTempo
          titulo="Consultas topológicas - comparação entre estruturas"
          subtitulo={`${malha.nome} (${tamanho})`}
          eixo="Tempo médio por chamada"
          grupos={CONSULTAS} series={ESTRUTURAS}
          buscar={(s, g) => topo[s.chave]?.[g.chave]}
          nota="A Lista de Adjacência guarda só vértices e arestas: não responde às três consultas que envolvem faces."
        />
      </section>

      <section id="memoria" className="secao">
        <h2>Memória</h2>
        <p className="texto-apoio">
          Bytes num modelo compacto, como numa implementação em C: cada coordenada (x, y, z)
          ocupa 24 B e cada referência (índice ou ponteiro), 8 B. Depende só de V, A e F, então
          é calculada, não cronometrada.
        </p>
        <CartaoGrafico
          titulo={`Memória por estrutura - ${malha.nome} (${tamanho})`}
          eixo="Bytes"
          grupos={ESTRUTURAS} series={PARTES_MEMORIA} empilhado
          formatar={bytes}
          valor={(s, g) => ({ v: memoria[g.chave][s.chave] })}
        />
      </section>
    </>
  )
}
