// Вкладка «Карта понятий»: граф, панель узла, режим редактирования.
import { api } from './api.js';
import { $, h, toast, modal, confirmModal, pct } from './ui.js';
import { state, STATUS, QTYPES, loadGraph, nodeById } from './state.js';
import { createMap } from './map.js';

let view = null;
let edit = false;
let connect = null;          // null | {from: id|null}
let selected = null;         // null | {type:'node', id} | {type:'edge', source, target}
let showOrder = false;
let orderList = null;        // [{id,title,importance}] из /study-order
let side = null;

export async function show() {
  const root = $('#tab-map');
  if (view) { view.destroy(); view = null; }
  root.replaceChildren();
  if (!state.graph) {
    root.append(h('div', { class: 'card empty' }, 'Open a graph first.'));
    return;
  }
  selected = null; connect = null; showOrder = false; orderList = null;

  const canvas = h('div', { class: 'canvas' });
  side = h('aside', { class: 'card side' });
  const toolbar = h('div', { class: 'toolbar' });
  root.append(h('div', { class: 'map-layout' },
    h('div', {}, toolbar, canvas, legend()), side));

  view = createMap(canvas, {
    onNode: onNodeTap,
    onEdge: (e) => { selected = { type: 'edge', ...e }; view.selectEdge(e.source, e.target); renderSide(); },
    onBackground: () => { if (!connect) { selected = null; renderSide(); } },
  });
  view.render(state.graph, state.mastery, { relayout: true });
  renderToolbar(toolbar);
  renderSide();
}

export function selectNode(id) {   // вызывается из отчёта
  selected = { type: 'node', id };
  if (view) { view.select(id); renderSide(); }
}

function legend() {
  const item = (c, t) => h('span', {}, h('i', { class: 'dot', style: { background: c } }), t);
  return h('div', { class: 'legend' },
    item(STATUS.strong.color, 'Mastered (80%+)'), item(STATUS.medium.color, 'Medium'),
    item(STATUS.weak.color, 'Gap (<60%)'), item(STATUS.unchecked.color, 'Unchecked'),
    h('span', {}, h('i', { class: 'dot ring' }), 'Suspected'),
    h('span', {}, 'Size = importance'));
}

function renderToolbar(bar) {
  bar.replaceChildren(...[
    h('h2', {}, state.graph.title),
    h('button', { class: 'btn' + (edit ? ' active' : ''), onclick: () => {
      edit = !edit; connect = null; renderToolbar(bar); renderSide(); } }, edit ? '✎ Editing' : '✎ Edit'),
    edit ? h('button', { class: 'btn', onclick: addNode }, '+ Node') : null,
    edit ? h('button', { class: 'btn' + (connect ? ' active' : ''), onclick: () => {
      connect = connect ? null : { from: null }; renderToolbar(bar); renderSide(); } }, '→ Link') : null,
    h('button', { class: 'btn' + (showOrder ? ' active' : ''), onclick: () => toggleOrder(bar) }, '№ Order'),
    h('button', { class: 'btn', onclick: () => view.fit() }, '⤢ Fit'),
  ].filter(Boolean));
}

async function toggleOrder(bar) {
  showOrder = !showOrder;
  if (showOrder) {
    try { orderList = (await api('GET', `/graphs/${state.graph.id}/study-order`)).order; }
    catch (e) { toast(e.message, 'error'); showOrder = false; }
  }
  redraw();
  renderToolbar(bar);
  renderSide();
}

function orderMap() {
  return showOrder && orderList ? Object.fromEntries(orderList.map((n, i) => [n.id, i + 1])) : null;
}

function redraw() { view.render(state.graph, state.mastery, { order: orderMap() }); }

async function reload() {
  await loadGraph(state.graph.id);
  if (showOrder) { try { orderList = (await api('GET', `/graphs/${state.graph.id}/study-order`)).order; } catch (_) { orderList = null; } }
  if (selected && selected.type === 'node' && !nodeById(selected.id)) selected = null;
  if (selected && selected.type === 'edge' &&
      !state.graph.edges.some((e) => e.source === selected.source && e.target === selected.target)) selected = null;
  redraw();
  if (selected && selected.type === 'node') view.select(selected.id);
  renderSide();
}

async function run(promiseFn, okMessage) {
  try { await promiseFn(); await reload(); if (okMessage) toast(okMessage, 'ok'); return true; }
  catch (e) {
    toast(e.message, 'error');
    if (e.data && e.data.cycle) view.flashCycle(e.data.cycle);   // показать цикл на карте
    return false;
  }
}

// ---------- клики по карте ----------
async function onNodeTap(id) {
  if (connect) {
    if (!connect.from) { connect.from = id; view.select(id); renderSide(); return; }
    if (connect.from === id) { connect.from = null; view.select(null); renderSide(); return; }
    const from = connect.from;
    connect.from = null;
    view.select(null);
    await run(() => api('POST', `/graphs/${state.graph.id}/edges`, { source: from, target: id }), 'Link added');
    renderSide();
    return;
  }
  selected = { type: 'node', id };
  renderSide();
}

// ---------- диалоги ----------
async function addNode() {
  const v = await nodeDialog('New node');
  if (!v) return;
  await run(() => api('POST', `/graphs/${state.graph.id}/nodes`, v), 'Node added');
}

function nodeDialog(title, node = { title: '', description: '', importance: 3 }) {
  return modal({ title, fields: [
    { name: 'title', label: 'Title', value: node.title },
    { name: 'description', label: 'Description', type: 'textarea', value: node.description, rows: 4 },
    { name: 'importance', label: 'Importance', type: 'select', value: node.importance,
      options: [1, 2, 3, 4, 5].map((n) => ({ value: n, label: `${n}${n === 3 ? ' (default)' : ''}` })) }],
    validate: (v) => (v.title.trim() ? null : 'Title is required') })
    .then((v) => v && { title: v.title.trim(), description: v.description, importance: Number(v.importance) });
}

function questionDialog(q) {
  const isNew = !q;
  const initial = q || { type: 'short_answer', text: '', options: [], correct_answer: '', keywords: [] };
  const optionsText = initial.options.map((o) => (o === initial.correct_answer ? '*' : '') + o).join('\n');
  return modal({ title: isNew ? 'New question' : 'Edit question', fields: [
    { name: 'type', label: 'Type', type: 'select', value: initial.type,
      options: Object.entries(QTYPES).map(([value, label]) => ({ value, label })) },
    { name: 'text', label: 'Question', type: 'textarea', value: initial.text },
    { name: 'options', label: 'Options', type: 'textarea', rows: 4, value: optionsText,
      help: 'One per line. Mark the right one with *', show: (v) => v.type === 'multiple_choice' },
    { name: 'answer', label: 'Answer', type: 'textarea', rows: 2, value: initial.correct_answer,
      show: (v) => v.type !== 'multiple_choice' },
    { name: 'keywords', label: 'Keywords (comma separated)', value: initial.keywords.join(', '),
      help: 'All must appear in the answer', show: (v) => v.type === 'short_answer' }],
    validate: (v) => {
      if (!v.text.trim()) return 'Enter the question';
      if (v.type === 'multiple_choice') {
        const lines = v.options.split('\n').map((s) => s.trim()).filter(Boolean);
        if (lines.length < 2) return 'At least 2 options';
        if (lines.filter((l) => l.startsWith('*')).length !== 1) return 'Mark exactly one option with *';
        return null;
      }
      return v.answer.trim() ? null : 'Enter the answer';
    } })
    .then((v) => {
      if (!v) return null;
      if (v.type === 'multiple_choice') {
        const lines = v.options.split('\n').map((s) => s.trim()).filter(Boolean);
        const correct = lines.find((l) => l.startsWith('*')).slice(1).trim();
        return { type: v.type, text: v.text.trim(), options: lines.map((l) => l.replace(/^\*\s*/, '')), correct_answer: correct, keywords: [] };
      }
      return { type: v.type, text: v.text.trim(), options: [], correct_answer: v.answer.trim(),
        keywords: v.type === 'short_answer' ? v.keywords.split(',').map((s) => s.trim()).filter(Boolean) : [] };
    });
}

// ---------- боковая панель ----------
// replaceChildren сам не умеет вложенные массивы и null (они превращались в текст
// «[object HTMLDivElement]» и «null»), поэтому сначала выпрямляем и убираем пустое.
function setSide(...items) {
  side.replaceChildren(...items.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false));
}

function renderSide() {
  if (!side) return;
  if (connect) {
    setSide(h('h3', {}, 'Add link'),
      h('div', { class: 'hint' }, connect.from
        ? ['Prerequisite: ', h('b', {}, nodeById(connect.from).title), '. Now click the dependent concept.']
        : 'Click the prerequisite, then the dependent concept.'),
      h('p', { class: 'small muted' }, 'A link that makes a cycle is refused.'));
    return;
  }
  if (selected && selected.type === 'node' && nodeById(selected.id)) return renderNodePanel(nodeById(selected.id));
  if (selected && selected.type === 'edge') return renderEdgePanel();
  renderOverview();
}

function renderOverview() {
  const g = state.graph;
  const ms = Object.values(state.mastery);
  const count = (s) => ms.filter((m) => m.status === s).length;
  setSide(
    h('h3', {}, g.title),
    g.description ? h('p', { class: 'small muted' }, g.description) : null,
    h('div', { class: 'stats' },
      h('div', { class: 'stat' }, h('b', {}, g.nodes.length), 'nodes'),
      h('div', { class: 'stat' }, h('b', {}, g.edges.length), 'links'),
      h('div', { class: 'stat' }, h('b', {}, g.questions.length), 'questions')),
    h('div', { class: 'section-label' }, 'Progress'),
    h('div', { class: 'bar', role: 'img', 'aria-label': 'Progress by status' },
      ['strong', 'medium', 'weak', 'unchecked'].map((k) => h('i', { style: { width: (100 * count(k) / Math.max(g.nodes.length, 1)) + '%', background: STATUS[k].color } }))),
    h('div', { class: 'bar-legend' },
      ['strong', 'medium', 'weak', 'unchecked'].map((k) => h('span', {}, h('i', { class: 'dot', style: { background: STATUS[k].color } }), STATUS[k].label + ' ', h('b', {}, count(k))))),
    showOrder && orderList
      ? [h('div', { class: 'section-label' }, 'Study order, prerequisites first'),
         h('ol', { class: 'order-list' }, orderList.map((n) => h('li', {}, h('a', { class: 'linklike', href: '#', onclick: (e) => { e.preventDefault(); selected = { type: 'node', id: n.id }; view.select(n.id); renderSide(); } }, n.title))))]
      : h('div', { class: 'hint' }, edit
        ? 'Edit mode: add nodes and links. Click a node or link to change it.'
        : 'Click a node for details.'),
    h('div', { class: 'row', style: { marginTop: '16px' } },
      h('button', { class: 'btn primary', onclick: () => { state.quizNodeId = null; state.go('quiz'); } }, 'Start quiz'),
      h('button', { class: 'btn', onclick: () => { state.explainNodeId = null; state.go('explain'); } }, 'Explain note')));
}

function renderEdgePanel() {
  const a = nodeById(selected.source), b = nodeById(selected.target);
  setSide(h('h3', {}, 'Link'),
    h('p', {}, h('b', {}, a.title), ' → ', h('b', {}, b.title)),
    h('p', { class: 'small muted' }, `Learn ${a.title} before ${b.title}.`),
    edit ? h('button', { class: 'btn danger', onclick: async () => {
      if (await run(() => api('DELETE', `/graphs/${state.graph.id}/edges/${a.id}/${b.id}`), 'Link deleted')) { selected = null; renderSide(); }
    } }, 'Delete link') : h('p', { class: 'small muted' }, 'Turn on edit mode to delete.'));
}

function renderNodePanel(node) {
  const g = state.graph;
  const m = state.mastery[node.id] || { status: 'unchecked', mastery: 0.5, attempts_count: 0, suspicion: 0 };
  const st = STATUS[m.status];
  const prereqs = g.edges.filter((e) => e.target === node.id).map((e) => nodeById(e.source));
  const dependents = g.edges.filter((e) => e.source === node.id).map((e) => nodeById(e.target));
  const questions = g.questions.filter((q) => q.node_id === node.id);
  const link = (n) => h('li', {}, h('a', { href: '#', onclick: (e) => { e.preventDefault(); selected = { type: 'node', id: n.id }; view.select(n.id); renderSide(); } }, n.title));

  setSide(
    h('h3', {}, node.title),
    h('div', { class: 'row' }, h('span', { class: 'chip', style: { background: st.color } }, st.label),
      m.suspicion > 0.05 ? h('span', { class: 'chip', style: { background: '#e07b1a' } }, 'Suspected') : null,
      h('span', { class: 'small muted' }, '★'.repeat(node.importance) + '☆'.repeat(5 - node.importance))),
    node.description ? h('p', { class: 'small', style: { whiteSpace: 'pre-wrap' } }, node.description) : h('p', { class: 'small muted' }, 'No description.'),
    h('div', { class: 'stats' },
      h('div', { class: 'stat' }, h('b', {}, m.attempts_count ? pct(m.mastery) : '—'), 'mastery'),
      h('div', { class: 'stat' }, h('b', {}, m.attempts_count), 'attempts'),
      h('div', { class: 'stat' }, h('b', {}, questions.length), 'questions')),
    m.attempts_count ? h('div', { class: 'meter' }, h('div', { class: 'bar', role: 'img', 'aria-label': 'Mastery' }, h('i', { style: { width: pct(m.mastery), background: st.color } }))) : null,
    prereqs.length ? [h('div', { class: 'section-label' }, 'Learn first'), h('ul', { class: 'linklist' }, prereqs.map(link))] : null,
    dependents.length ? [h('div', { class: 'section-label' }, 'Unlocks'), h('ul', { class: 'linklist' }, dependents.map(link))] : null,
    h('div', { class: 'row' },
      questions.length ? h('button', { class: 'btn primary', onclick: () => { state.quizNodeId = node.id; state.go('quiz'); } }, 'Quiz this') : null,
      h('button', { class: 'btn', onclick: () => { state.explainNodeId = node.id; state.go('explain'); } }, 'Explain'),
      edit ? [
        h('button', { class: 'btn', onclick: async () => {
          const v = await nodeDialog('Edit node', node);
          if (v) run(() => api('PUT', `/graphs/${g.id}/nodes/${node.id}`, v), 'Saved');
        } }, 'Edit'),
        h('button', { class: 'btn danger', onclick: async () => {
          if (await confirmModal(`Delete "${node.title}" with its links and questions?`, 'Delete')) {
            selected = null; await run(() => api('DELETE', `/graphs/${g.id}/nodes/${node.id}`), 'Node deleted');
          }
        } }, 'Delete')] : null),
    h('div', { class: 'section-label' }, 'Questions'),
    questions.length ? h('ul', { class: 'qlist' }, questions.map((q) => h('li', {},
      h('div', { class: 'qtext' }, h('span', { class: 'chip neutral' }, QTYPES[q.type]), ' ', q.text),
      edit ? [
        h('button', { class: 'btn small', title: 'Edit', onclick: async () => {
          const v = await questionDialog(q);
          if (v) run(() => api('PUT', `/graphs/${g.id}/questions/${q.id}`, v), 'Question saved');
        } }, '✎'),
        h('button', { class: 'btn small danger', title: 'Delete', onclick: async () => {
          if (await confirmModal('Delete this question?', 'Delete')) run(() => api('DELETE', `/graphs/${g.id}/questions/${q.id}`), 'Question deleted');
        } }, '×')] : null)))
      : h('p', { class: 'small muted' }, 'No questions yet.'),
    edit ? h('button', { class: 'btn', onclick: async () => {
      const v = await questionDialog(null);
      if (v) run(() => api('POST', `/graphs/${g.id}/questions`, { ...v, node_id: node.id }), 'Question added');
    } }, '+ Question') : null);
}
