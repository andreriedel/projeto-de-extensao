// Cartão de um gráfico: título, legenda, o gráfico e, alternável, a tabela com
// os mesmos números (para quem não enxerga bem as cores ou quer copiar valores).

import { useState } from 'react'
import GraficoBarras from './GraficoBarras.jsx'

export default function CartaoGrafico({
  titulo, subtitulo, eixo, nota, grupos, series, valor, empilhado, formatar,
}) {
  const [verTabela, setVerTabela] = useState(false)

  function celula(serie, grupo) {
    const d = valor(serie, grupo)
    if (!d) return '-'
    const erro = d.erro ? ` ± ${formatar(d.erro)}` : ''
    return `${formatar(d.v)}${erro}`
  }

  return (
    <figure className="cartao cartao-grafico">
      <header className="cartao-topo">
        <div>
          <h3>{titulo}</h3>
          {subtitulo && <p className="subtitulo">{subtitulo}</p>}
        </div>
        <button type="button" className="botao-texto" onClick={() => setVerTabela(!verTabela)}>
          {verTabela ? 'Ver gráfico' : 'Ver tabela'}
        </button>
      </header>

      {verTabela ? (
        <div className="tabela-rolagem">
          <table className="tabela">
            <caption>{eixo}</caption>
            <thead>
              <tr>
                <th scope="col" />
                {series.map((s) => <th key={s.chave} scope="col">{s.nome}</th>)}
              </tr>
            </thead>
            <tbody>
              {grupos.map((g) => (
                <tr key={g.chave}>
                  <th scope="row">{g.nome}</th>
                  {series.map((s) => <td key={s.chave}>{celula(s, g)}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <>
          {series.length > 1 && (
            <ul className="legenda">
              {series.map((s) => (
                <li key={s.chave}><i style={{ background: s.cor }} />{s.nome}</li>
              ))}
            </ul>
          )}
          <p className="eixo">{eixo}</p>
          <GraficoBarras
            grupos={grupos} series={series} valor={valor} empilhado={empilhado}
            formatar={formatar} descricao={titulo}
          />
        </>
      )}

      {nota && <figcaption className="nota">{nota}</figcaption>}
    </figure>
  )
}
