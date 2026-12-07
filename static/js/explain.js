// Вкладка «Explain»: объяснение всего конспекта или одного понятия.
import { api } from './api.js';
import { $, h, toast, pct } from './ui.js';
import { state, STATUS } from './state.js';

let loadToken = 0;   // чтобы медленный ответ не затёр более новый

export async function show() {
  const root = $('#tab-explain');
  root.replaceChildren();
  if (!state.graph) {
    root.append(h('div', { class: 'card empty' }, 'Open a graph first.'));
    return;
  }
  const body = h('div', { class: 'explain-body' });
  root.append(toolbar(), body);
  await load(body);
}

function toolbar() {
  const nodeId = state.explainNodeId;
  const select = h('select', { class: 'compact', onchange: () => { state.explainNodeId = select.value || null; show(); } },
    h('option', { value: '' }, 'Choose a concept'),
    state.graph.nodes.map((n) => h('option', { value: n.id, selected: n.id === nodeId }, n.title)));
  return h('div', { class: 'toolbar' },
    h('h2', {}, 'Explain'),
    h('div', { class: 'segmented' },
      h('button', { class: 'seg' + (nodeId ? '' : ' active'), onclick: () => { state.explainNodeId = null; show(); } }, 'This note'),
      h('button', { class: 'seg' + (nodeId ? ' active' : ''), onclick: () => { if (select.value) { state.explainNodeId = select.value; show(); } else { select.focus(); } } }, 'Concept')),
    select);
}

async function load(body) {
  const token = ++loadToken;
  body.append(h('p', { class: 'muted' }, 'Loading…'));
  try {
    const id = state.graph.id;
    const data = state.explainNodeId
      ? await api('GET', `/graphs/${id}/nodes/${state.explainNodeId}/explain`)
      : await api('GET', `/graphs/${id}/explain`);
    if (token !== loadToken) return;
    body.replaceChildren(...(state.explainNodeId ? renderNode(data) : renderGraph(data)).filter(Boolean));
  } catch (e) {
    if (token !== loadToken) return;
    body.replaceChildren(h('div', { class: 'notice err' }, e.message));
    toast(e.message, 'error');
  }
}

// ---------- общие кусочки ----------
const open = (id) => { state.explainNodeId = id; show(); };

function chip(ref, extra) {
  const st = STATUS[ref.status];
  return h('button', { class: 'concept-chip', title: st.label, onclick: () => open(ref.id) },
    h('i', { class: 'dot', style: { background: st.color } }), ref.title,
    ref.mastery !== null && ref.mastery !== undefined ? h('span', { class: 'chip-meta' }, pct(ref.mastery)) : null,
    extra ? h('span', { class: 'chip-meta' }, extra) : null);
}

const section = (title, ...content) => h('section', { class: 'card explain-section' }, h('h3', {}, title), ...content);
const chips = (refs, empty, extra) => (refs.length
  ? h('div', { class: 'chips' }, refs.map((r) => chip(r, extra ? extra(r) : null)))
  : h('p', { class: 'muted small' }, empty));

function modeNote(data) {
  return data.basic_mode ? h('span', { class: 'mode-note', title: 'Built-in explanation, no AI' }, 'basic mode') : null;
}

function summaryCard(data) {
  return data.summary
    ? h('section', { class: 'card explain-summary' }, h('h3', {}, 'In plain words'), h('p', {}, data.summary))
    : null;
}

// ---------- весь конспект ----------
function renderGraph(d) {
  return [
    h('div', { class: 'row', style: { justifyContent: 'space-between' } },
      h('p', { class: 'muted' }, `${d.title}: ${d.concept_count} concepts, ${d.link_count} links, ${d.mastered} mastered`),
      modeNote(d)),
    summaryCard(d),
    h('div', { class: 'explain-grid' },
      section('Start with', chips(d.roots, 'No concepts yet.')),
      section('Key concepts', chips(d.key_concepts, 'No links yet.', (r) => `${r.dependents} depend`))),
    section('Longest chain', d.longest_chain.length > 1
      ? h('div', { class: 'chain' }, d.longest_chain.flatMap((r, i) => [i ? h('span', { class: 'arrow' }, '→') : null, chip(r)]))
      : h('p', { class: 'muted small' }, 'Add links to see a chain.'),
    d.longest_chain.length > 1 ? h('p', { class: 'muted small' }, `${d.longest_chain.length} concepts deep.`) : null),
    section('Study order', h('ol', { class: 'study-order' }, d.study_order.map((s) => h('li', {},
      h('i', { class: 'dot', style: { background: STATUS[s.status].color } }),
      h('div', {}, h('a', { href: '#', onclick: (e) => { e.preventDefault(); open(s.id); } }, s.title),
        h('div', { class: 'muted small' }, s.line)))))),
    d.warnings.length ? section('Warnings', ...d.warnings.map((w) => h('div', { class: 'warning' }, h('b', {}, w.text + ': '), chips(w.concepts, '')))) : null,
  ].filter(Boolean);
}

// ---------- одно понятие ----------
function renderNode(d) {
  const st = STATUS[d.node.status];
  return [
    h('div', { class: 'row', style: { justifyContent: 'space-between' } },
      h('div', { class: 'row' }, h('h3', { class: 'node-title' }, d.node.title),
        h('span', { class: 'chip', style: { background: st.color } }, st.label),
        d.node.mastery !== null ? h('span', { class: 'muted small' }, `mastery ${pct(d.node.mastery)}`) : null),
      modeNote(d)),
    summaryCard(d),
    h('section', { class: 'card next-step' }, h('h3', {}, 'Next step'), h('p', {}, d.next_step)),
    h('div', { class: 'explain-grid' },
      section('What it is', h('p', {}, d.what)),
      section('Why it matters', h('p', {}, d.why.text))),
    h('div', { class: 'explain-grid' },
      section('Learn first', chips(d.learn_first, 'Nothing: this is a starting point.')),
      section('Unlocks', chips(d.unlocks, 'Nothing depends on it yet.'))),
    section('Your weak spots', d.weak_spots.length
      ? h('ul', { class: 'weak-list' }, d.weak_spots.map((w) => h('li', {}, h('div', { class: 'q' }, w.question), h('div', { class: 'a' }, 'Answer: ' + w.answer))))
      : h('p', { class: 'muted small' }, 'None. No missed questions here.')),
  ];
}
