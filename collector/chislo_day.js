// Выбирает «Число дня» и пишет data/chislo.json: {updated, today, history[]}.
// Код выбора — collector/chislo.js, тот же, что вшит в главную bulkacapital.ru (держать одинаковым).
// Запуск из корня репозитория: node collector/chislo_day.js
global.window = global;
require(__dirname + '/chislo.js');
const fs = require('fs');
const L = k => { try { return JSON.parse(fs.readFileSync('data/' + k + '.json', 'utf8')); } catch (e) { return null; } };
const D = {};
for (const k of ['curve', 'indices', 'fx', 'shares', 'dividends', 'futures', 'dohod', 'cpi']) D[k] = L(k);
const old = L('chislo') || { history: [] };
const tm = new Date(Date.now() + 108e5).toISOString().slice(0, 10);
const p = pickNumberDay(numberCandidates(D), old);
const today = { date: tm, id: p.id, big: p.big, cap: p.cap, href: p.href };
const history = (old.history || []).filter(h => h.date !== tm).concat(today)
  .sort((a, b) => (a.date < b.date ? -1 : 1)).slice(-30);
fs.writeFileSync('data/chislo.json', JSON.stringify({ updated: tm, today, history }, null, 1) + '\n');
console.log('Число дня ' + tm + ': ' + p.id + ' ' + p.big + ' — ' + p.cap);
