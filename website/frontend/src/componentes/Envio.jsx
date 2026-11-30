// Formulário de envio: um .obj do computador (escolhido ou arrastado) ou um dos
// exemplos do núcleo, e quantas execuções fazer.

import { useEffect, useState } from 'react'
import { listarExemplos } from '../api.js'
import { tamanhoArquivo } from '../formatos.js'

const MAX_BYTES = 20 * 1024 * 1024

export default function Envio({ aoEnviar }) {
  const [exemplos, setExemplos] = useState([])
  const [arquivo, setArquivo] = useState(null)    // { nome, tamanho, conteudo }
  const [exemplo, setExemplo] = useState(null)
  const [execucoes, setExecucoes] = useState(3)
  const [arrastando, setArrastando] = useState(false)
  const [aviso, setAviso] = useState(null)

  useEffect(() => {
    listarExemplos().then(setExemplos).catch(() => setExemplos([]))
  }, [])

  async function escolherArquivo(f) {
    if (!f) return
    if (!f.name.toLowerCase().endsWith('.obj')) {
      setAviso('Escolha um arquivo com extensão .obj.')
      return
    }
    if (f.size > MAX_BYTES) {
      setAviso('O arquivo passa de 20 MB, o limite do site.')
      return
    }
    setArquivo({ nome: f.name, tamanho: f.size, conteudo: await f.text() })
    setExemplo(null)
    setAviso(null)
  }

  function soltar(e) {
    e.preventDefault()
    setArrastando(false)
    escolherArquivo(e.dataTransfer.files[0])
  }

  function escolherExemplo(nome) {
    setExemplo(nome)
    setArquivo(null)
    setAviso(null)
  }

  function enviar(e) {
    e.preventDefault()
    if (arquivo) aoEnviar({ nome: arquivo.nome, conteudo: arquivo.conteudo }, execucoes)
    else if (exemplo) aoEnviar({ exemplo }, execucoes)
  }

  return (
    <form className="cartao envio" onSubmit={enviar}>
      <h2>Escolha uma malha</h2>
      <label
        className={`zona-arquivo${arrastando ? ' arrastando' : ''}${arquivo ? ' com-arquivo' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setArrastando(true) }}
        onDragLeave={() => setArrastando(false)}
        onDrop={soltar}
      >
        <input type="file" accept=".obj" onChange={(e) => escolherArquivo(e.target.files[0])} />
        {arquivo ? (
          <>
            <strong>{arquivo.nome}</strong>
            <span>{tamanhoArquivo(arquivo.tamanho)} · clique para trocar</span>
          </>
        ) : (
          <>
            <strong>Arraste um arquivo .obj para cá</strong>
            <span>ou clique para escolher no computador</span>
          </>
        )}
      </label>

      {exemplos.length > 0 && (
        <div className="exemplos">
          <span>Ou use um exemplo:</span>
          {exemplos.map((ex) => (
            <button
              key={ex.nome} type="button" aria-pressed={exemplo === ex.nome}
              className={`fichinha${exemplo === ex.nome ? ' marcada' : ''}`}
              onClick={() => escolherExemplo(ex.nome)}
            >
              {ex.nome}
            </button>
          ))}
        </div>
      )}

      {aviso && <p className="aviso" role="alert">{aviso}</p>}

      <div className="envio-rodape">
        <label className="campo">
          Execuções
          <select value={execucoes} onChange={(e) => setExecucoes(Number(e.target.value))}>
            <option value={1}>1</option>
            <option value={3}>3</option>
            <option value={5}>5</option>
            <option value={10}>10</option>
            <option value={100}>100</option>
          </select>
        </label>
        <button type="submit" className="botao" disabled={!(arquivo || exemplo)}>
          Gerar gráficos
        </button>
      </div>
      <p className="texto-apoio">
        Faces com mais de 3 lados viram triângulos. Cada aresta pode estar em no máximo 2 faces
        (exigência da winged-edge e da half-edge). Não há limite de triângulos, mas o tempo
        cresce com o tamanho da malha: com 50.000 triângulos, cada execução já leva de 1 a 2
        minutos. Dá para cancelar a análise a qualquer momento.
        {execucoes === 100 && (
          ' Com 100 execuções, a análise leva 100 vezes o tempo de uma: cerca de 7 a 10 minutos'
          + ' com a casa ou o carro, e algumas horas com malhas de dezenas de milhares de triângulos.'
        )}
      </p>
    </form>
  )
}
