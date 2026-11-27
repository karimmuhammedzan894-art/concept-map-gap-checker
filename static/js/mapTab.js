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
    root.append(h('div', { class: 'card empty' }, 'Сначала откройте граф во вкладке «Мои графы».'));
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
    item(STATUS.strong.color, 'освоено (≥ 80%)'), item(STATUS.medium.color, 'средне'),
    item(STATUS.weak.color, 'пробел (< 60%)'), item(STATUS.unchecked.color, 'не проверено'),
    h('span', {}, h('i', { class: 'dot ring' }), 'под подозрением'),
    h('span', {}, 'размер узла = важность'));
}

function renderToolbar(bar) {
  bar.replaceChildren(...[
    h('h2', {}, state.graph.title),
    h('button', { class: 'btn' + (edit ? ' active' : ''), onclick: () => {
      edit = !edit; connect = null; renderToolbar(bar); renderSide(); } }, edit ? '✎ Редактирование: вкл' : '✎ Редактирование'),
    edit ? h('button', { class: 'btn', onclick: addNode }, '+ Узел') : null,
    edit ? h('button', { class: 'btn' + (connect ? ' active' : ''), onclick: () => {
      connect = connect ? null : { from: null }; renderToolbar(bar); renderSide(); } }, '→ Связь') : null,
    h('button', { class: 'btn' + (showOrder ? ' active' : ''), onclick: () => toggleOrder(bar) }, '№ Порядок изучения'),
    h('button', { class: 'btn', onclick: () => view.fit() }, '⤢ Вписать'),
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
    await run(() => api('POST', `/graphs/${state.graph.id}/edges`, { source: from, target: id }), 'Связь добавлена');
    renderSide();
    return;
  }
  selected = { type: 'node', id };
  renderSide();
}

// ---------- диалоги ----------
async function addNode() {
  const v = await nodeDialog('Новый узел');
  if (!v) return;
  await run(() => api('POST', `/graphs/${state.graph.id}/nodes`, v), 'Узел добавлен');
}

function nodeDialog(title, node = { title: '', description: '', importance: 3 }) {
  return modal({ title, fields: [
    { name: 'title', label: 'Название понятия', value: node.title },
    { name: 'description', label: 'Описание', type: 'textarea', value: node.description, rows: 4 },
    { name: 'importance', label: 'Важность', type: 'select', value: node.importance,
      options: [1, 2, 3, 4, 5].map((n) => ({ value: n, label: `${n}${n === 3 ? ' (по умолчанию)' : ''}` })) }],
    validate: (v) => (v.title.trim() ? null : 'Название не может быть пустым') })
    .then((v) => v && { title: v.title.trim(), description: v.description, importance: Number(v.importance) });
}

function questionDialog(q) {
  const isNew = !q;
  const initial = q || { type: 'short_answer', text: '', options: [], correct_answer: '', keywords: [] };
  const optionsText = initial.options.map((o) => (o === initial.correct_answer ? '*' : '') + o).join('\n');
  return modal({ title: isNew ? 'Новый вопрос' : 'Изменить вопрос', fields: [
    { name: 'type', label: 'Тип вопроса', type: 'select', value: initial.type,
      options: Object.entries(QTYPES).map(([value, label]) => ({ value, label })) },
    { name: 'text', label: 'Текст вопроса', type: 'textarea', value: initial.text },
    { name: 'options', label: 'Варианты ответа', type: 'textarea', rows: 4, value: optionsText,
      help: 'Каждый вариант с новой строки. Правильный отметьте звёздочкой: *верный', show: (v) => v.type === 'multiple_choice' },
    { name: 'answer', label: 'Правильный (эталонный) ответ', type: 'textarea', rows: 2, value: initial.correct_answer,
      show: (v) => v.type !== 'multiple_choice' },
    { name: 'keywords', label: 'Ключевые слова (через запятую)', value: initial.keywords.join(', '),
      help: 'Необязательно: ответ засчитается, если в нём есть все эти слова', show: (v) => v.type === 'short_answer' }],
    validate: (v) => {
      if (!v.text.trim()) return 'Введите текст вопроса';
      if (v.type === 'multiple_choice') {
        const lines = v.options.split('\n').map((s) => s.trim()).filter(Boolean);
        if (lines.length < 2) return 'Нужно минимум 2 варианта';
        if (lines.filter((l) => l.startsWith('*')).length !== 1) return 'Отметьте ровно один правильный вариант звёздочкой (*)';
        return null;
      }
      return v.answer.trim() ? null : 'Укажите правильный ответ';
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
    setSide(h('h3', {}, 'Добавление связи'),
      h('div', { class: 'hint' }, connect.from
        ? ['Пререквизит: ', h('b', {}, nodeById(connect.from).title), '. Теперь выберите понятие, которое от него зависит.']
        : 'Выберите понятие-пререквизит (то, что нужно знать сначала), затем зависимое понятие.'),
      h('p', { class: 'small muted' }, 'Если связь создаст цикл, она не добавится, а цикл подсветится красным.'));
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
    g.description ? h('p', { class: 'small' }, g.description) : null,
    h('div', { class: 'stats' },
      h('div', { class: 'stat' }, h('b', {}, g.nodes.length), 'узлов'),
      h('div', { class: 'stat' }, h('b', {}, g.edges.length), 'связей'),
      h('div', { class: 'stat' }, h('b', {}, g.questions.length), 'вопросов')),
    h('p', { class: 'small' },
      `Освоено: ${count('strong')}, средне: ${count('medium')}, пробелов: ${count('weak')}, не проверено: ${count('unchecked')}.`),
    showOrder && orderList
      ? [h('h3', {}, 'В каком порядке учить'),
         h('p', { class: 'small muted' }, 'Топологическая сортировка: сначала пререквизиты.'),
         h('ol', { class: 'order-list' }, orderList.map((n) => h('li', {}, h('a', { class: 'linklike', href: '#', onclick: (e) => { e.preventDefault(); selected = { type: 'node', id: n.id }; view.select(n.id); renderSide(); } }, n.title))))]
      : h('div', { class: 'hint' }, edit
        ? 'Режим редактирования: «+ Узел» добавляет понятие, «→ Связь» соединяет два понятия. Щёлкните по узлу или ребру, чтобы изменить или удалить.'
        : 'Щёлкните по узлу, чтобы увидеть описание, mastery и вопросы.'),
    h('div', { class: 'row', style: { marginTop: '12px' } },
      h('button', { class: 'btn primary', onclick: () => { state.quizNodeId = null; state.go('quiz'); } }, 'Начать проверку')));
}

function renderEdgePanel() {
  const a = nodeById(selected.source), b = nodeById(selected.target);
  setSide(h('h3', {}, 'Связь'),
    h('p', {}, h('b', {}, a.title), ' → ', h('b', {}, b.title)),
    h('p', { class: 'small muted' }, `Чтобы понять «${b.title}», нужно сначала понять «${a.title}».`),
    edit ? h('button', { class: 'btn danger', onclick: async () => {
      if (await run(() => api('DELETE', `/graphs/${state.graph.id}/edges/${a.id}/${b.id}`), 'Связь удалена')) { selected = null; renderSide(); }
    } }, 'Удалить связь') : h('p', { class: 'small muted' }, 'Включите режим редактирования, чтобы удалить связь.'));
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
      m.suspicion > 0.05 ? h('span', { class: 'chip', style: { background: '#f97316' } }, 'под подозрением') : null,
      h('span', { class: 'small muted' }, 'важность: ' + '★'.repeat(node.importance) + '☆'.repeat(5 - node.importance))),
    node.description ? h('p', { class: 'small', style: { whiteSpace: 'pre-wrap' } }, node.description) : h('p', { class: 'small muted' }, 'Описания нет.'),
    h('div', { class: 'stats' },
      h('div', { class: 'stat' }, h('b', {}, m.attempts_count ? pct(m.mastery) : '—'), 'mastery'),
      h('div', { class: 'stat' }, h('b', {}, m.attempts_count), 'попыток'),
      h('div', { class: 'stat' }, h('b', {}, questions.length), 'вопросов')),
    prereqs.length ? [h('div', { class: 'small muted' }, 'Нужно знать сначала:'), h('ul', { class: 'linklist' }, prereqs.map(link))] : null,
    dependents.length ? [h('div', { class: 'small muted' }, 'Нужно для:'), h('ul', { class: 'linklist' }, dependents.map(link))] : null,
    h('div', { class: 'row' },
      questions.length ? h('button', { class: 'btn primary', onclick: () => { state.quizNodeId = node.id; state.go('quiz'); } }, 'Проверить этот узел') : null,
      edit ? [
        h('button', { class: 'btn', onclick: async () => {
          const v = await nodeDialog('Изменить узел', node);
          if (v) run(() => api('PUT', `/graphs/${g.id}/nodes/${node.id}`, v), 'Сохранено');
        } }, 'Изменить'),
        h('button', { class: 'btn danger', onclick: async () => {
          if (await confirmModal(`Удалить узел «${node.title}» вместе со связями и вопросами?`, 'Удалить')) {
            selected = null; await run(() => api('DELETE', `/graphs/${g.id}/nodes/${node.id}`), 'Узел удалён');
          }
        } }, 'Удалить')] : null),
    h('h3', { style: { marginTop: '16px' } }, 'Вопросы'),
    questions.length ? h('ul', { class: 'qlist' }, questions.map((q) => h('li', {},
      h('div', { class: 'qtext' }, h('span', { class: 'chip neutral' }, QTYPES[q.type]), ' ', q.text),
      edit ? [
        h('button', { class: 'btn small', title: 'Изменить', onclick: async () => {
          const v = await questionDialog(q);
          if (v) run(() => api('PUT', `/graphs/${g.id}/questions/${q.id}`, v), 'Вопрос сохранён');
        } }, '✎'),
        h('button', { class: 'btn small danger', title: 'Удалить', onclick: async () => {
          if (await confirmModal('Удалить этот вопрос?', 'Удалить')) run(() => api('DELETE', `/graphs/${g.id}/questions/${q.id}`), 'Вопрос удалён');
        } }, '×')] : null)))
      : h('p', { class: 'small muted' }, 'Вопросов пока нет.'),
    edit ? h('button', { class: 'btn', onclick: async () => {
      const v = await questionDialog(null);
      if (v) run(() => api('POST', `/graphs/${g.id}/questions`, { ...v, node_id: node.id }), 'Вопрос добавлен');
    } }, '+ Вопрос') : null);
}
