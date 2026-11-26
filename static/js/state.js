// Общее состояние приложения (один граф открыт одновременно).
import { api } from './api.js';

export const state = {
  graphs: [],
  graph: null,          // полный открытый граф
  mastery: {},          // node_id -> {mastery, status, attempts_count, suspicion}
  quizNodeId: null,     // если задан — режим проверки одного узла
  go: () => {},         // переход между вкладками (подставляется в main.js)
};

export const STATUS = {
  unchecked: { label: 'не проверен', color: '#9aa0a6' },
  weak:      { label: 'пробел',      color: '#d9534f' },
  medium:    { label: 'средне',      color: '#e0a800' },
  strong:    { label: 'освоено',     color: '#2e9e5b' },
};

export const QTYPES = {
  short_answer: 'короткий ответ',
  multiple_choice: 'выбор варианта',
  self_check: 'сам проверь',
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
  el.replaceChildren('Открыт граф: ', Object.assign(document.createElement('b'), { textContent: state.graph.title }));
}

export function nodeById(id) { return state.graph.nodes.find((n) => n.id === id); }
