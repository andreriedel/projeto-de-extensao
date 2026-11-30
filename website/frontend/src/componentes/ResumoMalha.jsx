// Números da malha carregada e os ajustes feitos pelo backend ao prepará-la.

import { numero } from '../formatos.js'

const AJUSTES = [
  ['vertices_unidos', (n) => `${n} vértice(s) com a mesma coordenada foram unidos num só`],
  ['poligonos_triangulados', (n) => `${n} polígono(s) com mais de 3 lados foram divididos em triângulos (em leque)`],
  ['faces_degeneradas', (n) => `${n} face(s) degenerada(s), com vértice repetido, foram descartadas`],
  ['faces_repetidas', (n) => `${n} face(s) repetida(s) foram descartadas`],
  ['vertices_isolados', (n) => `${n} vértice(s) fora de qualquer face foram descartados`],
]

function Numero({ rotulo, valor }) {
  return (
    <div className="numero">
      <span className="numero-rotulo">{rotulo}</span>
      <span className="numero-valor">{valor}</span>
    </div>
  )
}

export default function ResumoMalha({ malha }) {
  const ajustes = AJUSTES.filter(([chave]) => malha.ajustes[chave] > 0)
  return (
    <section className="cartao" aria-labelledby="titulo-malha">
      <h2 id="titulo-malha">Malha: {malha.nome}</h2>
      <div className="numeros">
        <Numero rotulo="Vértices (V)" valor={numero(malha.vertices)} />
        <Numero rotulo="Arestas (A)" valor={numero(malha.arestas)} />
        <Numero rotulo="Faces (F)" valor={numero(malha.faces)} />
        <Numero rotulo="Componentes" valor={numero(malha.componentes)} />
        <Numero rotulo="V − A + F" valor={numero(malha.euler)} />
      </div>
      <p className="texto-apoio">
        {malha.fechada
          ? `Malha fechada: cada aresta está em exatamente 2 faces, e V − A + F = 2 × componentes = ${2 * malha.componentes}.`
          : `Malha com borda: ${numero(malha.arestas_borda)} aresta(s) estão em uma face só. Na winged-edge e na half-edge, o outro lado dessas arestas fica "sem face".`}
        {' '}As faces são tratadas como triângulos.
      </p>
      {ajustes.length > 0 && (
        <>
          <p className="texto-apoio">Ajustes feitos no arquivo antes de medir:</p>
          <ul className="ajustes">
            {ajustes.map(([chave, texto]) => <li key={chave}>{texto(malha.ajustes[chave])}</li>)}
          </ul>
        </>
      )}
    </section>
  )
}
