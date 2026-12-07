// Общее состояние приложения (один граф открыт одновременно).
import { api } from './api.js';

export const state = {
  graphs: [],
  graph: null,          // полный открытый граф
  mastery: {},          // node_id -> {mastery, status, attempts_count, suspicion}
  explainNodeId: null,  // понятие для вкладки Explain (null = весь конспект)
  quizNodeId: null,     // если задан — режим проверки одного узла
  go: () => {},         // переход между вкладками (подставляется в main.js)
};

export const STATUS = {
  unchecked: { label: 'Unchecked', color: '#a7b0c0' },
  weak:      { label: 'Gap',      color: '#e0554f' },
  medium:    { label: 'Medium',      color: '#e5a823' },
  strong:    { label: 'Mastered',     color: '#34a370' },
};

export const QTYPES = {
  short_answer: 'Short answer',
  multiple_choice: 'Multiple choice',
  self_check: 'Self-check',
};

export async function loadGraphs() { state.graphs = await api('GET', '/graphs'); }

export async function refreshMastery() {
  const list = await api('GET', `/graphs/${state.graph.id}/mastery`);
  state.mastery = Object.fromEntries(list.map((m) => [m.node_id, m]));
}

export async function loadGraph(id) {
  state.graph = await api('GET', `/graphs/${id}`);
  await refreshMastery();
  const el = document.getElementById('current-graph');
  el.replaceChildren('Graph: ', Object.assign(document.createElement('b'), { textContent: state.graph.title }));
}

export function nodeById(id) { return state.graph.nodes.find((n) => n.id === id); }
