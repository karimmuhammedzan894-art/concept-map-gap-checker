// Вкладка «Мои графы»: список, создание, импорт и экспорт.
import { api, downloadFile } from './api.js';
import { $, h, toast, modal, confirmModal } from './ui.js';
import { state, loadGraphs, loadGraph } from './state.js';

const SAMPLE_MD = `# Моя тема
Краткое описание темы.

## Основа
Что это за понятие.
importance: 5
Q: Вопрос с коротким ответом?
A: Ответ
K: ключевое слово

## Продвинутое понятие
Описание.
requires: Основа
Q(mc): Вопрос с вариантами?
- неверный вариант
- *верный вариант
Q(self): Вопрос «сам проверь»?
A: Эталонный ответ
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
  const v = await modal({ title: 'Переименовать граф', fields: [
    { name: 'title', label: 'Название', value: g.title },
    { name: 'description', label: 'Описание', type: 'textarea', value: g.description }],
    validate: (v) => (v.title.trim() ? null : 'Название не может быть пустым') });
  if (!v) return;
  try { await api('PUT', `/graphs/${g.id}`, { title: v.title.trim(), description: v.description }); await show(); }
  catch (e) { toast(e.message, 'error'); }
}

async function deleteGraph(g) {
  if (!(await confirmModal(`Удалить граф «${g.title}» вместе с прогрессом? Это нельзя отменить.`, 'Удалить'))) return;
  try {
    await api('DELETE', `/graphs/${g.id}`);
    if (state.graph && state.graph.id === g.id) { state.graph = null; $('#current-graph').replaceChildren(); }
    toast('Граф удалён', 'ok');
    await show();
  } catch (e) { toast(e.message, 'error'); }
}

function graphCard(g) {
  return h('div', { class: 'card graph-card' },
    h('h3', {}, g.title),
    h('div', { class: 'meta' }, `Узлов: ${g.node_count} · связей: ${g.edge_count} · вопросов: ${g.question_count}`),
    g.description ? h('p', { class: 'small' }, g.description) : null,
    h('div', { class: 'row' },
      h('button', { class: 'btn primary', onclick: () => openGraph(g.id, 'map') }, 'Открыть карту'),
      h('button', { class: 'btn', onclick: () => openGraph(g.id, 'quiz') }, 'Проверка'),
      h('button', { class: 'btn', onclick: () => openGraph(g.id, 'report') }, 'Отчёт'),
      h('span', { class: 'spacer' }),
      h('button', { class: 'btn small', onclick: () => exportGraph(g, 'md') }, '.md'),
      h('button', { class: 'btn small', onclick: () => exportGraph(g, 'json') }, '.json'),
      h('button', { class: 'btn small', onclick: () => renameGraph(g) }, 'Переименовать'),
      h('button', { class: 'btn small danger', onclick: () => deleteGraph(g) }, 'Удалить')));
}

function render(root) {
  const title = h('input', { type: 'text', placeholder: 'Например: Основы баз данных' });
  const desc = h('input', { type: 'text', placeholder: 'Описание (необязательно)' });
  const createForm = h('form', { onsubmit: async (e) => {
    e.preventDefault();
    if (!title.value.trim()) { toast('Введите название графа', 'error'); return; }
    try {
      const g = await api('POST', '/graphs', { title: title.value.trim(), description: desc.value });
      toast('Граф создан: добавьте узлы на карте', 'ok');
      await openGraph(g.id, 'map');
    } catch (err) { toast(err.message, 'error'); }
  } },
    h('h3', {}, 'Новый пустой граф'),
    h('label', { class: 'field' }, h('span', {}, 'Название'), title),
    h('label', { class: 'field' }, h('span', {}, 'Описание'), desc),
    h('button', { class: 'btn primary', type: 'submit' }, 'Создать'));

  const md = h('textarea', { rows: 14, placeholder: 'Вставьте Markdown-конспект или загрузите файл .md' });
  const importTitle = h('input', { type: 'text', placeholder: 'По умолчанию — заголовок «# ...» из конспекта' });
  const file = h('input', { type: 'file', accept: '.md,.markdown,.txt', onchange: async () => {
    if (file.files[0]) md.value = await file.files[0].text();
  } });
  const resultBox = h('div');

  async function doImport(missing) {
    try {
      const r = await api('POST', '/graphs/new/import',
        { markdown: md.value, title: importTitle.value.trim() || null, missing });
      importResult = r;
      if (!r.saved) { renderResult(); return; }
      toast('Граф импортирован', 'ok');
      if (r.warnings.length) importResult = r; else importResult = null;
      await loadGraphs();
      render(root);
      if (!r.warnings.length) await openGraph(r.graph_id, 'map');
    } catch (e) {
      importResult = null;
      resultBox.replaceChildren(h('div', { class: 'notice err' }, e.message,
        e.data && e.data.cycle ? h('div', { class: 'small' }, 'Цикл: ' + e.data.cycle.join(' → ')) : null));
    }
  }

  function renderResult() {
    const r = importResult;
    if (!r) { resultBox.replaceChildren(); return; }
    if (!r.saved) {
      resultBox.replaceChildren(h('div', { class: 'notice' },
        h('b', {}, 'Некоторые понятия из requires не найдены в конспекте:'),
        h('ul', {}, r.missing.map((m) => h('li', {}, m))),
        h('p', { class: 'small' }, 'Создать для них пустые узлы или импортировать без этих связей? Граф пока не сохранён.'),
        h('div', { class: 'row' },
          h('button', { class: 'btn primary', onclick: () => doImport('create') }, 'Создать узлы'),
          h('button', { class: 'btn', onclick: () => doImport('skip') }, 'Пропустить связи'),
          h('button', { class: 'btn', onclick: () => { importResult = null; renderResult(); } }, 'Отмена'))));
      return;
    }
    resultBox.replaceChildren(h('div', { class: 'notice ok' },
      h('b', {}, 'Граф импортирован.'), r.warnings.length ? ' Предупреждения:' : '',
      h('ul', {}, r.warnings.map((w) => h('li', {}, w))),
      h('div', { class: 'row' }, h('button', { class: 'btn primary', onclick: () => openGraph(r.graph_id, 'map') }, 'Открыть карту'))));
  }

  root.replaceChildren(
    h('h2', {}, 'Мои графы'),
    state.graphs.length
      ? h('div', { class: 'graph-list' }, state.graphs.map(graphCard))
      : h('div', { class: 'card empty' }, 'Графов пока нет. Создайте пустой или импортируйте конспект.'),
    h('div', { class: 'grid-2' },
      h('div', { class: 'card' }, createForm),
      h('div', { class: 'card' },
        h('h3', {}, 'Импорт из Markdown'),
        h('label', { class: 'field' }, h('span', {}, 'Конспект'), md,
          h('span', { class: 'help' }, '## Понятие — узел; requires: A, B — пререквизиты; Q:/A: — вопросы. Формат описан в README.')),
        h('label', { class: 'field' }, h('span', {}, 'Файл .md'), file),
        h('label', { class: 'field' }, h('span', {}, 'Название графа'), importTitle),
        h('div', { class: 'row' },
          h('button', { class: 'btn primary', onclick: () => { if (!md.value.trim()) { toast('Вставьте конспект', 'error'); return; } doImport('ask'); } }, 'Импортировать'),
          h('button', { class: 'btn', onclick: () => { md.value = SAMPLE_MD; } }, 'Вставить пример')),
        resultBox)));
  renderResult();
}
