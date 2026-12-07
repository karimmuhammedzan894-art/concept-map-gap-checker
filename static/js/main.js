// Точка входа: переключение вкладок.
import { $, toast } from './ui.js';
import { state } from './state.js';
import * as graphs from './graphs.js';
import * as mapTab from './mapTab.js';
import * as quiz from './quiz.js';
import * as report from './report.js';
import * as explain from './explain.js';

const tabs = { graphs, map: mapTab, quiz, report, explain };

async function go(name) {
  document.querySelectorAll('.tab').forEach((b) => b.classList.toggle('active', b.dataset.tab === name));
  document.querySelectorAll('.tab-pane').forEach((p) => p.classList.toggle('active', p.id === 'tab-' + name));
  try { await tabs[name].show(); } catch (e) { console.error(e); toast(e.message || String(e), 'error'); }
}
state.go = go;

document.querySelectorAll('.tab').forEach((b) => b.addEventListener('click', () => go(b.dataset.tab)));

go('graphs');
