'use strict';
const main = document.getElementById('main'), cache = {};
const get = async (f, d) => cache[f] ??= await fetch('data/' + f + '?t=' + Math.floor(Date.now() / 60000)).then(r => { if (!r.ok) throw new Error(f); return r.json(); }).catch(e => { delete cache[f]; if (d !== undefined) return d; throw e; });
// All data is treated as plain text. Links must be https.
function el(tag, props, ...kids) {
  const [t, ...cls] = tag.split('.'), n = document.createElement(t);
  if (cls.length) n.className = cls.join(' ');
  for (const [k, v] of Object.entries(props || {})) if (v != null) k === 'style' ? Object.assign(n.style, v) : n.setAttribute(k, v);
  n.append(...kids.flat().filter(k => k != null && k !== false && k !== ''));
  return n;
}
const link = (url, text) => /^https:\/\//.test(url || '') ? el('a', { href: url, rel: 'noopener nofollow', target: '_blank' }, text) : el('span', null, text);
const show = (...k) => main.replaceChildren(...k.flat().filter(Boolean));
const PT = 'America/Los_Angeles';
const when = s => new Date(s).toLocaleString('en-US', { timeZone: PT, weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) + ' Pacific';
const day = s => new Date(s + 'T12:00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' });
const pct = x => x == null ? 'n/a' : (x > 0 ? '+' : x < 0 ? '\u2212' : '') + Math.abs(x).toFixed(Math.abs(x) < 10 ? 2 : 1) + '%';
const dir = x => x > 0 ? 'up' : x < 0 ? 'down' : '';
const P = p => Math.round(p * 100) + '%';
const price = x => Number(x).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const SESSION = { preopen: 'Before the open', midday: 'Mid-session', close: 'After the close', weekahead: 'Week ahead', extra: 'Extra report' };
const CHECK = { confirmed: 'Confirmed', reported: 'Reported, not confirmed', unverified: 'Unverified' };
const VERDICT = { stands: 'The skeptic finds it holds up', weakened: 'The skeptic says it is overstated', rejected: 'The skeptic rejects this' };
const CAT = { geopolitics: 'Geopolitics', fed: 'Federal Reserve', policy: 'Policy', macro: 'Economy', investor: 'Big investor', company: 'Company', crypto: 'Crypto' };

const quotes = list => el('ul.prices', null, list.map(q => el('li', null, el('b', null, q.label || q.symbol), el('span.num', null, price(q.price)), el('small.num' + (dir(q.change_pct) ? '.' + dir(q.change_pct) : ''), null, pct(q.change_pct)))));

function table(heads, rows) {
  return el('div.scroll', { tabindex: 0, role: 'region', 'aria-label': 'Table' }, el('table', null,
    el('thead', null, el('tr', null, heads.map(h => el('th' + (h[1] || ''), { scope: 'col' }, h[0])))),
    el('tbody', null, rows.map(r => el('tr', null, r.map((c, i) => c instanceof Node && c.tagName === 'TD' ? c : el('td' + (heads[i][1] || ''), null, c)))))));
}
const move = x => el('td.r' + (dir(x) ? '.' + dir(x) : ''), null, pct(x));

function ruler(p) {
  const a = Math.min(p.p, p.base_rate) * 100, b = Math.max(p.p, p.base_rate) * 100;
  return el('div', null,
    el('div.ruler', { role: 'img', 'aria-label': `Our estimate ${P(p.p)}, usual rate ${P(p.base_rate)}` },
      el('i'), el('span.move', { style: { left: a + '%', width: (b - a) + '%' } }), el('span.base', { style: { left: p.base_rate * 100 + '%' } }), el('span.dot', { style: { left: p.p * 100 + '%' } }),
      el('span.end', { style: { left: '-8px' } }, 'Won\u2019t happen'), el('span.end', { style: { right: '-8px' } }, 'Will happen')),
    el('div.says', null, el('span', null, el('span.key.d'), 'Our estimate ', el('b.num', null, P(p.p))), el('span', null, el('span.key.b'), 'Usual rate ', el('b.num', null, P(p.base_rate)))));
}
const RESULT = { open: 'Open', hit: 'Happened', miss: 'Did not happen', void: 'Void' };
function prediction(p, brief) {
  return el('div.pred', null, el('p', null, p.claim),
    p.status !== 'open' && el('p.small', null, el('b', null, RESULT[p.status]), p.outcome_price != null ? `. It closed at ${price(p.outcome_price)}.` : ''),
    ruler(p), !brief && el('details.small', null, el('summary', null, 'Why, and what would make it wrong'), el('p', null, p.why), el('p', null, el('b', null, 'Wrong if: '), p.wrong_if),
      p.skeptic && el('p', null, el('b', null, 'After the challenge: '), p.skeptic)));
}
function cases(list) {
  const mixed = new Set(list.map(k => k.symbol)).size > 1;
  return table([['Past event'], ['First day', '.r'], ['Next day', '.r.wide'], ['5 days', '.r'], ['20 days', '.r']], list.map(k => {
    const next = move(k.d1); next.classList.add('wide');
    return [el('td', null, k.event, el('div.quiet', null, (mixed ? k.symbol + ', ' : '') + new Date(k.date + 'T12:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric', year: 'numeric' }))), move(k.d0), next, move(k.d5), move(k.d20)];
  }));
}
function story(i, preds) {
  const h = i.history || {}, c = i.challenge || {}, mine = preds.filter(p => p.item_id === i.id);
  return el('article.story', null,
    el('div.body', null,
      el('h3', null, i.title),
      el('p.tags', null, el('strong', null, `${i.impact[0].toUpperCase() + i.impact.slice(1)} impact`), `, ${CAT[i.category] || i.category}. ${CHECK[i.verification]}.` + (i.tickers?.length ? ` Watch ${i.tickers.join(', ')}.` : '')),
      el('p', null, i.what), i.why_it_matters && el('p', null, i.why_it_matters),
      i.reaction && [el('h4', null, 'Price reaction so far'), el('p', null, i.reaction)],
      el('h4', null, 'What similar news did before'), el('p', null, h.summary),
      h.cases?.length ? el('details', null, el('summary', null, `See the ${h.cases.length} past cases`), cases(h.cases), h.limits && el('p.small.quiet', null, h.limits)) : h.limits && el('p.small.quiet', null, h.limits),
      mine.length ? [el('h4', null, mine.length > 1 ? 'Predictions' : 'Prediction'), el('div', null, mine.map(p => prediction(p)))] : null,
      el('h4', null, 'Sources'),
      el('ul.links', null, i.posts.map(p => el('li', null, link(p.url, '@' + p.handle + ' on X'), p.says ? ': ' + p.says : '')), (i.confirmed_by || []).map(s => el('li', null, link(s.url, s.name))))),
    el('aside.margin', { 'aria-label': 'The case against' }, el('h4', null, VERDICT[c.verdict]), el('p', null, c.strongest_counter), el('p', null, c.news)));
}
async function report(id) {
  const idx = await get('index.json', { reports: [] });
  if (!idx.reports.length) return show(el('h1', null, 'The first report is on its way.'), el('p.lede', null, 'Reports appear here four times a day when US markets are open.'));
  const r = await get('reports/' + (id || idx.reports[0].id) + '.json');
  document.title = r.headline + ' | Market Movers';
  const loose = (r.predictions || []).filter(p => !r.items.some(i => i.id === p.item_id));
  show(el('p.stamp', null, `${SESSION[r.session]}, ${when(r.published_at)}`), el('h1', null, r.headline), el('p.lede', null, r.summary),
    quotes([...(r.watchlist || []), ...r.market]),
    r.watchlist?.some(w => w.note) && el('ul.notes', null, r.watchlist.filter(w => w.note).map(w => el('li', null, el('b', null, (w.label || w.symbol) + ': '), w.note))),
    el('h2.sec', null, r.items.length === 1 ? 'One story' : `${r.items.length} stories, most important first`),
    r.items.map(i => story(i, r.predictions || [])), loose.map(p => prediction(p)),
    r.calendar?.length && [el('h2.sec', null, 'Coming up'), table([['When'], ['What'], ['Why it matters']], r.calendar.map(c => [day(c.date) + (c.time ? ', ' + c.time : ''), c.event, c.why]))],
    el('p.small.quiet', { style: { marginTop: '28px' } }, `Accounts read: ${(r.coverage.accounts_checked || []).join(', ') || 'none'}. ${r.coverage.notes || ''}`));
}
async function predictions() {
  const { predictions: all } = await get('predictions.json', { predictions: [] });
  const open = all.filter(p => p.status === 'open').sort((a, b) => a.due.localeCompare(b.due)), done = all.filter(p => p.status !== 'open').reverse();
  show(el('h1', null, 'Every prediction, open and settled'), el('p.lede', null, 'Each one names a price and a date. Once published it is never edited or removed.'),
    el('h2.sec', null, `Open: ${open.length}`), open.length ? open.map(p => el('section', { style: { marginTop: '16px' } }, prediction(p), el('p.small.quiet', { style: { marginTop: '6px' } }, `Made ${when(p.made_at)}. Settles ${day(p.due)}. `, el('a', { href: '#report/' + p.report_id }, 'Read the report')))) : el('p.quiet', null, 'None right now.'),
    el('h2.sec', null, `Settled: ${done.length}`), done.length ? table([['Prediction'], ['Our estimate', '.r'], ['Usual rate', '.r'], ['Result'], ['Close', '.r']], done.map(p => [p.claim, P(p.p), P(p.base_rate), RESULT[p.status], p.outcome_price != null ? price(p.outcome_price) : ''])) : el('p.quiet', null, 'The first results arrive when the earliest due date passes.'));
}
async function score() {
  const s = await get('scorecard.json', { open: 0, overall: { n: 0 }, by_category: {}, calibration: [] }), o = s.overall;
  const line = !o.n ? 'No results yet' : o.n < 20 ? `${o.n} settled so far: too early to judge` : o.skill > 0 ? 'So far we beat the usual rate' : 'So far we do not beat the usual rate';
  show(el('h1', null, line), el('p.lede', null, 'We compare our estimates with a simple rival: how often the same price move happened anyway in the past. If we cannot beat that, our news reading adds nothing.'),
    o.n ? [el('h2.sec', null, 'Average error'), el('p.quiet', null, 'Lower is better. Always saying 50% scores 0.25.'),
      table([['Topic'], ['Settled', '.r'], ['Happened', '.r'], ['We expected', '.r'], ['Our error', '.r'], ['Before the skeptic', '.r'], ['Usual rate\u2019s error', '.r']], [['All', o], ...Object.entries(s.by_category).map(([k, v]) => [CAT[k], v])].map(([k, v]) => [k, v.n, v.hits, v.expected_hits, v.brier?.toFixed(3), v.brier_before_skeptic?.toFixed(3), v.brier_base?.toFixed(3)])),
      el('h2.sec', null, 'When we say 70%, does it happen 70% of the time?'),
      table([['We said'], ['Predictions', '.r'], ['Average estimate', '.r'], ['It happened', '.r']], s.calibration.map(b => [`${P(b.from)} to ${P(b.to)}`, b.n, b.said == null ? '' : P(b.said), b.happened == null ? '' : P(b.happened)]))]
      : el('p', { style: { marginTop: '28px' } }, `${s.open} predictions are open. `, el('a', { href: '#predictions' }, 'See when they settle')));
}
async function archive() {
  const { reports } = await get('index.json', { reports: [] });
  show(el('h1', null, 'Past reports'), el('ul.list', null, reports.map(r => el('li', null, el('a', { href: '#report/' + r.id }, r.headline), el('p.small.quiet', null, `${SESSION[r.session]}, ${when(r.published_at)}. ${r.items} ${r.items === 1 ? 'story' : 'stories'}, ${r.high} high impact.`)))));
}
function about() {
  const li = (a, b) => el('li', null, el('b', null, a), ' ' + b);
  show(el('h1', null, 'Six AI agents, and one of them is there to disagree'), el('div.prose', { style: { marginTop: '22px' } },
    el('ul', null, li('Scout', 'reads public X accounts and brings back posts with links.'), li('Historian', 'calculates what prices did after similar news.'), li('Forecaster', 'makes a few predictions with a price and a date.'), li('Skeptic', 'checks the news against outside sources, attacks each prediction and sets the final probability. Its notes are in blue beside each story.'), li('Web engineer', 'keeps this site running.'), li('Coach', 'reviews the results every Sunday and changes how the team works.')),
    el('h2', null, 'Reading a prediction'), el('p', null, 'The upright mark is the usual rate: how often that price move happened in any similar stretch of days since 2016. The blue dot is our estimate after today\u2019s news. The gap between them is how much we think the news matters.'),
    el('h2', null, 'How it improves'), el('p', null, 'Every prediction is scored at its due date. Once 20 have settled, the results set how far the team may move away from the usual rate, topic by topic. Accounts that bring stale or false stories are dropped.'),
    el('h2', null, 'What it cannot do'), el('p', null, 'It reads a small set of public accounts without logging in, so it misses things. A handful of past events is weak evidence. Prices can move before a post appears. Nothing here is advice to buy or sell.'),
    el('p', null, el('a', { href: 'https://github.com/ponds007/market-movers' }, 'See the full method and history on GitHub'))));
}
async function route() {
  const [page, id] = location.hash.slice(1).split('/');
  document.title = 'Market Movers';
  document.querySelectorAll('nav a').forEach(a => a.hash === '#' + (page || 'today') || (page === 'report' && a.hash === '#archive') ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  try {
    await ({ predictions, score, archive, about }[page] || (() => report(page === 'report' && /^[\w-]+$/.test(id || '') ? id : null)))();
  } catch (e) { show(el('h1', null, 'This page did not load'), el('p.lede', null, 'Check your connection and reload. If it keeps happening, the report file may be missing.')); }
  scrollTo(0, 0);
}
addEventListener('hashchange', route); route();
