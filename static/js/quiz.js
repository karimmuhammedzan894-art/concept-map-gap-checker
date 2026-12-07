// Вкладка «Проверка»: вопрос, ответ, уверенность, результат, обновление карты.
import { api } from './api.js';
import { $, h, toast, pct } from './ui.js';
import { state, STATUS, QTYPES, refreshMastery, nodeById } from './state.js';
import { createMap } from './map.js';

const CONF_LABELS = ['guess', 'unsure', 'likely', 'sure', 'certain'];
let view = null;
let session = { total: 0, correct: 0 };
let graphIdOfSession = null;

export async function show() {
  const root = $('#tab-quiz');
  if (view) { view.destroy(); view = null; }
  root.replaceChildren();
  if (!state.graph) {
    root.append(h('div', { class: 'card empty' }, 'Open a graph first.'));
    return;
  }
  if (graphIdOfSession !== state.graph.id) { session = { total: 0, correct: 0 }; graphIdOfSession = state.graph.id; }

  const left = h('div', { class: 'card' });
  const canvas = h('div', { class: 'canvas' });
  root.append(h('div', { class: 'quiz-layout' }, left,
    h('div', {}, h('div', { class: 'toolbar' }, h('h3', { style: { margin: 0 } }, 'Map')), canvas)));
  view = createMap(canvas, {});
  view.render(state.graph, state.mastery, { relayout: true });
  await loadQuestion(left);
}

function header(left) {
  return h('div', { class: 'row', style: { marginBottom: '10px' } },
    h('h2', { style: { margin: 0 } }, 'Quiz'),
    h('span', { class: 'spacer' }),
    h('span', { class: 'small muted' }, `${session.correct} / ${session.total} correct`),
    state.quizNodeId ? h('button', { class: 'btn small', onclick: () => { state.quizNodeId = null; loadQuestion(left); } }, 'All nodes') : null);
}

async function loadQuestion(left) {
  let nq;
  try {
    const q = state.quizNodeId ? `?node_id=${encodeURIComponent(state.quizNodeId)}` : '';
    nq = await api('GET', `/graphs/${state.graph.id}/next-question${q}`);
  } catch (e) {
    left.replaceChildren(header(left), h('div', { class: 'notice' }, e.message),
      h('button', { class: 'btn', onclick: () => state.go('map') }, 'Back to map'));
    return;
  }
  if (view) { view.highlight(nq.node_id); view.select(null); }
  renderQuestion(left, nq);
}

function renderQuestion(left, nq) {
  const q = nq.question;
  let confidence = null;
  let revealed = false;
  let submitted = false;

  const submitBtn = h('button', { class: 'btn primary', disabled: true }, 'Answer');
  const feedback = h('div');
  const area = h('div');

  const confButtons = [1, 2, 3, 4, 5].map((n) => h('button', { type: 'button', onclick: () => {
    if (submitted) return;
    confidence = n;
    confButtons.forEach((b, i) => b.classList.toggle('on', i + 1 === n));
    update();
  } }, String(n), h('small', {}, CONF_LABELS[n - 1])));

  let getAnswer = () => null;
  const sc = q.type === 'self_check';
  const knownBtns = [];

  function update() {
    if (sc) knownBtns.forEach((b) => { b.disabled = confidence === null || submitted; });
    else submitBtn.disabled = confidence === null || submitted || !String(getAnswer() ?? '').trim();
  }

  if (q.type === 'multiple_choice') {
    let chosen = null;
    getAnswer = () => chosen;
    area.append(h('div', { class: 'options' }, q.options.map((o) => h('label', {},
      h('input', { type: 'radio', name: 'opt', onchange: () => { chosen = o; update(); } }), h('span', {}, o)))));
  } else if (q.type === 'short_answer') {
    const input = h('input', { type: 'text', placeholder: 'Your answer', autocomplete: 'off',
      oninput: update, onkeydown: (e) => { if (e.key === 'Enter' && !submitBtn.disabled) submitBtn.click(); } });
    getAnswer = () => input.value;
    area.append(input);
    setTimeout(() => input.focus(), 0);
  } else {
    const reveal = h('div');
    const showBtn = h('button', { class: 'btn', onclick: async () => {
      try {
        const r = await api('GET', `/graphs/${state.graph.id}/questions/${q.id}/answer`);
        revealed = true;
        showBtn.remove();
        reveal.replaceChildren(h('div', { class: 'small muted' }, 'Reference answer'), h('div', { class: 'reveal' }, r.correct_answer));
        knownBtns.forEach((b) => (b.style.display = ''));
        update();
      } catch (e) { toast(e.message, 'error'); }
    } }, 'Show answer');
    area.append(h('p', { class: 'muted small' }, 'Think first, then reveal.'), showBtn, reveal);
    ['Knew it', 'Missed'].forEach((label, i) => {
      const b = h('button', { class: 'btn ' + (i === 0 ? 'primary' : ''), disabled: true, style: { display: 'none' },
        onclick: () => submit({ known: i === 0 }) }, label);
      knownBtns.push(b);
    });
  }

  async function submit(extra) {
    if (submitted) return;
    submitted = true;
    update();
    try {
      const body = { graph_id: state.graph.id, question_id: q.id, confidence, ...extra };
      if (!sc) body.answer = getAnswer();
      const r = await api('POST', '/attempts', body);
      session.total += 1; if (r.correct) session.correct += 1;
      await refreshMastery();
      if (view) { view.render(state.graph, state.mastery); view.highlight(nq.node_id); }
      showResult(r);
    } catch (e) {
      submitted = false; update();
      toast(e.message, 'error');
    }
  }

  function showResult(r) {
    const st = state.mastery[nq.node_id];
    feedback.replaceChildren(h('div', { class: 'result ' + (r.correct ? 'good' : 'bad') },
      h('b', {}, r.correct ? '✓ Correct' : '✗ Wrong'),
      sc ? null : h('div', { class: 'answer' }, 'Answer: ' + r.correct_answer),
      !r.correct && confidence >= 4 ? h('div', { class: 'small' }, 'Sure but wrong: this counts extra.') : null,
      h('div', { class: 'small', style: { marginTop: '6px' } },
        `${nq.node_title}: ${STATUS[st.status].label}, mastery ${pct(st.mastery)} (${st.attempts_count} attempts)`)),
      h('div', { class: 'row', style: { marginTop: '12px' } },
        h('button', { class: 'btn primary', onclick: () => loadQuestion(left) }, 'Next'),
        h('button', { class: 'btn', onclick: () => state.go('report') }, 'Report')));
    left.querySelector('.result button, .row button')?.focus();
    // обновим счётчик сессии в шапке
    left.firstChild.replaceWith(header(left));
  }

  submitBtn.addEventListener('click', () => submit({}));
  left.replaceChildren(
    header(left),
    h('div', { class: 'reason' }, h('b', {}, 'Why: '), nq.reason.text),
    h('div', { class: 'row' }, h('span', { class: 'chip', style: { background: STATUS[(state.mastery[nq.node_id] || {}).status || 'unchecked'].color } }, nq.node_title),
      h('span', { class: 'chip neutral' }, QTYPES[q.type])),
    h('div', { class: 'qtext-big' }, q.text),
    area,
    h('div', { class: 'confidence' }, h('div', { class: 'small', style: { fontWeight: 600, marginBottom: '4px' } }, 'How sure are you?'),
      h('div', { class: 'scale' }, confButtons)),
    h('div', { class: 'row' }, sc ? knownBtns : submitBtn),
    feedback);
}
