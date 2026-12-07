// Вкладка «Отчёт о пробелах».
import { api } from './api.js';
import { $, h, toast, pct, confirmModal } from './ui.js';
import { state, STATUS } from './state.js';
import * as mapTab from './mapTab.js';

export async function show() {
  const root = $('#tab-report');
  root.replaceChildren();
  if (!state.graph) {
    root.append(h('div', { class: 'card empty' }, 'Open a graph first.'));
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
    h('span', { class: 'small muted' }, n.status === 'unchecked' ? 'unchecked' : pct(n.mastery)));
  const section = (title, hint, nodes, numbered = false, emptyText = 'Nothing here') =>
    h('div', { class: 'card' }, h('h3', {}, title), h('p', { class: 'small muted' }, hint),
      nodes.length ? h('ul', { class: 'report-list' }, nodes.map((n, i) => item(n, numbered ? h('span', { class: 'num' }, i + 1 + '.') : null)))
                   : h('p', { class: 'small muted' }, emptyText));

  const p = r.progress;
  const noAttempts = r.weak.length === 0 && r.unchecked.length === p.total;
  root.append(
    h('div', { class: 'row' }, h('h2', { style: { margin: 0 } }, 'Report: ' + state.graph.title), h('span', { class: 'spacer' }),
      h('button', { class: 'btn primary', onclick: () => { state.quizNodeId = null; state.go('quiz'); } }, 'Continue quiz'),
      h('button', { class: 'btn danger', onclick: async () => {
        if (!(await confirmModal('Reset all progress for this graph?', 'Reset'))) return;
        try { await api('DELETE', `/graphs/${state.graph.id}/attempts`); toast('Progress reset', 'ok'); show(); }
        catch (e) { toast(e.message, 'error'); }
      } }, 'Reset progress')),
    h('div', { class: 'card', style: { marginTop: '14px' } },
      h('div', { class: 'big-progress' },
        h('div', {}, h('div', { class: 'num' }, p.percent + '%'), h('div', { class: 'muted small' }, `${p.mastered} of ${p.total} mastered`)),
        h('div', { class: 'progress', style: { flex: 1 }, role: 'img', 'aria-label': 'Mastered' }, h('div', { style: { width: p.percent + '%' } }))),
      noAttempts ? h('p', { class: 'small muted' }, 'Take a quiz to see gaps here.') : null),
    h('div', { class: 'report-grid' },
      section('Start here',
        'Weak nodes whose prerequisites are solid.', r.root_gaps, false,
        r.weak.length ? 'None. Check or fix prerequisites first.' : 'No gaps.'),
      section('Review order', 'Basics before what depends on them.', r.review_order, true, 'Nothing to review.'),
      section('Weak nodes', 'Checked, mastery below 60%.', r.weak, false, 'No weak nodes.'),
      section('Unchecked', 'No attempts yet.', r.unchecked, false, 'All nodes checked.')));
}
