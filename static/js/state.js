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
  unchecked: { label: 'Unchecked', color: '#9aa0a6' },
  weak:      { label: 'Gap',      color: '#d9534f' },
  medium:    { label: 'Medium',      color: '#e0a800' },
  strong:    { label: 'Mastered',     color: '#2e9e5b' },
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
