const $ = i => document.getElementById(i), COL = {[D.roles.current]: '#f47230', [D.roles.recommended]: '#00a383', [D.roles.candidate]: '#2a6fdb'}, GREY = '#6b7a94', colorOf = k => COL[k] ?? GREY, ruleName = k => D.register[k].name;
const pc = (v, d) => v == null || !isFinite(v) ? '–' : (100 * v).toFixed(typeof d == 'number' ? d : 1).replace('-', '−') + '%', nf = v => Math.round(v).toLocaleString('en-US').replace('-', '−'), f1 = v => v == null || !isFinite(v) ? '–' : v.toFixed(1);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
const T = (x, y, s, a = 'middle', c = '') => `<text x="${x}" y="${y}" text-anchor="${a}" class="${c}">${s}</text>`;
const line = (x1, y1, x2, y2, c = '#d5dce8', e = '') => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${c}" ${e}/>`;
const width = id => Math.max(280, Math.min(1032, $(id).clientWidth || 1032));
const put = (id, w, h, body, label) => $(id).innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(label)}">${body}</svg>`;
// Wilson range: stays inside 0 to 100% and works for small groups
const wilson = (k, n) => { if (!n) return [null, null]; const z = 1.96, p = k / n, d = 1 + z * z / n, m = p + z * z / (2 * n), s = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return [(m - s) / d, (m + s) / d] };
const MONTH = m => ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+m.slice(5, 7) - 1] + ' ' + m.slice(0, 4);
const stateName = s => D.map[s] ? D.map[s].name : s;

function save(name, head, rows) {
  const q = v => /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : v ?? '';
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([[head, ...rows].map(r => r.map(q).join(',')).join('\n') + '\n'], {type: 'text/csv'}));
  a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// A table that sorts by any column. cols: [title, value(row), show(value,row), isText]
function table(id, cols, rows, o = {}) {
  const st = table.state[id] ??= {by: o.by ?? 0, down: o.down ?? true};
  const val = cols[st.by][1], sorted = o.fixed ? rows : [...rows].sort((a, b) => { const x = val(a), y = val(b), r = typeof x === 'string' ? x.localeCompare(y) : (x ?? -1e9) - (y ?? -1e9); return st.down ? -r : r });
  const shown = o.limit ? sorted.slice(0, o.limit) : sorted;
  $(id).innerHTML = `<table><thead><tr>${cols.map((c, i) => `<th scope="col" class="${c[3] ? 't' : ''}" ${o.fixed ? '' : `aria-sort="${st.by == i ? st.down ? 'descending' : 'ascending' : 'none'}"`}>${o.fixed ? c[0] : `<button data-i="${i}">${c[0]}${st.by == i ? st.down ? ' ↓' : ' ↑' : ''}</button>`}</th>`).join('')}</tr></thead><tbody>${shown.map((r, i) => `<tr data-r="${i}" class="${o.pick ? 'go' : ''} ${o.on?.(r) ? 'on' : ''}">${cols.map((c, j) => { const v = c[1](r), s = c[2] ? c[2](v, r) : esc(v); return `<td class="${c[3] ? 't' : ''}">${o.pick && j == 0 ? `<button>${s}</button>` : s}</td>` }).join('')}</tr>`).join('')}</tbody></table>`;
  $(id).onclick = e => { const b = e.target.closest('th button'), r = e.target.closest('tr[data-r]'); if (b) { const i = +b.dataset.i; if (st.by == i) st.down = !st.down; else { st.by = i; st.down = typeof cols[i][1](rows[0] ?? {}) !== 'string' } table(id, cols, rows, o); $(id).querySelector(`th button[data-i="${i}"]`)?.focus() } else if (r && o.pick) o.pick(shown[+r.dataset.r]) };
  return sorted;
}
table.state = {};

// Horizontal bars, one or two per row
function bars(id, rows, o) {
  const w = width(id), left = o.left ?? 130, two = rows[0].v.length > 1, h = two ? 42 : 32, max = o.max ?? Math.max(...rows.flatMap(r => r.v)) * 1.02, x = v => v / max * (w - left - 62); let s = '';
  rows.forEach((r, i) => { const y = i * h + 2; s += T(0, y + (two ? 22 : 17), esc(r.name), 'start'); r.v.forEach((v, j) => { const b = two ? 15 : 22; s += `<rect x="${left}" y="${y + j * (b + 2)}" width="${Math.max(1, x(v))}" height="${b}" rx="2" fill="${(r.c ?? o.c)[j]}" data-t="${esc(r.t?.[j] ?? '')}"/>` + T(left + 6 + x(v), y + j * (b + 2) + (two ? 12 : 16), o.f(v), 'start') }) });
  put(id, w, rows.length * h, s, o.label);
}

// Line chart over weeks or months
function lines(id, n, series, o) {
  const w = width(id), h = o.h ?? 260, L = 42, B = h - 30, max = o.max, X = i => L + (n < 2 ? .5 : i / (n - 1)) * (w - L - 10), Y = v => B - v / max * (B - 16); let s = '';
  for (const [a, b] of o.shade ?? []) s += `<rect x="${X(a)}" y="16" width="${Math.max(3, X(b) - X(a))}" height="${B - 16}" fill="#fff3c4"/>`;
  o.ticks.forEach(v => s += line(L, Y(v), w, Y(v)) + T(L - 8, Y(v) + 5, o.fy(v), 'end', 's'));
  const step = Math.ceil(n / Math.max(2, Math.floor((w - L) / 92)));
  for (let i = 0; i < n; i += step) s += T(X(i), h - 6, o.fx(i), i == 0 ? 'start' : X(i) > w - 45 ? 'end' : 'middle', 's');
  for (const m of o.marks ?? []) { const near = X(m.i) > w - 190; s += line(X(m.i), 16, X(m.i), B, '#10264f', 'stroke-dasharray="4 4"') + T(X(m.i) + (near ? -6 : 6), 12, m.t, near ? 'end' : 'start') }
  for (const l of series) { let d = '', pen = false; l.v.forEach((v, i) => { if (v == null) { pen = false; return } d += (pen ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(Math.min(v, max)).toFixed(1); pen = true }); s += `<path d="${d}" fill="none" stroke="${l.c}" stroke-width="2.5" ${l.dash ? 'stroke-dasharray="5 4"' : ''}/>`; if (n == 1 && l.v[0] != null) s += `<circle cx="${X(0)}" cy="${Y(l.v[0])}" r="4" fill="${l.c}"/>` }
  for (let i = 0; i < n; i++) s += `<rect x="${X(i) - (w - L) / n / 2}" y="16" width="${(w - L) / n}" height="${B - 16}" fill="transparent" data-t="${esc(o.tip(i))}"/>`;
  put(id, w, h, s, o.label);
}

/* ---------- story ---------- */
function hist() {
  const W = width('hist'), H = W < 620 ? 240 : 290, b = H - 34, mx = Math.max(...D.hist.map(d => d.orders)), bw = W / 51, x = d => (d + 30) * bw, small = W < 620; let s = '';
  D.hist.forEach(d => { const h = d.orders / mx * (b - 46), k = d.days_after_promise; s += `<rect x="${x(k) + .8}" y="${b - h}" width="${bw - 1.6}" height="${h}" fill="${k > 0 ? '#b3261e' : '#10264f'}"/><rect x="${x(k)}" y="30" width="${bw}" height="${b - 30}" fill="transparent" data-t="${nf(d.orders)} orders, ${k == 0 ? 'on the promised day' : Math.abs(k) + (k == -30 || k == 20 ? ' or more' : '') + ' days ' + (k < 0 ? 'early' : 'late')}"/>` });
  const px = x(1); s += line(px, 24, px, b, '#10264f', 'stroke-width="2"') + T(px - 8, 20, 'On time or early', 'end') + T(px + 8, 20, small ? 'Late' : 'Late: [[late]]', 'start');
  [-30, -20, -10, 0, 10, 20].forEach(k => s += T(k == -30 ? 0 : k == 20 ? W : x(k) + bw / 2, H - 12, k == 0 ? 'promised' : Math.abs(k) + (Math.abs(k) == 30 || k == 20 ? '+' : '') + (small ? '' : k < 0 ? ' days early' : ' days late'), k == -30 ? 'start' : k == 20 ? 'end' : 'middle'));
  put('hist', W, H, s, 'Orders by days before or after the promised date');
}
const signed = (v, d = 1) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(d);
// Scatter of rules: days against late orders. Used in the story and in the decision center.
function scatter(id, rows, o = {}) {
  const w = width(id), small = w < 620, h = small ? 330 : 390, L = 44, B = h - 48, lo = Math.floor(Math.min(...rows.map(r => r.promised_days)) - 1), hi = Math.ceil(Math.max(...rows.map(r => r.promised_days)) + (small ? 2 : 1.4)), top = Math.max(.1, Math.ceil(Math.max(...rows.map(r => r.late)) * 50 + .4) / 50), X = v => L + (v - lo) / (hi - lo) * (w - L - 14), Y = v => B - v / top * (B - 16); let s = '';
  for (let v = 0; v <= top + 1e-9; v += .02) s += line(L, Y(v), w, Y(v)) + T(L - 8, Y(v) + 5, pc(v, 0), 'end', 's'); for (let v = lo; v <= hi; v++) if (!small || v % 2 == 0) s += T(X(v), B + 20, v, 'middle', 's');
  s += T((L + w) / 2, h - 6, 'Average days promised', 'middle', 's') + T(L, 10, 'Orders late', 'start', 's');
  if (o.limit != null && o.limit <= top) s += line(L, Y(o.limit), w, Y(o.limit), '#10264f', 'stroke-dasharray="4 4"') + T(w, Y(o.limit) - 6, 'Your limit', 'end');
  if (o.front) s += `<polyline points="${[...o.front].sort((a, b) => a.promised_days - b.promised_days).map(r => X(r.promised_days) + ',' + Y(r.late)).join(' ')}" fill="none" stroke="#10264f" stroke-width="1.5"/>`;
  const placed = [];
  rows.forEach(r => { const x = X(r.promised_days), y = Y(r.late), c = colorOf(r.key), hollow = o.front && !o.front.includes(r), t = `${ruleName(r.key)}: ${f1(r.promised_days)} days, ${pc(r.late)} late (95% range ${pc(r.late_ci[0])} to ${pc(r.late_ci[1])})`;
    s += `<circle cx="${x}" cy="${y}" r="${COL[r.key] ? 9 : 7}" fill="${hollow && !COL[r.key] ? '#fff' : c}" stroke="${hollow && !COL[r.key] ? '#9aa6ba' : '#fff'}" stroke-width="2"/><circle cx="${x}" cy="${y}" r="18" fill="transparent" data-t="${esc(t)}"/>`; placed.push([x - 9, y - 9, x + 9, y + 9]) });
  [...rows].sort((a, b) => !!COL[b.key] - !!COL[a.key]).forEach(r => { const x = X(r.promised_days), y = Y(r.late), n = D.register[r.key].short, wd = n.length * 7.6;
    for (const [dx, dy, a] of [[12, -9, 'start'], [12, 18, 'start'], [-12, -9, 'end'], [-12, 18, 'end'], [13, 5, 'start'], [-13, 5, 'end'], [0, -16, 'middle'], [0, 27, 'middle']]) { const x0 = x + dx - (a == 'end' ? wd : a == 'middle' ? wd / 2 : 0), b = [x0, y + dy - 12, x0 + wd, y + dy + 3]; if (b[0] < L || b[2] > w || b[3] > B || b[1] < 14 || placed.some(p => p[0] < b[2] && p[2] > b[0] && p[1] < b[3] && p[3] > b[1])) continue; placed.push(b); s += T(x + dx, y + dy, n, a); return } });
  put(id, w, h, s, 'Average days promised against late orders for each rule. The table below has the same numbers.');
}
function rules() {
  const w = $('rw').value, all = D.tables[w], win = D.windows[w], g = k => all.find(r => r.key == k), R = D.roles;
  scatter('rules', all.filter(r => D.register[r.key].main));
  $('rulesnote').textContent = `${nf(win.orders)} orders in ${win.weeks} weeks. ${[R.current, R.recommended, R.candidate].map(k => `${ruleName(k)}: ${f1(g(k).promised_days)} days, ${pc(g(k).late)} late (95% range ${pc(g(k).late_ci[0])} to ${pc(g(k).late_ci[1])})`).join('. ')}.`;
  table('ruletable', [['Rule', r => ruleName(r.key), null, 1], ['Role', r => D.register[r.key].purpose, null, 1], ['Days promised', r => r.promised_days, f1], ['Late', r => r.late, pc], ['95% range', r => r.late_ci[0], (v, r) => `${pc(r.late_ci[0])} to ${pc(r.late_ci[1])}`], ['Pinball loss', r => r.pinball, v => v.toFixed(2)], ['Severe', r => r.severe, pc], ['Days late when late', r => r.days_late_when_late, f1], ['Worst month', r => r.worst_month_late, pc], ['Meets [[target]] in redraws', r => r.draws_meeting_target, v => pc(v, 0)]], all, {by: 5, down: false, on: r => r.key == R.recommended});
}
function changes() {
  const t = D.transitions.all.find(x => x.rule == $('tr').value), m = t.matrix;
  bars('days', [{name: 'Promise now', v: [t.original_days], c: ['#f47230']}, {name: 'New promise', v: [t.revised_days], c: ['#00a383']}, {name: 'Actual delivery', v: [t.actual_days], c: ['#10264f']}, {name: 'Buffer now', v: [t.buffer_before], c: ['#8290a8']}, {name: 'New buffer', v: [t.buffer_after], c: ['#8290a8']}], {left: 130, f: f1, label: 'Average days: promise now, new promise, actual delivery and buffer'});
  $('matrix').innerHTML = `<table><thead><tr><th scope="col">Today</th><th scope="col">On time after</th><th scope="col">Late after</th></tr></thead><tbody><tr><th scope="row">On time</th><td>${nf(m.on_time_to_on_time)}</td><td>${nf(m.on_time_to_late)}</td></tr><tr><th scope="row">Late</th><td>${nf(m.late_to_on_time)}</td><td>${nf(m.late_to_late)}</td></tr></tbody></table>`;
  $('matrixnote').textContent = `${pc(t.extended, 0)} of dates get longer, ${pc(t.shortened, 0)} shorter, ${pc(t.unchanged, 0)} stay. ${nf(m.late_to_on_time)} promises are rescued and ${nf(m.on_time_to_late)} new ones are missed. Orders over 7 days late go from ${nf(t.severe_before)} to ${nf(t.severe_after)}. ${pc(t.on_time_parcels_given_longer_dates, 0)} of all orders were on time anyway and still get a longer date.`;
}
function evidence() {
  const E = D.evidence, R = D.tables;
  table('choice', [['Orders bought', x => x.period, null, 1], ['Orders', x => x.orders, nf], ...['0', '1', '2', '3', '5'].map(k => [k == '0' ? 'Late today' : '+' + k, x => x.late[k], pc]), ['Rule picks', x => x.chosen, v => v == null ? 'No eligible number' : '+' + v]], E.periods, {fixed: 1});
  const W = ['all', 'early', 'middle', 'final'], cell = (d, l) => `${pc(l)}<br><span class="note">${f1(d)} days</span>`, row = k => W.map(w => { const r = R[w].find(v => v.key == k); return [r.promised_days, r.late] });
  table('temporary', [['Rule', x => x[0], null, 1], ...['All months', 'Before 15 Jan', '15 Jan to 28 Feb', 'Mar to Jul'].map((n, i) => [n, x => x[1][i][1], (v, x) => cell(...x[1][i])])], [[ruleName(D.roles.current), row(D.roles.current)], [ruleName(D.roles.recommended) + ', all year', row(D.roles.recommended)], ...E.temporary.rules.map(r => [`Plus ${r.days_in_alarm} days, only while the alarm is on`, W.map(w => [r[w].promised_days, r[w].late])])], {fixed: 1});
}
function byMonth() {
  const g = k => D.tables.all.find(r => r.key == k).months, a = g(D.roles.current), b = g(D.roles.alone), c = g(D.roles.candidate);
  lines('bymonth', a.length, [{v: a.map(x => x[1]), c: '#f47230'}, {v: b.map(x => x[1]), c: GREY}, {v: c.map(x => x[1]), c: '#2a6fdb'}], {max: .24, ticks: [0, .08, .16, .24], fy: v => pc(v, 0), fx: i => MONTH(a[i][0]), tip: i => `${MONTH(a[i][0])}: Olist ${pc(a[i][1])} late with ${f1(a[i][2])} days, model alone ${pc(b[i][1])} with ${f1(b[i][2])}, extend only ${pc(c[i][1])} with ${f1(c[i][2])}`, label: 'Late rate by month for three rules'});
}
const at = (c, l) => { c = [...c].sort((a, b) => a.late - b.late); if (l < c[0].late || l > c.at(-1).late) return null; for (let i = 1; i < c.length; i++) if (l <= c[i].late) { const a = c[i - 1], b = c[i]; return b.late == a.late ? a.days : a.days + (b.days - a.days) * (l - a.late) / (b.late - a.late) } };
function curve() {
  const l = +$('r').value / 100, W = width('curve'), H = W < 620 ? 290 : 340, L = 40, B = H - 48, X = v => L + (v - .02) / .14 * (W - L - 12), Y = v => B - (v - 14) / 22 * (B - 14), c3 = {olist: '#f47230', state: '#00a383', model: '#2a6fdb'}; let s = '';
  [15, 20, 25, 30, 35].forEach(v => s += line(L, Y(v), W, Y(v)) + T(L - 8, Y(v) + 5, v, 'end', 's')); (W < 620 ? [.04, .08, .12, .16] : [.02, .04, .06, .08, .1, .12, .14, .16]).forEach(v => s += T(X(v) - (v == .16 ? 10 : 0), B + 20, pc(v, 0), 'middle', 's'));
  s += T((L + W) / 2, H - 6, 'Orders late', 'middle', 's') + T(L, 8, 'Average days promised', 'start', 's') + line(X(l), 14, X(l), B, '#10264f', 'stroke-dasharray="4 4"');
  for (const n of ['olist', 'state', 'model']) { const p = []; for (let v = .02; v <= .1601; v += .001) { const d = at(D.curves[n], v); if (d != null && d <= 36) p.push(X(v).toFixed(1) + ',' + Y(d).toFixed(1)) } s += `<polyline points="${p.join(' ')}" fill="none" stroke="${c3[n]}" stroke-width="2.5"/>`; const d = at(D.curves[n], l); if (d != null && d <= 36) s += `<circle cx="${X(l)}" cy="${Y(d)}" r="5" fill="${c3[n]}" stroke="#fff" stroke-width="2"/>` }
  const o = D.olist; s += `<circle cx="${X(o.late)}" cy="${Y(o.days)}" r="8" fill="none" stroke="#10264f" stroke-width="2"/>` + T(X(o.late) + 12, Y(o.days) - 10, 'What Olist did', 'start');
  put('curve', W, H, s, 'Average days promised against share of late orders for three methods, in hindsight');
  $('rv').textContent = pc(l); $('out').innerHTML = [['model', 'Model'], ['state', 'Table by state'], ['olist', "Olist's dates, moved"]].map(([k, n]) => { const d = at(D.curves[k], l); return `<div><b>${d == null ? '–' : d.toFixed(1)}</b><span>${d == null ? 'not measured at this rate' : 'days promised'}<br>${n}</span></div>` }).join('');
}
function slow() {
  const d = D.slow.weekly_by_promised_date, i = d.findIndex(x => x.week == '2018-03-12');
  lines('due', d.length, [{v: d.map(x => x.late), c: '#b3261e'}], {max: .3, ticks: [0, .1, .2, .3], fy: v => pc(v, 0), fx: k => MONTH(d[k].week), marks: [{i, t: 'Postal strike begins'}], tip: k => `Week of ${d[k].week}: ${pc(d[k].late)} of ${nf(d[k].orders)} orders late`, label: 'Late rate by week of the promised date, October 2017 to July 2018'});
  bars('whatif', [{name: 'As it happened', v: [D.slow.slow.late], c: ['#b3261e']}, {name: 'Promises as before', v: [D.slow.ifPromised]}, {name: 'Parcels as before', v: [D.slow.ifMoved]}, {name: 'January', v: [D.slow.before.late], c: ['#8290a8']}], {c: ['#2a6fdb'], left: 146, f: pc, label: 'Late rate as it happened and in two what-if cases'});
  bars('slowstates', D.slow.groups.filter(g => g.kind == 'Customer state').map(g => ({name: stateName(g.name), v: [g.late_before, g.late_slow], t: ['January', `${nf(g.orders)} orders, ${pc(g.share_of_late, 0)} of late orders`]})), {c: ['#8290a8', '#b3261e'], left: 146, f: v => pc(v, 0), label: 'Late rate by state before and during the slow weeks'});
  const m = D.monitor.filter(x => x.monday <= '2018-07-30'), sh = []; m.forEach((x, k) => { if (x.alarm) sh.length && sh.at(-1)[1] == k - 1 ? sh.at(-1)[1] = k : sh.push([k, k]) });
  lines('monitor', m.length, [{v: m.map(x => x.usual), c: '#8290a8', dash: 1}, {v: m.map(x => x.share), c: '#2a6fdb'}], {max: .8, ticks: [0, .2, .4, .6, .8], fy: v => pc(v, 0), fx: k => MONTH(m[k].monday), shade: sh.map(([a, b]) => [Math.max(0, a - .5), Math.min(m.length - 1, b + .5)]), tip: k => `Monday ${m[k].monday}: ${pc(m[k].share, 0)} missed the middle date, usual ${pc(m[k].usual, 0)}${m[k].alarm ? '. Alarm on' : ''}`, label: 'Share of parcels that missed their predicted middle date each week, against the usual level'});
  $('monitor').insertAdjacentHTML('afterbegin', '<div class="key"><span><i style="background:#2a6fdb"></i>Parcels past their middle date</span><span><i style="background:#8290a8"></i>Usual level</span><span><i style="background:#fff3c4;outline:1px solid #d9c56a"></i>Alarm on</span></div>');
}
const RAMP = ['#dce8fa', '#a9c6f2', '#6f9fe6', '#2a6fdb', '#123f8c'];
function geo() {
  const k = $('mapmetric').value, S = Object.fromEntries(D.regions.states.map(s => [s.state, s])), R = Object.fromEntries(D.stateRules[D.roles.candidate].map(s => [s.state, s])), days = k == 'actual' || k == 'extension';
  const get = s => k == 'late' || k == 'actual' ? S[s]?.enough ? S[s][k] : null : R[s] ? k == 'change' ? -R[s].late_change.difference : R[s].mean_extension : null, cut = {late: [.04, .07, .1, .14], actual: [10, 14, 18, 22], change: [.015, .025, .04, .06], extension: [1.5, 2.5, 4, 5.5]}[k], col = v => v == null ? 'url(#few-orders)' : RAMP[cut.filter(c => v >= c).length], show = v => days ? f1(v) + ' days' : k == 'change' ? f1(100 * v) + ' points fewer' : pc(v), lab = c => days ? c : k == 'change' ? f1(100 * c) : pc(c, 0);
  $('map').innerHTML = `<svg viewBox="0 0 440 440" role="group" aria-label="Map of Brazil by state. The table beside it has the same numbers."><defs><pattern id="few-orders" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="#f4f5f7"/><rect width="2" height="7" fill="#c9d0dc"/></pattern></defs>${Object.entries(D.map).map(([s, m]) => `<path d="${m.d}" fill="${col(get(s))}" tabindex="0" role="button" data-s="${s}" aria-label="${esc(m.name)}: ${get(s) == null ? 'too few orders' : show(get(s))}" data-t="${esc(m.name)}: ${get(s) == null ? 'too few orders' : show(get(s))}, ${nf(S[s]?.orders ?? 0)} orders"/>`).join('')}</svg>`;
  $('maplegend').innerHTML = `<div class="key">${RAMP.map((c, i) => `<span><i style="background:${c}"></i>${i == 0 ? 'under ' + lab(cut[0]) : i == 4 ? lab(cut[3]) + ' or more' : lab(cut[i - 1]) + ' to ' + lab(cut[i])}</span>`).join('')}<span><i style="background:repeating-linear-gradient(45deg,#c9d0dc 0 2px,#f4f5f7 2px 5px)"></i>too few orders</span></div>`;
  const pick = s => { const x = S[s]; $('map').querySelectorAll('.on').forEach(e => e.classList.remove('on')); $('map').querySelector(`[data-s="${s}"]`)?.classList.add('on'); $('mapnote').innerHTML = `${esc(stateName(s))}: ${nf(x.orders)} orders, ${pc(x.late)} late${x.enough ? ` (95% range ${pc(x.ci[0])} to ${pc(x.ci[1])})` : ', too few for a range'}, ${f1(x.actual)} days on average.${R[s] ? ` With the model extending dates, ${pc(R[s].late_after)} would be late against ${pc(R[s].late_before)} since September 2017, for ${f1(R[s].mean_extension)} more days on average.` : ''} <button class="btn" style="font-size:14px;padding:3px 9px" data-open="${s}">Explore these orders</button>` };
  $('map').onclick = e => e.target.dataset.s && pick(e.target.dataset.s); $('map').onkeydown = e => { if ((e.key == 'Enter' || e.key == ' ') && e.target.dataset.s) { e.preventDefault(); pick(e.target.dataset.s) } };
  table('statetable', [['State', s => stateName(s.state)], ['Orders', s => s.orders, nf], ['Late', s => s.late, pc], ['95% range', s => s.ci[0], (v, s) => v == null ? '–' : `${pc(v)} to ${pc(s.ci[1])}`], ['Days', s => s.actual, f1]], D.regions.states.filter(s => s.enough), {by: 1, pick: s => pick(s.state)});
  table('pilot', [['State', s => stateName(s.state), null, 1], ['Orders', s => s.orders, nf], ['Late now', s => s.late_before, pc], ['With model', s => s.late_after, pc], ['Change (95% range)', s => s.late_change.difference, (v, s) => `${signed(100 * v)} (${signed(100 * s.late_change.ci[0])} to ${signed(100 * s.late_change.ci[1])})`], ['Days added', s => s.median_extension, (v, s) => `${v.toFixed(0)}, ${s.p90.toFixed(0)}, ${s.p95.toFixed(0)}`], ['Over 7', s => s.over_7, v => pc(v, 0)], ['Advice', s => s.advice, v => v[0].toUpperCase() + v.slice(1)]], D.stateRules[D.roles.candidate], {by: 1});
  bars('distance', D.regions.distance.map(x => ({name: x.name, v: [x.late], t: [`${nf(x.orders)} orders, 95% range ${pc(x.ci[0])} to ${pc(x.ci[1])}, ${f1(x.actual)} days on average`]})), {c: ['#2a6fdb'], left: 130, f: pc, label: 'Late rate by distance'});
}
function reviews() {
  const name = {a_on_time: 'Not late', b_1: '1 day late', c_2_3: '2 to 3 days', d_4_7: '4 to 7 days', e_8_14: '8 to 14 days', f_15: '15 days or more'};
  bars('delay', D.delay.map(x => ({name: name[x.delay], v: [x.raw], t: [`${nf(x.orders)} reviews. Adjusted: ${pc(x.adjusted, 0)}`]})), {c: ['#2a6fdb'], left: 128, max: 1, f: v => pc(v, 0), label: 'Share of one and two star reviews by days late'});
  const W = width('survey'), H = 230, b = 196, y = v => b - v / 5 * 170, g = (W - 34) / 4, bw = Math.min(42, g * .4); let s = ''; [1, 2, 3, 4, 5].forEach(v => s += line(24, y(v), W, y(v)) + T(12, y(v) + 5, v, 'middle', 's'));
  D.survey.forEach(r => { const x = 34 + (r.days_late - 1) * g + (r.sent_first ? bw + 2 : 0); s += `<rect x="${x}" y="${y(r.score)}" width="${bw}" height="${b - y(r.score)}" fill="${r.sent_first ? '#f47230' : '#2a6fdb'}" data-t="${r.reviews} reviews"/>` + T(x + bw / 2, y(r.score) - 6, r.score.toFixed(1)) });
  [1, 2, 3, 4].forEach(k => s += T(34 + (k - 1) * g + bw, 218, k + (k > 1 ? ' days' : ' day'))); put('survey', W, H, s, 'Average stars by days late and survey time');
}

/* ---------- explore ---------- */
const C = D.cube, F = Object.fromEntries(C.fields.map((f, i) => [f, i + 3])), ROWS = C.rows.map(r => r.split(',').map(Number));
const DEF = {m0: 0, m1: C.months.length - 1, c: -1, s: -1}; let flt = {...DEF};
const pickRows = f => ROWS.filter(r => r[0] >= f.m0 && r[0] <= f.m1 && (f.c < 0 || r[1] == f.c) && (f.s < 0 || r[2] == f.s));
const sum = rs => { const t = {}; for (const k in F) t[k] = 0; for (const r of rs) for (const k in F) t[k] += r[F[k]]; return t };
function explore() {
  const rs = pickRows(flt), t = sum(rs), wl = wilson(t.late, t.orders); $('few').hidden = t.orders >= 300;
  $('nums').innerHTML = [['Orders', nf(t.orders), ''], ['Late', pc(t.late / t.orders), t.orders ? `95% range ${pc(wl[0])} to ${pc(wl[1])}` : ''], ['Days promised', f1(t.promised / t.orders), 'average'], ['Days to arrive', f1(t.actual / t.orders), 'average'], ['Days to hand over', f1(t.handling / t.handled), 'average'], ['Days on the road', f1(t.transit / t.handled), 'average'], ['Missed handover deadline', pc(t.missed / t.attributable), 'one-seller orders'], ['1 or 2 stars when late', pc(t.low_late / t.late_reviews, 0), `${nf(t.late_reviews)} reviews`]].map(x => `<div><span>${x[0]}</span><b>${x[1]}</b><small>${x[2]}</small></div>`).join('');
  const ms = C.months.slice(flt.m0, flt.m1 + 1).map((m, i) => ({m, ...sum(rs.filter(r => r[0] == i + flt.m0))})), v = ms.map(x => x.orders >= 30 ? x.late / x.orders : null), top = Math.max(.1, Math.ceil(Math.max(0, ...v) * 10) / 10);
  lines('trend', ms.length, [{v, c: '#b3261e'}], {h: 230, max: top, ticks: [0, top / 2, top], fy: x => pc(x, 0), fx: i => MONTH(ms[i].m), tip: i => `${MONTH(ms[i].m)}: ${ms[i].orders < 30 ? 'fewer than 30 orders' : pc(ms[i].late / ms[i].orders) + ' late'}, ${nf(ms[i].orders)} orders`, label: 'Late rate by month for the chosen orders'});
  const q = rs.filter(r => r[F.tested] > 0), z = sum(q);
  $('exrules').innerHTML = z.tested < 30 ? '<p class="note">The rules were scored on orders from September 2017 to July 2018. Choose a period that includes some of those months.</p>' : `<p class="note">${nf(z.tested)} of the chosen orders are from September 2017 to July 2018, when the rules were scored.</p><div class="scroll" id="extable"></div>`;
  if (z.tested >= 30) table('extable', [['Rule', r => ruleName(r[0]), null, 1], ['Days promised', r => r[1] / z.tested, f1], ['Late', r => r[2] / z.tested, pc], ['95% range', r => r[2], x => wilson(x, z.tested).map(u => pc(u)).join(' to ')], ['Over 7 days late', r => r[3] / z.tested, pc]], [[D.roles.current, z.promised, z.late, z.severe], ...D.roles.stored.map(k => [k, z[k + '__days'], z[k + '__late'], z[k + '__severe']])], {fixed: 1});
  breakdown(rs); labelScroll();
}
let last = [];
function breakdown(rs) {
  const by = $('by').value, g = new Map(), key = r => by == 'route' ? r[1] * 100 + r[2] : r[+by], label = k => by == 'route' ? `${C.seller_states[k % 100]} to ${C.customer_states[Math.floor(k / 100)]}` : by == 0 ? C.months[k] : stateName(C[by == 1 ? 'customer_states' : 'seller_states'][k]);
  rs.forEach(r => { const k = key(r); g.has(k) ? g.get(k).push(r) : g.set(k, [r]) });
  let list = [...g].map(([k, v]) => ({k, name: label(k), ...sum(v)})); const small = list.filter(x => x.orders < 30); list = list.filter(x => x.orders >= 30);
  if (small.length) list.push({k: null, name: `${small.length} small groups`, ...Object.fromEntries(Object.keys(F).map(f => [f, small.reduce((a, x) => a + x[f], 0)]))});
  last = list.length ? table('breakdown', [['Group', x => x.name], ['Orders', x => x.orders, nf], ['Late', x => x.late / x.orders, pc], ['95% range', x => wilson(x.late, x.orders)[0], (v, x) => wilson(x.late, x.orders).map(u => pc(u)).join(' to ')], ['Late orders', x => x.late, nf], ['Days promised', x => x.promised / x.orders, f1], ['Days to arrive', x => x.actual / x.orders, f1], ['Over 7 days late', x => x.severe / x.orders, pc], ['Missed handover', x => x.attributable ? x.missed / x.attributable : null, pc]], list, {by: 1, pick: x => { if (x.k == null) return; if (by == 'route') { flt.c = Math.floor(x.k / 100); flt.s = x.k % 100 } else if (by == 1) flt.c = x.k; else if (by == 2) flt.s = x.k; else flt.m0 = flt.m1 = x.k; sync(); explore() }}) : ($('breakdown').innerHTML = '<p>No orders match. Reset the filters or choose a longer period.</p>', []);
}
const sync = () => { $('f0').value = flt.m0; $('f1').value = flt.m1; $('fc').value = flt.c; $('fs').value = flt.s };
function setupExplore() {
  const ms = C.months.map((m, i) => `<option value="${i}">${MONTH(m)}</option>`).join(''); $('f0').innerHTML = $('f1').innerHTML = ms;
  const st = l => '<option value="-1">All states</option>' + l.map((s, i) => [stateName(s), i]).sort((a, b) => a[0].localeCompare(b[0])).map(([n, i]) => `<option value="${i}">${esc(n)}</option>`).join(''); $('fc').innerHTML = st(C.customer_states); $('fs').innerHTML = st(C.seller_states); sync();
  $('f0').onchange = () => { flt.m0 = +$('f0').value; if (flt.m1 < flt.m0) flt.m1 = flt.m0; sync(); explore() }; $('f1').onchange = () => { flt.m1 = +$('f1').value; if (flt.m0 > flt.m1) flt.m0 = flt.m1; sync(); explore() };
  $('fc').onchange = () => { flt.c = +$('fc').value; explore() }; $('fs').onchange = () => { flt.s = +$('fs').value; explore() }; $('by').onchange = () => { delete table.state.breakdown; explore() };
  $('reset').onclick = () => { flt = {...DEF}; $('by').value = 1; sync(); explore() };
  $('csv').onclick = () => save('late-by-promise-breakdown.csv', ['group', 'orders', 'late_orders', 'late_rate', 'avg_days_promised', 'avg_days_to_arrive', 'orders_over_7_days_late', 'one_seller_orders', 'missed_handover', 'orders_scored', ...D.roles.stored.map(k => 'late_with_' + k)], last.map(x => [x.name, x.orders, x.late, (x.late / x.orders).toFixed(4), (x.promised / x.orders).toFixed(2), (x.actual / x.orders).toFixed(2), x.severe, x.attributable, x.missed, x.tested, ...D.roles.stored.map(k => x[k + '__late'])]));
}

/* ---------- sellers ---------- */
let more = 25, chosen = null, slist = [];
function sellers() {
  const st = $('ss').value, q = $('sq').value.trim().toLowerCase(), only = $('sf').checked, l = D.sellers.list.filter(s => (!st || s.state == st) && s.id.startsWith(q) && (!only || s.flag));
  $('scount').textContent = `${nf(l.length)} sellers, ${nf(l.reduce((a, s) => a + s.missed, 0))} missed deadlines in ${nf(l.reduce((a, s) => a + s.n, 0))} orders`; $('smore').hidden = l.length <= more;
  slist = l.length ? table('stable', [['Seller', s => s.id], ['State', s => s.state], ['Orders', s => s.n, nf], ['Missed deadlines', s => s.missed, nf], ['Raw rate', s => s.raw, pc], ['Adjusted rate', s => s.rate, pc], ['95% range', s => s.low, (v, s) => `${pc(s.low, 0)} to ${pc(s.high, 0)}`], ['Late orders', s => s.late, nf], ['Late after timely handover', s => s.late_after_timely, nf], ['Flagged', s => s.flag ? 1 : 0, v => v ? 'Yes' : '']], l, {by: 3, limit: more, on: s => s.id == chosen, pick: s => { chosen = s.id; detail(s); sellers() }}) : ($('stable').innerHTML = '<p>No seller matches. Clear a filter to see more.</p>', []);
}
function detail(s) {
  const n = D.sellers.months.length, v = Array(n).fill(null), o = Array(n).fill(0); s.months.forEach(([i, a, k]) => { o[i] = a; if (a >= 5) v[i] = k / a });
  $('sdetail').innerHTML = `<h3>Seller ${s.id}, ${esc(stateName(s.state))}</h3><p>${nf(s.missed)} of ${nf(s.n)} orders missed the deadline: ${pc(s.raw)}, adjusted ${pc(s.rate)}. ${nf(s.late)} orders arrived late, ${nf(s.late_after_timely)} of them after a timely handover. ${s.flag ? 'Flagged' : 'Not flagged'} on all data, ${s.flag_before_march ? 'and already flagged' : 'not flagged'} with data up to March 2018.</p><div id="sline"></div><p class="note">Share of missed deadlines by month. Months with fewer than 5 orders are left blank.</p>`;
  const top = Math.max(.2, Math.ceil(Math.max(0, ...v) * 5) / 5); lines('sline', n, [{v, c: '#2a6fdb'}], {h: 200, max: top, ticks: [0, top / 2, top], fy: x => pc(x, 0), fx: i => MONTH(D.sellers.months[i]), tip: i => `${MONTH(D.sellers.months[i])}: ${o[i]} orders${v[i] == null ? '' : ', ' + pc(v[i], 0) + ' missed'}`, label: 'Missed deadlines by month for this seller'});
}
function setupSellers() {
  $('ss').innerHTML = '<option value="">All states</option>' + [...new Set(D.sellers.list.map(s => s.state))].sort().map(s => `<option value="${s}">${esc(stateName(s))}</option>`).join('');
  $('ss').onchange = $('sf').onchange = $('sq').oninput = () => { more = 25; sellers() }; $('smore').onclick = () => { more += 50; sellers() };
  $('scsv').onclick = () => save('late-by-promise-sellers.csv', ['seller_id_start', 'state', 'orders', 'missed_deadlines', 'raw_rate', 'adjusted_rate', 'range_low', 'range_high', 'late_orders', 'late_after_timely_handover', 'flagged'], slist.map(s => [s.id, s.state, s.n, s.missed, s.raw, s.rate, s.low, s.high, s.late, s.late_after_timely, s.flag]));
}

/* ---------- decide: same logic as src/decision.py ---------- */
const FIRST = {cost: ['cost1', 'extra', 'late'], days: ['extra', 'cost1', 'late'], late: ['late', 'extra', 'cost1']};
const costOf = k => D.register[k].build_cost + 12 * D.register[k].running_cost;
function evaluate(tbl, x) {
  const sure = x.confidence == 'range', e = 1e-9;
  return tbl.map(r => { const st = r.states.filter(s => s.orders >= x.min_orders), worse = st.filter(s => (sure ? s.ci[1] : s.change) > x.max_state_increase + e).map(s => s.state), why = [], cost1 = costOf(r.key);
    if (!D.register[r.key].checkout_safe) why.push('checkout'); if (r.orders < x.min_orders) why.push('orders'); if ((sure ? r.late_ci[1] : r.late) > x.max_late + e) why.push('late'); if ((sure ? r.severe_ci[1] : r.severe) > x.max_severe + e) why.push('severe'); if (r.extra > x.max_extra + e) why.push('extra'); if (worse.length) why.push('states'); if (cost1 > x.max_cost) why.push('cost');
    return {key: r.key, row: r, extra: r.extra, late: r.late, cost1, why, worse_states: worse, eligible: !why.length} });
}
function choose(res, priority) { let ok = res.filter(r => r.eligible && r.key != D.roles.current); if (!ok.length) ok = res.filter(r => r.eligible); return ok.length ? ok.reduce((a, b) => { for (const k of FIRST[priority]) if (a[k] != b[k]) return a[k] < b[k] ? a : b; return a }).key : null }
function frontier(tbl) { const o = {}; for (const a of tbl) { const b = tbl.filter(b => b.promised_days <= a.promised_days && b.late <= a.late && (b.promised_days < a.promised_days || b.late < a.late)); o[a.key] = b.length ? b.reduce((p, q) => q.late < p.late || q.late == p.late && q.promised_days < p.promised_days ? q : p).key : null } return o }
const LPCT = ['max_late', 'max_severe', 'max_state_increase'];
function limits() { const x = {}; for (const k in D.limits) { const v = $('l_' + k).value; x[k] = typeof D.limits[k] == 'string' ? v : Math.max(0, isFinite(+v) ? +v : 0) / (LPCT.includes(k) ? 100 : 1) } x.min_orders = Math.max(300, x.min_orders); return x }
function decide() {
  const x = limits(), tbl = D.tables[x.window], res = evaluate(tbl, x), pick = choose(res, x.priority), fr = frontier(tbl), now = tbl.find(r => r.key == D.roles.current);
  const why = r => r.why.map(w => ({checkout: 'uses data that may not exist at checkout', orders: 'too few orders', late: `${pc(x.confidence == 'range' ? r.row.late_ci[1] : r.late)} late`, severe: `${pc(x.confidence == 'range' ? r.row.severe_ci[1] : r.row.severe)} over 7 days late`, extra: `${f1(r.extra)} more days`, states: `worse in ${r.worse_states.length > 4 ? r.worse_states.length + ' states' : r.worse_states.join(', ')}`, cost: `costs BRL ${nf(r.cost1)}`})[w]).join('; ');
  if (pick) { const r = res.find(v => v.key == pick), m = scenario({...D.sim.defaults, baseline_late: now.late, policy_late: r.late, implementation_cost: D.register[pick].build_cost, running_cost_per_month: D.register[pick].running_cost}), rest = res.filter(v => v.eligible && v.key != pick && v.key != D.roles.current);
    $('verdict').innerHTML = `<div class="verdict"><h3>${pick == D.roles.current ? 'Only today\'s dates fit your limits' : esc(ruleName(pick)) + ' fits your limits'}</h3><p>${pc(r.late)} of orders late (95% range ${pc(r.row.late_ci[0])} to ${pc(r.row.late_ci[1])}) against ${pc(now.late)} today, for ${f1(r.extra)} more days on average. ${r.row.late_ci[1] > x.max_late && x.confidence == 'point' ? 'The best estimate meets your limit, but the range goes above it. ' : ''}With the simulator's example costs, the first year ends at ${brl(m.first_year_result)}.</p><p style="margin:0">${rest.length ? 'Also possible: ' + rest.map(v => esc(ruleName(v.key))).join(', ') + '.' : 'No other rule fits.'}${pick == D.roles.recommended ? ` ${esc(ruleName(pick))} is the rule I recommend for a pilot.` : ''}</p></div>` }
  else { const near = res.filter(r => r.why.length == 1); $('verdict').innerHTML = `<div class="verdict"><h3>No rule fits all of your limits</h3><p style="margin:0">${near.length ? 'Closest, with one limit missed: ' + near.slice(0, 4).map(r => `${esc(ruleName(r.key))} (${why(r)})`).join(', ') + '.' : 'Every rule misses at least two limits.'} Relax a limit to see what becomes possible.</p></div>` }
  table('checks', [['Rule', r => ruleName(r.key), null, 1], ['Fits', r => r.eligible ? 1 : 0, v => v ? 'Yes' : 'No'], ['Why not', r => r.why.length, (v, r) => esc(why(r)) || '–', 1], ['Late', r => r.late, pc], ['95% range', r => r.row.late_ci[1], (v, r) => `${pc(r.row.late_ci[0])} to ${pc(v)}`], ['Days added', r => r.extra, v => signed(v)], ['Year-one cost', r => r.cost1, nf], ['Beaten by', r => fr[r.key] ? 1 : 0, (v, r) => fr[r.key] ? esc(D.register[fr[r.key]].short) : '–', 1]], res, {by: 1, on: r => r.key == pick});
  scatter('pareto', tbl, {front: tbl.filter(r => !fr[r.key]), limit: x.max_late});
  $('paretonote').textContent = 'Beaten on both counts: ' + tbl.filter(r => fr[r.key]).map(r => `${ruleName(r.key)} (by ${ruleName(fr[r.key])})`).join(', ') + '. These are best estimates. Small gaps between rules can be chance.';
}
function setupDecide() { const set = () => { for (const k in D.limits) $('l_' + k).value = LPCT.includes(k) ? +(100 * D.limits[k]).toFixed(2) : D.limits[k]; decide() }; $('limits').oninput = decide; $('l_reset').onclick = set; return set }

/* ---------- simulator: same formulas as src/business.py ---------- */
const div = (a, b) => b > 0 ? a / b : null;
function scenario(x, effect = 1, cost = 1) {
  const parts = x.support_cost + x.compensation_cost + x.other_cost, per = (x.total_cost_override ?? parts) * cost, covered = x.orders_per_month * 12 * x.adoption, drop = (x.baseline_late - x.policy_late) * effect, relabeled = covered * drop, saving = relabeled * x.realization, avoided = saving * per, sales = covered * x.sales_change * x.margin_per_order, running = x.running_cost_per_month * 12, net = avoided + sales - running, first = net - x.implementation_cost, spent = x.implementation_cost + running, each = drop * x.realization * per + x.sales_change * x.margin_per_order, ad = div(spent, x.orders_per_month * 12 * each);
  return {relabeled_orders: relabeled, orders_with_saving: saving, cost_per_late_order: per, avoided_cost: avoided, sales_effect: sales, running_cost: running, net_annual_benefit: net, first_year_result: first, roi: spent > 0 ? first / spent : null, payback_months: net > 0 ? x.implementation_cost / (net / 12) : null, break_even_cost_per_late_order: div(Math.max(0, spent - sales), saving), break_even_orders_per_month: div(spent, 12 * x.adoption * each), break_even_adoption: ad != null && ad <= 1 ? ad : null, break_even_sales_change: covered * x.margin_per_order > 0 ? -(avoided - spent) / (covered * x.margin_per_order) : null};
}
const PCT = ['baseline_late', 'policy_late', 'adoption', 'realization', 'sales_change'], brl = v => (v < 0 ? '−' : '') + 'BRL\u00a0' + nf(Math.abs(v));
function inputs() { const x = {}; for (const k in D.sim.defaults) { const e = $('i_' + k), v = e.value === '' || !isFinite(+e.value) ? 0 : +e.value; x[k] = PCT.includes(k) ? Math.min(100, Math.max(k == 'sales_change' ? -100 : 0, v)) / 100 : Math.max(0, v) } if (!$('i_total').checked) x.total_cost_override = null; return x }
const compact = v => (v < 0 ? '−' : '') + (Math.abs(v) >= 1e6 ? (Math.abs(v) / 1e6).toFixed(1) + 'm' : Math.abs(v) >= 1000 ? nf(Math.abs(v) / 1000) + 'k' : nf(Math.abs(v)));
function heat(x) {
  const per = x.total_cost_override ?? x.support_cost + x.compensation_cost + x.other_cost, costs = [0, 10, 25, 50, 75, 100, 150], sales = [.01, .005, 0, -.005, -.01, -.015, -.02], w = width('heat'), small = w < 620, L = small ? 52 : 90, cw = (w - L) / costs.length, ch = 34, val = (c, s) => scenario({...x, total_cost_override: c, sales_change: s}).first_year_result; let s = '', best = [0, 0];
  const near = (list, v) => list.reduce((b, y, i) => Math.abs(y - v) < Math.abs(list[b] - v) ? i : b, 0); best = [near(costs, per), near(sales, x.sales_change)];
  const all = sales.flatMap(a => costs.map(c => Math.abs(val(c, a)))), big = Math.max(1, ...all);
  sales.forEach((a, j) => { s += T(L - 8, j * ch + 44, signed(100 * a), 'end', 's'); costs.forEach((c, i) => { const v = val(c, a), t = .18 + .5 * Math.sqrt(Math.abs(v) / big); s += `<rect x="${L + i * cw + 1}" y="${j * ch + 23}" width="${cw - 2}" height="${ch - 2}" fill="${v > 0 ? `rgba(0,163,131,${t})` : v < 0 ? `rgba(244,114,48,${t})` : '#eee'}" data-t="Missed promise costs BRL ${c}, sales ${signed(100 * a)}%: ${brl(v)} in year one"/>` + T(L + i * cw + cw / 2, j * ch + 44, compact(v)) }) });
  s += `<rect x="${L + best[0] * cw + 1}" y="${best[1] * ch + 23}" width="${cw - 2}" height="${ch - 2}" fill="none" stroke="#10264f" stroke-width="2.5"/>` + T(0, 13, small ? 'Sales, %' : 'Change in sales, %', 'start', 's'); costs.forEach((c, i) => s += T(L + i * cw + cw / 2, sales.length * ch + 42, c, 'middle', 's')); s += T((L + w) / 2, sales.length * ch + 62, 'Cost of one missed promise, BRL', 'middle', 's');
  put('heat', w, sales.length * ch + 68, s, 'First-year result by cost of a missed promise and change in sales. Green pays, orange loses. The outlined cell is closest to your case.');
}
function sim() {
  const x = inputs(), r = scenario(x), tot = $('i_total').checked; ['support_cost', 'compensation_cost', 'other_cost'].forEach(k => $('i_' + k).disabled = tot); $('i_total_cost_override').disabled = !tot; if (!tot) $('i_total_cost_override').value = x.support_cost + x.compensation_cost + x.other_cost;
  $('simout').innerHTML = [['Promises rescued', nf(r.relabeled_orders), 'per year, parcels arrive as before'], ['Of these, save money', nf(r.orders_with_saving), 'per year'], ['Avoided cost', nf(r.avoided_cost), 'BRL per year'], ['Effect of sales', nf(r.sales_effect), 'BRL per year'], ['Every later year', nf(r.net_annual_benefit), 'BRL, after running cost'], ['First year', nf(r.first_year_result), 'BRL, after building it'], ['First-year return', pc(r.roi, 0), 'on all money spent'], ['Pays back in', r.payback_months == null ? 'Never' : f1(r.payback_months), r.payback_months == null ? 'it costs more than it brings' : 'months']].map(v => `<div><span>${v[0]}</span><b>${v[1]}</b><small>${v[2]}</small></div>`).join('');
  const none = 'Not possible';
  table('simeven', [['To break even, one of these must hold', v => v[0], null, 1], ['Needed', v => v[1]], ['Now', v => v[2]]], [['Cost of a missed promise at least', r.break_even_cost_per_late_order == null ? none : brl(r.break_even_cost_per_late_order), brl(r.cost_per_late_order)], ['Orders per month at least', r.break_even_orders_per_month == null ? none : nf(r.break_even_orders_per_month), nf(x.orders_per_month)], ['Share of orders using the rule at least', r.break_even_adoption == null ? none : pc(r.break_even_adoption, 0), pc(x.adoption, 0)], [r.break_even_sales_change > 0 ? 'Sales must rise by at least' : 'Sales may fall by at most', r.break_even_sales_change == null ? none : pc(Math.abs(r.break_even_sales_change)), pc(x.sales_change)]], {fixed: 1});
  heat(x);
  const now = D.tables.all.find(v => v.key == D.roles.current);
  table('simrules', [['Rule', v => ruleName(v.key), null, 1], ['Late', v => v.late, pc], ['Days added', v => v.extra, v => signed(v)], ['Year one', v => v.m.first_year_result, brl], ['Every later year', v => v.m.net_annual_benefit, brl]], D.tables.all.filter(v => v.key != D.roles.current && D.register[v.key].checkout_safe).map(v => ({...v, m: scenario({...x, baseline_late: now.late, policy_late: v.late, implementation_cost: D.register[v.key].build_cost, running_cost_per_month: D.register[v.key].running_cost})})), {by: 3, on: v => v.key == $('simrule').value});
  table('simcases', [['Case', v => v.n, null, 1], ['Promises that save money', v => v.orders_with_saving, nf], ['Cost per missed promise', v => v.cost_per_late_order, brl], ['Every later year', v => v.net_annual_benefit, brl], ['Year one', v => v.first_year_result, brl], ['Pays back in', v => v.payback_months, v => v == null ? 'Never' : f1(v) + ' months']], Object.entries(D.sim.scenarios).map(([n, s]) => ({n: n[0].toUpperCase() + n.slice(1), ...scenario(x, s.effect, s.cost)})), {fixed: 1});
  const N = {orders_per_month: 'Orders per month', effect: 'Drop in late orders', cost: 'Cost per promise', realization: 'Share that saves', implementation_cost: 'Cost to build', running_cost_per_month: 'Cost to run'};
  const S = Object.keys(N).map(k => { const v = [.75, 1.25].map(m => k == 'effect' ? scenario(x, m) : k == 'cost' ? scenario(x, 1, m) : scenario({...x, [k]: k == 'realization' ? Math.min(1, x[k] * m) : x[k] * m})).map(y => y.first_year_result); return {k, lo: Math.min(...v), hi: Math.max(...v)} }).sort((a, b) => b.hi - b.lo - a.hi + a.lo);
  const w = width('tornado'), L = 150, lo = Math.min(...S.map(s => s.lo)), hi = Math.max(...S.map(s => s.hi)), pad = (hi - lo || 1) * .02, X = v => L + 56 + (v - lo + pad) / (hi - lo + 2 * pad || 1) * (w - L - 112), mid = r.first_year_result; let s = '';
  S.forEach((v, i) => { const y = i * 34 + 22; s += T(0, y + 16, N[v.k], 'start') + `<rect x="${X(v.lo)}" y="${y}" width="${Math.max(1, X(v.hi) - X(v.lo))}" height="22" rx="2" fill="#2a6fdb"/>` + T(X(v.lo) - 6, y + 16, compact(v.lo), 'end') + T(X(v.hi) + 6, y + 16, compact(v.hi), 'start') });
  s += line(X(mid), 16, X(mid), 226, '#10264f', 'stroke-width="2"') + T(X(mid), 10, 'Your case'); put('tornado', w, 230, s, 'First-year result when each input moves by a quarter');
}
function setupSim() {
  $('simrule').innerHTML = Object.entries(D.register).filter(([k, v]) => k != D.roles.current && v.checkout_safe).map(([k, v]) => `<option value="${k}">${esc(v.name)}</option>`).join('');
  const put1 = (k, v) => $('i_' + k).value = v == null ? '' : PCT.includes(k) ? +(100 * v).toFixed(2) : v, set = () => { for (const k in D.sim.defaults) put1(k, D.sim.defaults[k]); $('i_total').checked = false; $('simrule').value = D.roles.recommended; sim() };
  $('sim').oninput = e => { if (e.target.id == 'simrule') { const k = e.target.value; put1('policy_late', D.tables.all.find(r => r.key == k).late); put1('implementation_cost', D.register[k].build_cost); put1('running_cost_per_month', D.register[k].running_cost) } sim() }; $('simreset').onclick = set; return set;
}

/* ---------- method ---------- */
function method() {
  curve(); const shown = D.tables.all, ms = shown[0].months.map(m => m[0]);
  table('rulemonths', [['Rule', r => ruleName(r.key), null, 1], ...ms.map((m, i) => [MONTH(m), r => r.months[i][1], (v, r) => `${pc(v)}<br><span class="note">${f1(r.months[i][2])} days</span>`])], shown, {fixed: 1});
  table('quality', [['Problem', x => x.problem, null, 1], ['Rows', x => x.rows, nf], ['Share', x => x.share, v => pc(v, 2)], ['Severity', x => x.severity], ['What was done', x => x.handling, null, 1], ['Largest change without these orders', x => x.largest_change, v => v == null ? '–' : (100 * v).toFixed(2) + ' points']], D.quality, {fixed: 1});
}

/* ---------- views ---------- */
const tip = $('tip');
const VIEW = {story: () => { hist(); rules(); changes(); byMonth(); evidence(); slow(); geo(); reviews() }, decide, explore, sellers, simulator: sim, method};
// Wide tables scroll sideways. The keyboard can reach them, and a screen reader gets the heading above as their name.
function labelScroll() { document.querySelectorAll('.scroll').forEach(e => { let h = e.previousElementSibling; while (h && !/^H[23]$/.test(h.tagName)) h = h.previousElementSibling; h ??= e.closest('section')?.querySelector('h2'); e.tabIndex = 0; e.setAttribute('role', 'region'); e.setAttribute('aria-label', 'Table: ' + (h?.textContent ?? 'data')) }) }
function go(v, keep) {
  if (!VIEW[v]) v = 'story'; document.querySelectorAll('[data-view]').forEach(e => e.hidden = e.dataset.view != v); document.querySelectorAll('nav button').forEach(b => { b.setAttribute('aria-selected', b.dataset.go == v); b.tabIndex = b.dataset.go == v ? 0 : -1 });
  document.querySelector('nav [aria-selected=true]').scrollIntoView({block: 'nearest', inline: 'center'});
  VIEW[v](); labelScroll(); if (!keep) { scrollTo(0, 0); tip.style.opacity = 0; try { history.replaceState(null, '', '#' + v) } catch { } } go.now = v;
}
document.addEventListener('click', e => { const b = e.target.closest('[data-go]'), o = e.target.closest('[data-open]'); if (b) go(b.dataset.go); if (o) { flt = {...DEF, c: C.customer_states.indexOf(o.dataset.open)}; sync(); go('explore') } });
document.querySelector('nav .w').onkeydown = e => { const d = {ArrowRight: 1, ArrowLeft: -1}[e.key]; if (!d) return; const b = [...document.querySelectorAll('nav button')], n = b[(b.indexOf(document.activeElement) + d + b.length) % b.length]; go(n.dataset.go); n.focus() };
setupExplore(); setupSellers(); $('tr').innerHTML = D.transitions.all.map(t => `<option value="${t.rule}">${esc(ruleName(t.rule))}</option>`).join(''); $('tr').onchange = changes; $('rw').onchange = rules;
setupSim()(); setupDecide()(); $('r').value = (100 * D.olist.late).toFixed(1); $('r').oninput = curve; $('mapmetric').onchange = geo;
go(location.hash.slice(1) || 'story', true);
let wide = innerWidth, timer; addEventListener('resize', () => { if (innerWidth == wide) return; wide = innerWidth; clearTimeout(timer); timer = setTimeout(() => go(go.now, true), 150) });
addEventListener('pointermove', e => { const t = e.target.dataset?.t; tip.style.opacity = t ? 1 : 0; if (t) { tip.textContent = t; tip.style.left = Math.max(4, Math.min(e.clientX + 14, innerWidth - 260)) + 'px'; tip.style.top = Math.min(e.clientY + 16, innerHeight - 70) + 'px' } });
