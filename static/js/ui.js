// Мелкие помощники для интерфейса. Весь пользовательский текст вставляется
// через textContent (функция h), поэтому HTML-инъекции невозможны.

export function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else if (k === 'style' && typeof v === 'object') Object.assign(el.style, v);
    else if (['value', 'checked', 'disabled', 'selected'].includes(k)) el[k] = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  const add = (c) => {
    if (c === null || c === undefined || c === false) return;
    if (Array.isArray(c)) c.forEach(add);
    else el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  };
  children.forEach(add);
  return el;
}

export const $ = (sel, root = document) => root.querySelector(sel);

export function toast(message, kind = '') {
  const el = h('div', { class: 'toast ' + kind }, message);
  $('#toasts').append(el);
  setTimeout(() => el.remove(), kind === 'error' ? 7000 : 3500);
}

// Универсальное модальное окно с формой.
// fields: [{name, label, type: text|textarea|number|select, value, options, help, rows, show(values)}]
// validate(values) -> строка с ошибкой или null. Возвращает Promise<values | null>.
export function modal({ title, text, fields = [], okText = 'Save', danger = false, validate }) {
  return new Promise((resolve) => {
    const inputs = {};
    const wrappers = {};
    const err = h('div', { class: 'err-text' });
    const values = () => Object.fromEntries(fields.map((f) => [f.name, inputs[f.name].value]));
    const refreshVisibility = () => {
      const v = values();
      fields.forEach((f) => { if (f.show) wrappers[f.name].style.display = f.show(v) ? '' : 'none'; });
    };
    const close = (result) => { backdrop.remove(); document.removeEventListener('keydown', onKey); resolve(result); };
    const onKey = (e) => { if (e.key === 'Escape') close(null); };

    const form = h('form', { onsubmit: (e) => {
      e.preventDefault();
      const v = values();
      const problem = validate ? validate(v) : null;
      if (problem) { err.textContent = problem; return; }
      close(v);
    } },
      h('h3', {}, title),
      text ? h('p', { class: 'muted' }, text) : null,
      fields.map((f) => {
        let input;
        if (f.type === 'textarea') input = h('textarea', { rows: f.rows || 3 }, f.value ?? '');
        else if (f.type === 'select') input = h('select', {}, f.options.map((o) =>
          h('option', { value: o.value, selected: String(o.value) === String(f.value) }, o.label)));
        else input = h('input', { type: f.type || 'text', value: f.value ?? '' });
        input.addEventListener('input', refreshVisibility);
        input.addEventListener('change', refreshVisibility);
        inputs[f.name] = input;
        wrappers[f.name] = h('label', { class: 'field' }, h('span', {}, f.label), input,
          f.help ? h('span', { class: 'help' }, f.help) : null);
        return wrappers[f.name];
      }),
      err,
      h('div', { class: 'actions' },
        h('button', { type: 'button', class: 'btn', onclick: () => close(null) }, 'Cancel'),
        h('button', { type: 'submit', class: 'btn ' + (danger ? 'danger' : 'primary') }, okText)),
    );
    const backdrop = h('div', { class: 'backdrop', onmousedown: (e) => { if (e.target === backdrop) close(null); } },
      h('div', { class: 'modal' }, form));
    document.body.append(backdrop);
    document.addEventListener('keydown', onKey);
    refreshVisibility();
    const first = Object.values(inputs)[0];
    (first || form.querySelector('button[type=submit]')).focus();
  });
}

export async function confirmModal(text, okText = 'Yes', danger = true) {
  return (await modal({ title: 'Confirm', text, okText, danger })) !== null;
}

export function pct(x) { return Math.round(x * 100) + '%'; }

// Встроенные SVG-иконки (статичные строки, пользовательского текста внутри нет).
const ICONS = {
  check: '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.8 2.8L16 9.5"/>',
  cross: '<circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
  graph: '<circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="M8.2 10.8l7.6-3.6M8.2 13.2l7.6 3.6"/>',
};
export function icon(name, cls = 'icon') {
  const t = document.createElement('template');
  t.innerHTML = `<svg class="icon ${cls === 'icon' ? '' : cls}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;
  return t.content.firstChild;
}
