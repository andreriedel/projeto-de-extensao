// Gráfico de barras em SVG, em escala linear.
//
// - agrupado: em cada grupo, uma barra por série (com barra de erro opcional);
// - empilhado: uma barra por grupo, com as séries como segmentos.
//
// `valor(serie, grupo)` devolve { v, erro } já na unidade do eixo, ou null
// quando a combinação não existe (fica um espaço vazio no lugar da barra).
// `formatar(v)` devolve o texto completo do valor, com a unidade ("5,88 µs").
// Passar o ponteiro (ou o foco do teclado) sobre uma barra mostra a dica.
//
// Malhas reais dão diferenças de 10 000× ou mais entre estruturas (501 ms ×
// 6 µs): na escala linear a barra pequena teria fração de pixel. Por isso uma
// barra não nula tem altura mínima e cada valor vem escrito sobre a barra
// (na vertical, se não couber na horizontal).

import { useLayoutEffect, useRef, useState } from 'react'
import { marcaDeEixo } from '../formatos.js'

const ALTURA_PLOT = 212     // altura da área das barras (px)
const MARGEM = { topo: 22, direita: 8, base: 46, esquerda: 48 }
const BARRA_MAX = 24        // espessura máxima de uma barra (px)
const BARRA_MIN = 2         // altura mínima de uma barra não nula (px)
const VAO = 2               // espaço entre barras/segmentos que se tocam
const RAIO = 4              // arredondamento da ponta da barra
const PX_POR_CARACTERE = 6.4  // largura estimada de um caractere a 11px
const ALTURA_TEXTO = 13     // espaço que um rótulo vertical ocupa na horizontal
const FAIXA_MIN = 100       // largura mínima de um grupo; abaixo disso o gráfico rola

function useLargura() {
  const ref = useRef(null)
  const [largura, setLargura] = useState(640)
  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return undefined
    setLargura(el.clientWidth)
    const observador = new ResizeObserver(([e]) => setLargura(e.contentRect.width))
    observador.observe(el)
    return () => observador.disconnect()
  }, [])
  return [ref, largura]
}

// Marcas "redondas" do eixo y (passos de 1, 2, 2,5 ou 5 × 10^k).
function marcasDoEixo(maximo, quantas = 5) {
  if (!(maximo > 0)) return [0, 1]
  const bruto = maximo / quantas
  const potencia = 10 ** Math.floor(Math.log10(bruto))
  let passo = 10 * potencia
  for (const m of [1, 2, 2.5, 5]) {
    if (m * potencia >= bruto) {
      passo = m * potencia
      break
    }
  }
  const n = Math.ceil(maximo / passo - 1e-9)
  const marcas = []
  for (let i = 0; i <= n; i++) marcas.push(i * passo)
  return marcas
}

// Retângulo com a ponta de cima arredondada e a base reta.
function caminhoBarra(x, y, l, a, arredondar) {
  const r = arredondar ? Math.min(RAIO, l / 2, a) : 0
  return `M${x},${y + a}V${y + r}Q${x},${y} ${x + r},${y}H${x + l - r}Q${x + l},${y} ${x + l},${y + r}V${y + a}Z`
}

export default function GraficoBarras({
  grupos, series, valor, empilhado = false, formatar, rotulos = true, descricao,
}) {
  const [ref, larguraVisivel] = useLargura()
  const [foco, setFoco] = useState(null)

  // Em telas estreitas os rótulos dos grupos se sobreporiam: o gráfico fica
  // com uma largura mínima e rola na horizontal dentro do cartão.
  const largura = Math.max(larguraVisivel, MARGEM.esquerda + MARGEM.direita + grupos.length * FAIXA_MIN)
  const larguraPlot = largura - MARGEM.esquerda - MARGEM.direita
  const faixa = larguraPlot / grupos.length

  // Maior valor (com o erro) e maior rótulo, para a escala e o espaçamento.
  let maximo = 0
  let maiorRotulo = 0
  grupos.forEach((g) => {
    let total = 0
    series.forEach((s) => {
      const d = valor(s, g)
      if (!d) return
      total += d.v
      maximo = Math.max(maximo, d.v + (d.erro || 0))
      maiorRotulo = Math.max(maiorRotulo, formatar(d.v).length)
    })
    if (empilhado) {
      maximo = Math.max(maximo, total)
      maiorRotulo = Math.max(maiorRotulo, formatar(total).length)
    }
  })
  const larguraRotulo = maiorRotulo * PX_POR_CARACTERE

  // Espessura e espaçamento das barras, e como escrever os valores:
  // na horizontal se couberem, na vertical se não, ou só na dica/tabela.
  const n = empilhado ? 1 : series.length
  const l = empilhado
    ? Math.min(BARRA_MAX, faixa * 0.6)
    : Math.max(2, Math.min(BARRA_MAX, (faixa * 0.8 - VAO * (n - 1)) / n))
  let passo = l + VAO
  let modoRotulo = 'nenhum'
  if (rotulos) {
    const passoHorizontal = Math.max(l + VAO, larguraRotulo + 4)
    if (passoHorizontal * (n - 1) + Math.max(l, larguraRotulo) <= faixa * 0.94) {
      passo = passoHorizontal
      modoRotulo = 'horizontal'
    } else if (Math.max(l + VAO, ALTURA_TEXTO) * (n - 1) + l <= faixa * 0.94) {
      passo = Math.max(l + VAO, ALTURA_TEXTO)
      modoRotulo = 'vertical'
    }
  }

  // Rótulos verticais precisam de espaço acima da barra mais alta.
  const margemTopo = modoRotulo === 'vertical' ? Math.max(MARGEM.topo, larguraRotulo + 10) : MARGEM.topo
  const altura = margemTopo + ALTURA_PLOT + MARGEM.base
  const base = margemTopo + ALTURA_PLOT
  const marcas = marcasDoEixo(maximo)
  const topo = marcas[marcas.length - 1]
  const y = (v) => base - (v / topo) * ALTURA_PLOT

  // Posição de cada barra/segmento.
  const barras = []
  const totais = []
  if (empilhado) {
    grupos.forEach((g, gi) => {
      const x = MARGEM.esquerda + gi * faixa + (faixa - l) / 2
      const partes = []
      series.forEach((s) => {
        const d = valor(s, g)
        if (d && d.v > 0) partes.push({ s, d })
      })
      let acumulado = 0
      partes.forEach(({ s, d }, i) => {
        const ehTopo = i === partes.length - 1
        const yTopo = y(acumulado + d.v)
        const yBase = y(acumulado)
        const vao = ehTopo ? 0 : VAO
        barras.push({
          x, l, yTopo: yTopo + vao, altura: Math.max(0, yBase - yTopo - vao), arredondar: ehTopo,
          serie: s, grupo: g, d, alvo: { x: x - 8, l: l + 16, y: yTopo, a: yBase - yTopo },
        })
        acumulado += d.v
      })
      totais.push({ x: x + l / 2, y: y(acumulado), texto: formatar(acumulado) })
    })
  } else {
    grupos.forEach((g, gi) => {
      const inicio = MARGEM.esquerda + gi * faixa + (faixa - (passo * (n - 1) + l)) / 2
      series.forEach((s, si) => {
        const d = valor(s, g)
        if (!d) return
        const x = inicio + si * passo
        // Barra não nula nunca some: no mínimo BARRA_MIN px de altura.
        let alturaBarra = base - y(d.v)
        if (d.v > 0 && alturaBarra < BARRA_MIN) alturaBarra = BARRA_MIN
        const yTopo = base - alturaBarra
        barras.push({
          x, l, yTopo, altura: alturaBarra, arredondar: true,
          yRotulo: Math.min(yTopo, y(d.v + (d.erro || 0))),
          serie: s, grupo: g, d,
          alvo: { x: x - (passo - l) / 2, l: passo, y: margemTopo, a: ALTURA_PLOT },
        })
      })
    })
  }

  const ativa = foco === null ? null : barras[foco]
  const textoDica = (b) => {
    const erro = b.d.erro ? ` ± ${formatar(b.d.erro)}` : ''
    return `${formatar(b.d.v)}${erro}`
  }

  return (
    <div className={largura > larguraVisivel + 1 ? 'grafico rola' : 'grafico'} ref={ref}>
      <div className="grafico-tela" style={{ width: largura }}>
      <svg width={largura} height={altura} role="img" aria-label={descricao}>
        {marcas.map((m) => (
          <g key={m}>
            <line
              x1={MARGEM.esquerda} x2={MARGEM.esquerda + larguraPlot} y1={y(m)} y2={y(m)}
              className={m === 0 ? 'linha-base' : 'linha-grade'}
            />
            <text x={MARGEM.esquerda - 8} y={y(m)} className="marca-eixo" textAnchor="end" dominantBaseline="middle">
              {marcaDeEixo(m)}
            </text>
          </g>
        ))}

        {grupos.map((g, gi) => (
          <text key={g.chave} className="rotulo-grupo" textAnchor="middle"
            x={MARGEM.esquerda + gi * faixa + faixa / 2} y={base + 18}>
            {(g.linhas || [g.nome]).map((linha, i) => (
              <tspan key={linha} x={MARGEM.esquerda + gi * faixa + faixa / 2} dy={i === 0 ? 0 : 14}>{linha}</tspan>
            ))}
          </text>
        ))}

        {barras.map((b) => (
          <g key={`${b.serie.chave}-${b.grupo.chave}`} className={ativa && ativa !== b ? 'barra apagada' : 'barra'}>
            <path d={caminhoBarra(b.x, b.yTopo, b.l, b.altura, b.arredondar)} fill={b.serie.cor} />
            {!empilhado && b.d.erro > 0 && (
              <g className="barra-erro">
                <line x1={b.x + b.l / 2} x2={b.x + b.l / 2} y1={y(Math.max(0, b.d.v - b.d.erro))} y2={y(b.d.v + b.d.erro)} />
                <line x1={b.x + b.l / 2 - 3} x2={b.x + b.l / 2 + 3} y1={y(b.d.v + b.d.erro)} y2={y(b.d.v + b.d.erro)} />
              </g>
            )}
            {!empilhado && modoRotulo === 'horizontal' && (
              <text className="rotulo-valor" x={b.x + b.l / 2} y={b.yRotulo - 5} textAnchor="middle">
                {formatar(b.d.v)}
              </text>
            )}
            {!empilhado && modoRotulo === 'vertical' && (
              <text
                className="rotulo-valor" x={b.x + b.l / 2} y={b.yRotulo - 5}
                transform={`rotate(-90 ${b.x + b.l / 2} ${b.yRotulo - 5})`} dominantBaseline="middle"
              >
                {formatar(b.d.v)}
              </text>
            )}
          </g>
        ))}

        {modoRotulo === 'horizontal' && totais.map((t) => (
          <text key={t.x} className="rotulo-valor" x={t.x} y={t.y - 6} textAnchor="middle">{t.texto}</text>
        ))}

        {/* Áreas de toque, maiores que as barras, por cima de tudo. */}
        {barras.map((b, i) => (
          <rect
            key={`alvo-${b.serie.chave}-${b.grupo.chave}`} className="alvo"
            x={b.alvo.x} y={b.alvo.y} width={b.alvo.l} height={Math.max(b.alvo.a, 4)}
            tabIndex={0} aria-label={`${b.serie.nome}, ${b.grupo.nome}: ${textoDica(b)}`}
            onPointerEnter={() => setFoco(i)} onPointerLeave={() => setFoco(null)}
            onFocus={() => setFoco(i)} onBlur={() => setFoco(null)}
          />
        ))}
      </svg>

      {ativa && (
        <div
          className={ativa.yTopo < 90 ? 'dica abaixo' : 'dica'} role="presentation"
          style={{
            left: Math.min(Math.max(ativa.x + ativa.l / 2, 90), largura - 90),
            top: ativa.yTopo,
          }}
        >
          <strong>{textoDica(ativa)}</strong>
          <span className="dica-serie"><i style={{ background: ativa.serie.cor }} />{ativa.serie.nome}</span>
          <span className="dica-grupo">{ativa.grupo.nome}</span>
        </div>
      )}
      </div>
    </div>
  )
}
