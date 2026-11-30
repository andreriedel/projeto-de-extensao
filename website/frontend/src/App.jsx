// Página única: escolher a malha -> acompanhar a medição -> ver os gráficos.

import { useEffect, useRef, useState } from 'react'
import { criarAnalise, consultarAnalise, cancelarAnalise, novoId } from './api.js'
import Envio from './componentes/Envio.jsx'
import Progresso from './componentes/Progresso.jsx'
import ResumoMalha from './componentes/ResumoMalha.jsx'
import Resultados from './componentes/Resultados.jsx'

const INTERVALO_CONSULTA = 700  // ms entre as perguntas de progresso ao backend

export default function App() {
  const [fase, setFase] = useState('inicio')   // inicio | enviando | medindo | pronta
  const [analise, setAnalise] = useState(null)
  const [inicio, setInicio] = useState(0)
  const [erro, setErro] = useState(null)
  const [aviso, setAviso] = useState(null)
  const envioEmCurso = useRef(null)            // AbortController do envio do arquivo

  async function aoEnviar(envio, execucoes) {
    const id = novoId()
    const controlador = new AbortController()
    envioEmCurso.current = controlador
    setErro(null)
    setAviso(null)
    setAnalise({ id, malha: null, estado: 'enviando', progresso: 0, etapa: 'Enviando o arquivo' })
    setInicio(Date.now())
    setFase('enviando')
    try {
      const r = await criarAnalise(id, envio, execucoes, controlador.signal)
      if (controlador.signal.aborted) return
      if (r.estado === 'cancelada') return
      setAnalise((a) => ({ ...a, estado: 'na_fila', etapa: 'Na fila' }))
      setFase('medindo')
    } catch (e) {
      if (controlador.signal.aborted) return
      setErro(e.message)
      setFase('inicio')
    }
  }

  // Cancela o envio (se ainda estiver a caminho) e avisa o servidor, que tira
  // a análise da fila ou encerra o processo de medição.
  function cancelar() {
    if (envioEmCurso.current) envioEmCurso.current.abort()
    if (analise) cancelarAnalise(analise.id).catch(() => {})
    setAnalise(null)
    setFase('inicio')
    setAviso('Análise cancelada.')
  }

  // Enquanto mede, pergunta o progresso ao backend.
  const id = analise ? analise.id : null
  useEffect(() => {
    if (fase !== 'medindo') return undefined
    let ativo = true
    let relogio
    async function consultar() {
      try {
        const a = await consultarAnalise(id)
        if (!ativo) return
        setAnalise(a)
        if (a.estado === 'concluida') {
          setFase('pronta')
          return
        }
        if (a.estado === 'erro') {
          setErro(a.erro)
          setFase('inicio')
          return
        }
        if (a.estado === 'cancelada') {
          setAviso('Análise cancelada.')
          setFase('inicio')
          return
        }
      } catch (e) {
        if (!ativo) return
        setErro(e.message)
        setFase('inicio')
        return
      }
      relogio = setTimeout(consultar, INTERVALO_CONSULTA)
    }
    relogio = setTimeout(consultar, 300)
    return () => {
      ativo = false
      clearTimeout(relogio)
    }
  }, [fase, id])

  function recomecar() {
    setAnalise(null)
    setErro(null)
    setAviso(null)
    setFase('inicio')
    window.scrollTo({ top: 0 })
  }

  return (
    <div className="pagina">
      <header className="cabecalho">
        <p className="sobretitulo">Projeto de Ensino · UTFPR</p>
        <h1>Estruturas de dados para malhas poligonais</h1>
        <p className="lead">
          Envie um arquivo <code>.obj</code> e compare como cinco estruturas clássicas de
          computação gráfica (lista de faces, lista de vértices-faces, lista de adjacência,
          winged-edge e half-edge) se saem com ele: tempo de busca, inserção e remoção, tempo
          das consultas de vizinhança e memória.
        </p>
      </header>

      <main>
        {erro && (
          <div className="alerta" role="alert">
            <strong>Não deu para analisar esta malha.</strong> {erro.charAt(0).toUpperCase() + erro.slice(1)}.
          </div>
        )}

        {aviso && <div className="aviso-neutro" role="status">{aviso}</div>}

        {/* Escondido (e não desmontado) durante a análise, para que o arquivo
            escolhido continue lá se ela for cancelada. */}
        {fase !== 'pronta' && (
          <div hidden={fase !== 'inicio'}>
            <Envio aoEnviar={aoEnviar} />
          </div>
        )}

        {analise && analise.malha && (fase === 'medindo' || fase === 'pronta') && (
          <ResumoMalha malha={analise.malha} />
        )}

        {(fase === 'enviando' || fase === 'medindo') && (
          <Progresso analise={analise} inicio={inicio} aoCancelar={cancelar} />
        )}

        {fase === 'pronta' && <Resultados analise={analise} aoRecomecar={recomecar} />}
      </main>
    </div>
  )
}
