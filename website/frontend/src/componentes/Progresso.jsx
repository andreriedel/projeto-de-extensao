// Barra de progresso enquanto o backend confere a malha e mede as estruturas,
// com o botão de cancelar.

import { useEffect, useState } from 'react'

function titulo(analise) {
  if (analise.estado === 'enviando') return 'Enviando o arquivo…'
  if (!analise.malha) return 'Conferindo a malha…'
  return 'Medindo as estruturas…'
}

export default function Progresso({ analise, inicio, aoCancelar }) {
  const [agora, setAgora] = useState(Date.now())
  useEffect(() => {
    const relogio = setInterval(() => setAgora(Date.now()), 1000)
    return () => clearInterval(relogio)
  }, [])

  const pct = Math.round(analise.progresso * 100)
  const segundos = Math.max(0, Math.round((agora - inicio) / 1000))
  return (
    <section className="cartao progresso" aria-live="polite">
      <div className="progresso-topo">
        <h2>{titulo(analise)}</h2>
        <span className="progresso-pct">{pct}%</span>
      </div>
      <div className="trilho" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}>
        <div className="preenchimento" style={{ width: `${pct}%` }} />
      </div>
      <div className="progresso-rodape">
        <p className="texto-apoio">{analise.etapa} · {segundos} s</p>
        <button type="button" className="botao-secundario" onClick={aoCancelar}>Cancelar</button>
      </div>
      <p className="texto-apoio">
        Os tempos são medidos de verdade no servidor, uma análise por vez, para que uma
        medição não atrapalhe a outra. Malhas grandes demoram; dá para cancelar a qualquer momento.
      </p>
    </section>
  )
}
