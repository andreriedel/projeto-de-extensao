// Formatação de números em pt-BR (vírgula decimal, ponto de milhar).

const formatadores = {}

export function numero(v, casas = 0) {
  if (!formatadores[casas]) {
    formatadores[casas] = new Intl.NumberFormat('pt-BR', {
      minimumFractionDigits: casas,
      maximumFractionDigits: casas,
    })
  }
  return formatadores[casas].format(v)
}

// Escolhe a unidade do EIXO de um gráfico de tempo pelo maior valor (em ns).
// Só passa para a unidade seguinte a partir de 10 000 (10 ms, não 1 ms), para o
// eixo ficar em µs na maioria das malhas, como nos gráficos do núcleo.
export function unidadeDeTempo(maiorNs) {
  if (maiorNs < 1e3) return { sufixo: 'ns', divisor: 1 }
  if (maiorNs < 1e7) return { sufixo: 'µs', divisor: 1e3 }
  if (maiorNs < 1e10) return { sufixo: 'ms', divisor: 1e6 }
  return { sufixo: 's', divisor: 1e9 }
}

// Número com 3 algarismos significativos: 501 / 38,0 / 5,88.
function tresAlgarismos(v) {
  const a = Math.abs(v)
  if (a === 0) return '0'
  return numero(v, a >= 100 ? 0 : a >= 10 ? 1 : 2)
}

// Uma duração (em ns) escrita na unidade que lhe cabe, independente do eixo:
// "501 ms", "38,0 µs", "5,88 µs", "850 ns". Num gráfico de eixo em ms, um
// valor de 6 µs não pode virar "0,0".
export function tempoLegivel(ns) {
  const a = Math.abs(ns)
  if (a >= 1e9) return `${tresAlgarismos(ns / 1e9)} s`
  if (a >= 1e6) return `${tresAlgarismos(ns / 1e6)} ms`
  if (a >= 1e3) return `${tresAlgarismos(ns / 1e3)} µs`
  return `${tresAlgarismos(ns)} ns`
}

export function bytes(v) {
  return `${numero(v)} B`
}

// Marca de eixo: compacta a partir de mil (10 mil, 1,5 mi).
const compacto = new Intl.NumberFormat('pt-BR', { notation: 'compact', maximumFractionDigits: 1 })
export function marcaDeEixo(v) {
  if (Math.abs(v) >= 1000) return compacto.format(v)
  return numero(v, Number.isInteger(v) ? 0 : 1)
}

export function tamanhoArquivo(n) {
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${numero(n / 1024, 1)} KB`
  return `${numero(n / 1024 / 1024, 1)} MB`
}
