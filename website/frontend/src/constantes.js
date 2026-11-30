// Nomes e cores das estruturas, operações, casos e consultas: os mesmos do
// núcleo (results/scripts/_dados.py). As cores são variáveis CSS
// (estilos.css), com tons próprios para o modo escuro.

// `linhas`: o nome quebrado em linhas, para o eixo dos gráficos.
export const ESTRUTURAS = [
  { chave: 'face_list', nome: 'Lista de Faces', linhas: ['Lista de', 'Faces'], primitivo: 'face' },
  { chave: 'vertex_face_list', nome: 'Lista de Vértices-Faces', linhas: ['Vértices-', 'Faces'], primitivo: 'face' },
  { chave: 'adjacency_list', nome: 'Lista de Adjacência', linhas: ['Lista de', 'Adjacência'], primitivo: 'aresta' },
  { chave: 'winged_edge', nome: 'Winged-edge', linhas: ['Winged-edge'], primitivo: 'aresta' },
  { chave: 'half_edge', nome: 'Half-edge', linhas: ['Half-edge'], primitivo: 'face' },
].map((e) => ({ ...e, cor: `var(--estrutura-${e.chave})` }))

export const OPERACOES = [
  { chave: 'busca', nome: 'Busca' },
  { chave: 'insercao', nome: 'Inserção' },
  { chave: 'remocao', nome: 'Remoção' },
]

export const CASOS = [
  { chave: 'melhor', nome: 'Melhor caso' },
  { chave: 'medio', nome: 'Caso médio' },
  { chave: 'pior', nome: 'Pior caso' },
].map((c) => ({ ...c, cor: `var(--caso-${c.chave})` }))

export const CONSULTAS = [
  { chave: 'faces_aresta', nome: 'Faces de uma aresta', linhas: ['Faces de', 'uma aresta'] },
  { chave: 'faces_vertice', nome: 'Faces de um vértice', linhas: ['Faces de', 'um vértice'] },
  { chave: 'arestas_vertice', nome: 'Arestas de um vértice', linhas: ['Arestas de', 'um vértice'] },
  { chave: 'faces_vizinhas', nome: 'Faces vizinhas de uma face', linhas: ['Faces vizinhas', 'de uma face'] },
  { chave: 'adj_arestas', nome: 'Adjacência de arestas', linhas: ['Adjacência', 'de arestas'] },
]

export const PARTES_MEMORIA = [
  { chave: 'bytes_coord', nome: 'Geometria (coordenadas)', cor: 'var(--mem-coord)' },
  { chave: 'bytes_ref', nome: 'Conectividade (referências)', cor: 'var(--mem-ref)' },
]
