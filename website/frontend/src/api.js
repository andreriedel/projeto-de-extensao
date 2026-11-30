// Chamadas ao backend (website/backend/app.py).

async function pedir(url, opcoes) {
  let resposta
  try {
    resposta = await fetch(url, opcoes)
  } catch (e) {
    if (e.name === 'AbortError') throw e   // cancelado pelo usuário: não é erro de rede
    throw new Error('não foi possível falar com o servidor; o backend está rodando?')
  }
  const corpo = await resposta.json().catch(() => ({}))
  if (!resposta.ok) {
    throw new Error(mensagemDeErro(corpo) || `erro ${resposta.status} no servidor`)
  }
  return corpo
}

// O FastAPI devolve `detail` como texto (nossos erros) ou lista (validação).
function mensagemDeErro(corpo) {
  if (typeof corpo.detail === 'string') return corpo.detail
  if (Array.isArray(corpo.detail)) return corpo.detail.map((d) => d.msg).join('; ')
  return null
}

// Identificador de uma análise, criado no navegador antes do envio: assim dá
// para cancelá-la mesmo que o servidor ainda não tenha respondido.
export function novoId() {
  const bytes = crypto.getRandomValues(new Uint8Array(12))
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('')
}

export function listarExemplos() {
  return pedir('/api/exemplos')
}

// `envio` = { nome, conteudo } de um arquivo, ou { exemplo }. `sinal` vem de um
// AbortController e interrompe o envio se o usuário cancelar.
export function criarAnalise(id, envio, execucoes, sinal) {
  return pedir('/api/analises', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id, ...envio, execucoes }),
    signal: sinal,
  })
}

export function consultarAnalise(id) {
  return pedir(`/api/analises/${id}`)
}

export function cancelarAnalise(id) {
  return pedir(`/api/analises/${id}`, { method: 'DELETE' })
}
