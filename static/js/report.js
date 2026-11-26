// Вкладка «Отчёт о пробелах».
import { api } from './api.js';
import { $, h, toast, pct, confirmModal } from './ui.js';
import { state, STATUS } from './state.js';
import * as mapTab from './mapTab.js';

export async function show() {
  const root = $('#tab-report');
  root.replaceChildren();
  if (!state.graph) {
    root.append(h('div', { class: 'card empty' }, 'Сначала откройте граф во вкладке «Мои графы».'));
    return;
  }
  let r;
  try { r = await api('GET', `/graphs/${state.graph.id}/gaps`); }
  catch (e) { toast(e.message, 'error'); return; }

  const open = (id) => { mapTab.selectNode(id); state.go('map'); setTimeout(() => mapTab.selectNode(id), 50); };
  const item = (n, extra) => h('li', {},
    extra,
    h('i', { class: 'dot', style: { background: STATUS[n.status].color } }),
    h('a', { onclick: () => open(n.id) }, n.title),
    h('span', { class: 'spacer' }),
    h('span', { class: 'small muted' }, n.status === 'unchecked' ? 'не проверен' : pct(n.mastery)));
  const section = (title, hint, nodes, numbered = false, emptyText = 'Пока пусто') =>
    h('div', { class: 'card' }, h('h3', {}, title), h('p', { class: 'small muted' }, hint),
      nodes.length ? h('ul', { class: 'report-list' }, nodes.map((n, i) => item(n, numbered ? h('span', { class: 'num' }, i + 1 + '.') : null)))
                   : h('p', { class: 'small muted' }, emptyText));

  const p = r.progress;
  const noAttempts = r.weak.length === 0 && r.unchecked.length === p.total;
  root.append(
    h('div', { class: 'row' }, h('h2', { style: { margin: 0 } }, 'Отчёт о пробелах: ' + state.graph.title), h('span', { class: 'spacer' }),
      h('button', { class: 'btn primary', onclick: () => { state.quizNodeId = null; state.go('quiz'); } }, 'Продолжить проверку'),
      h('button', { class: 'btn danger', onclick: async () => {
        if (!(await confirmModal('Сбросить весь прогресс по этому графу?', 'Сбросить'))) return;
        try { await api('DELETE', `/graphs/${state.graph.id}/attempts`); toast('Прогресс сброшен', 'ok'); show(); }
        catch (e) { toast(e.message, 'error'); }
      } }, 'Сбросить прогресс')),
    h('div', { class: 'card', style: { marginTop: '14px' } },
      h('b', {}, `Освоено ${p.mastered} из ${p.total} узлов (${p.percent}%)`),
      h('div', { class: 'progress' }, h('div', { style: { width: p.percent + '%' } })),
      noAttempts ? h('p', { class: 'small muted' }, 'Вы ещё ничего не проверяли — начните проверку, и здесь появятся пробелы.') : null),
    h('div', { class: 'report-grid' },
      section('С чего начать: корневые пробелы',
        'Слабые узлы, все пререквизиты которых уже освоены.', r.root_gaps, false,
        r.weak.length ? 'Корневых пробелов нет: сначала нужно проверить или подтянуть основы слабых узлов.' : 'Пробелов не обнаружено.'),
      section('Порядок повторения', 'Слабые узлы: основы раньше зависящих от них понятий.', r.review_order, true, 'Повторять пока нечего.'),
      section('Слабые узлы', 'Проверены, но mastery ниже 60%.', r.weak, false, 'Слабых узлов нет.'),
      section('Не проверено', 'По этим узлам ещё не было попыток.', r.unchecked, false, 'Все узлы проверялись.')));
}
