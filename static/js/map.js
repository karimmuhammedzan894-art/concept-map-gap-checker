// Компонент «карта понятий» поверх Cytoscape.js.
// Ребро A -> B: A (пререквизит) выше, B ниже (раскладка dagre, rankDir = TB).
import { STATUS } from './state.js';

let dagreReady = false;
function ensureDagre() {
  if (dagreReady) return true;
  try {
    if (window.cytoscapeDagre && window.dagre) { cytoscape.use(window.cytoscapeDagre); }
  } catch (_) { /* уже зарегистрирован */ }
  dagreReady = !!window.dagre;
  return dagreReady;
}

export function createMap(container, { onNode, onEdge, onBackground } = {}) {
  const cy = cytoscape({
    container,
    elements: [],
    minZoom: 0.2, maxZoom: 2.5, wheelSensitivity: 0.3,
    style: [
      { selector: 'node', style: {
        'background-color': 'data(color)', 'width': 'data(size)', 'height': 'data(size)',
        'label': 'data(label)', 'font-size': 12, 'color': '#1f2430',
        'text-valign': 'bottom', 'text-margin-y': 5, 'text-wrap': 'wrap', 'text-max-width': 110,
        'border-width': 2, 'border-color': '#ffffff', 'overlay-opacity': 0 } },
      { selector: 'node[?suspicion]', style: { 'border-width': 4, 'border-color': '#f97316', 'border-style': 'dashed' } },
      { selector: 'node.current', style: { 'border-width': 5, 'border-color': '#2563eb', 'border-style': 'solid' } },
      { selector: 'node:selected', style: { 'border-width': 4, 'border-color': '#2563eb', 'border-style': 'solid' } },
      { selector: 'edge', style: {
        'width': 2, 'line-color': '#9aa3b2', 'target-arrow-color': '#9aa3b2',
        'target-arrow-shape': 'triangle', 'curve-style': 'bezier', 'arrow-scale': 1.1 } },
      { selector: 'edge:selected', style: { 'line-color': '#2563eb', 'target-arrow-color': '#2563eb', 'width': 3 } },
      { selector: '.cycle', style: { 'line-color': '#d9534f', 'target-arrow-color': '#d9534f', 'width': 4,
                                    'border-color': '#d9534f', 'border-width': 5 } },
    ],
  });

  cy.on('tap', 'node', (e) => onNode && onNode(e.target.id()));
  cy.on('tap', 'edge', (e) => onEdge && onEdge({ source: e.target.data('source'), target: e.target.data('target') }));
  cy.on('tap', (e) => { if (e.target === cy && onBackground) onBackground(); });

  let signature = null;

  function runLayout() {
    const dagre = ensureDagre();
    const opts = dagre
      ? { name: 'dagre', rankDir: 'TB', nodeSep: 30, rankSep: 75, animate: false, fit: true, padding: 30 }
      : { name: 'breadthfirst', directed: true, spacingFactor: 1.2, animate: false, fit: true, padding: 30 };
    cy.layout(opts).run();
  }

  return {
    cy,
    // order — необязательный словарь {node_id: номер} для режима «порядок изучения»
    render(graph, mastery, { order = null, relayout = false } = {}) {
      const nodes = graph.nodes.map((n) => {
        const m = mastery[n.id] || { status: 'unchecked', suspicion: 0 };
        return { data: {
          id: n.id,
          label: (order && order[n.id] ? order[n.id] + '. ' : '') + n.title,
          color: STATUS[m.status].color,
          size: 24 + n.importance * 7,
          suspicion: m.suspicion > 0.05 ? 1 : 0,
        } };
      });
      const edges = graph.edges.map((e) => ({ data: { id: e.source + '>' + e.target, source: e.source, target: e.target } }));
      const sig = JSON.stringify([graph.nodes.map((n) => n.id), graph.edges.map((e) => e.source + e.target)]);
      if (sig === signature && !relayout) {           // структура та же — только обновляем цвета и подписи
        nodes.forEach((n) => cy.getElementById(n.data.id).data(n.data));
        return;
      }
      signature = sig;
      cy.elements().remove();
      cy.add([...nodes, ...edges]);
      runLayout();
    },
    select(id) { cy.elements().unselect(); if (id) cy.getElementById(id).select(); },
    selectEdge(source, target) { cy.elements().unselect(); cy.getElementById(source + '>' + target).select(); },
    highlight(id) { cy.nodes().removeClass('current'); if (id) cy.getElementById(id).addClass('current'); },
    flashCycle(ids) {                                 // подсветить найденный цикл красным на 3 секунды
      const els = cy.collection();
      ids.forEach((id, i) => {
        els.merge(cy.getElementById(id));
        if (i > 0) els.merge(cy.getElementById(ids[i - 1] + '>' + id));
      });
      els.addClass('cycle');
      setTimeout(() => els.removeClass('cycle'), 3000);
    },
    fit() { cy.resize(); cy.fit(undefined, 30); },
    destroy() { cy.destroy(); },
  };
}
