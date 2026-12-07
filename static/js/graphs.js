// Вкладка «Мои графы»: список, создание, импорт и экспорт.
import { api, downloadFile } from './api.js';
import { $, h, toast, modal, confirmModal, icon } from './ui.js';
import { state, loadGraphs, loadGraph } from './state.js';

const SAMPLE_MD = `# My topic
Short description.

## Basics
What it is.
importance: 5
Q: Short-answer question?
A: Answer
K: keyword

## Advanced
Description.
requires: Basics
Q(mc): Multiple-choice question?
- wrong option
- *right option
Q(self): Self-check question?
A: Reference answer
`;

let importResult = null;  // последнее сообщение об импорте (предупреждения, ненайденные понятия)

export async function show() {
  const root = $('#tab-graphs');
  try { await loadGraphs(); } catch (e) { toast(e.message, 'error'); }
  render(root);
}

async function openGraph(id, tab = 'map') {
  try {
    state.quizNodeId = null;
    await loadGraph(id);
    state.go(tab);
  } catch (e) { toast(e.message, 'error'); }
}

function safeName(title) { return title.replace(/[^\p{L}\p{N}_-]+/gu, '_').slice(0, 60) || 'graph'; }

async function exportGraph(g, format) {
  try {
    if (format === 'md') {
      const res = await fetch(`/api/graphs/${g.id}/export?format=md`);
      downloadFile(safeName(g.title) + '.md', await res.text(), 'text/markdown');
    } else {
      const data = await api('GET', `/graphs/${g.id}/export?format=json`);
      downloadFile(safeName(g.title) + '.json', JSON.stringify(data, null, 2), 'application/json');
    }
  } catch (e) { toast(e.message, 'error'); }
}

async function renameGraph(g) {
  const v = await modal({ title: 'Rename graph', fields: [
    { name: 'title', label: 'Title', value: g.title },
    { name: 'description', label: 'Description', type: 'textarea', value: g.description }],
    validate: (v) => (v.title.trim() ? null : 'Title is required') });
  if (!v) return;
  try { await api('PUT', `/graphs/${g.id}`, { title: v.title.trim(), description: v.description }); await show(); }
  catch (e) { toast(e.message, 'error'); }
}

async function deleteGraph(g) {
  if (!(await confirmModal(`Delete "${g.title}" and its progress? This cannot be undone.`, 'Delete'))) return;
  try {
    await api('DELETE', `/graphs/${g.id}`);
    if (state.graph && state.graph.id === g.id) { state.graph = null; $('#current-graph').replaceChildren(); }
    toast('Graph deleted', 'ok');
    await show();
  } catch (e) { toast(e.message, 'error'); }
}

function graphCard(g) {
  return h('div', { class: 'card graph-card' },
    h('h3', {}, g.title),
    g.description ? h('p', { class: 'desc' }, g.description) : null,
    h('div', { class: 'pills' }, h('span', { class: 'pill' }, `${g.node_count} nodes`), h('span', { class: 'pill' }, `${g.edge_count} links`), h('span', { class: 'pill' }, `${g.question_count} questions`)),
    h('div', { class: 'row' },
      h('button', { class: 'btn primary', onclick: () => openGraph(g.id, 'map') }, 'Open'),
      h('button', { class: 'btn', onclick: () => openGraph(g.id, 'quiz') }, 'Quiz'),
      h('button', { class: 'btn', onclick: () => openGraph(g.id, 'report') }, 'Report'),
      h('span', { class: 'spacer' }),
      h('button', { class: 'btn small', onclick: () => exportGraph(g, 'md') }, '.md'),
      h('button', { class: 'btn small', onclick: () => exportGraph(g, 'json') }, '.json'),
      h('button', { class: 'btn small', onclick: () => renameGraph(g) }, 'Rename'),
      h('button', { class: 'btn small danger', onclick: () => deleteGraph(g) }, 'Delete')));
}

function render(root) {
  const title = h('input', { type: 'text', placeholder: 'e.g. Databases' });
  const desc = h('input', { type: 'text', placeholder: 'Description (optional)' });
  const createForm = h('form', { onsubmit: async (e) => {
    e.preventDefault();
    if (!title.value.trim()) { toast('Enter a title', 'error'); return; }
    try {
      const g = await api('POST', '/graphs', { title: title.value.trim(), description: desc.value });
      toast('Graph created', 'ok');
      await openGraph(g.id, 'map');
    } catch (err) { toast(err.message, 'error'); }
  } },
    h('h3', {}, 'New graph'),
    h('label', { class: 'field' }, h('span', {}, 'Title'), title),
    h('label', { class: 'field' }, h('span', {}, 'Description'), desc),
    h('button', { class: 'btn primary', type: 'submit' }, 'Create'));

  const md = h('textarea', { rows: 14, placeholder: 'Paste Markdown notes' });
  const importTitle = h('input', { type: 'text', placeholder: 'Default: first # heading' });
  // Своя кнопка вместо родного поля файла: родное показывает текст на языке системы.
  const fileName = h('span', { class: 'small muted' }, '.md or .txt');
  const file = h('input', { type: 'file', accept: '.md,.markdown,.txt', hidden: true, onchange: async () => {
    if (file.files[0]) { md.value = await file.files[0].text(); fileName.textContent = file.files[0].name; }
  } });
  const resultBox = h('div');

  async function doImport(missing) {
    try {
      const r = await api('POST', '/graphs/new/import',
        { markdown: md.value, title: importTitle.value.trim() || null, missing });
      importResult = r;
      if (!r.saved) { renderResult(); return; }
      toast('Graph imported', 'ok');
      if (r.warnings.length) importResult = r; else importResult = null;
      await loadGraphs();
      render(root);
      if (!r.warnings.length) await openGraph(r.graph_id, 'map');
    } catch (e) {
      importResult = null;
      resultBox.replaceChildren(h('div', { class: 'notice err' }, e.message,
        e.data && e.data.cycle ? h('div', { class: 'small' }, 'Cycle: ' + e.data.cycle.join(' → ')) : null));
    }
  }

  function renderResult() {
    const r = importResult;
    if (!r) { resultBox.replaceChildren(); return; }
    if (!r.saved) {
      resultBox.replaceChildren(h('div', { class: 'notice' },
        h('b', {}, 'Missing concepts:'),
        h('ul', {}, r.missing.map((m) => h('li', {}, m))),
        h('p', { class: 'small' }, 'Create empty nodes or skip those links? Nothing is saved yet.'),
        h('div', { class: 'row' },
          h('button', { class: 'btn primary', onclick: () => doImport('create') }, 'Create nodes'),
          h('button', { class: 'btn', onclick: () => doImport('skip') }, 'Skip links'),
          h('button', { class: 'btn', onclick: () => { importResult = null; renderResult(); } }, 'Cancel'))));
      return;
    }
    resultBox.replaceChildren(h('div', { class: 'notice ok' },
      h('b', {}, 'Imported.'), r.warnings.length ? ' Warnings:' : '',
      h('ul', {}, r.warnings.map((w) => h('li', {}, w))),
      h('div', { class: 'row' }, h('button', { class: 'btn primary', onclick: () => openGraph(r.graph_id, 'map') }, 'Open'))));
  }

  root.replaceChildren(
    h('h2', {}, 'Graphs'),
    state.graphs.length
      ? h('div', { class: 'graph-list' }, state.graphs.map(graphCard))
      : h('div', { class: 'card empty' }, icon('graph', 'big'), h('div', {}, 'No graphs yet.'), h('div', { class: 'small' }, 'Create one below or import notes.')),
    h('div', { class: 'grid-2' },
      h('div', { class: 'card' }, createForm),
      h('div', { class: 'card' },
        h('h3', {}, 'Import Markdown'),
        h('label', { class: 'field' }, h('span', {}, 'Notes'), md,
          h('span', { class: 'help' }, '## Concept · requires: A, B · Q: / A:')),
        h('div', { class: 'field' }, h('span', {}, 'File'), h('div', { class: 'row' }, h('button', { type: 'button', class: 'btn small', onclick: () => file.click() }, 'Choose file'), fileName, file)),
        h('label', { class: 'field' }, h('span', {}, 'Title'), importTitle),
        h('div', { class: 'row' },
          h('button', { class: 'btn primary', onclick: () => { if (!md.value.trim()) { toast('Paste some notes', 'error'); return; } doImport('ask'); } }, 'Import'),
          h('button', { class: 'btn', onclick: () => { md.value = SAMPLE_MD; } }, 'Example')),
        resultBox)));
  renderResult();
}
