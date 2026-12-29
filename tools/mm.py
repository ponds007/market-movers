#!/usr/bin/env python3
"""Market Movers tools. Standard library only.

  mm.py import SYMBOL FILE         load a saved Twelve Data daily series (text, ';' separated)
  mm.py reaction DATE SYM [SYM..]  what prices did on and after a past event
  mm.py baserate SYM --days N (--above L | --below L | --between L H) [--ref P] [--since YYYY-MM-DD]
  mm.py posttime ID [ID..]         exact time of an X post, worked out from its id
  mm.py due                        predictions ready to score, and the prices needed
  mm.py validate REPORT.json       check a report before publishing
  mm.py publish REPORT.json        lock its predictions in the ledger and rebuild the site data
  mm.py score                      resolve due predictions and rebuild the scorecard
  mm.py learn                      refit how far the team may move from base rates
"""
import argparse, csv, datetime as dt, json, os, re, sys
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
LEDGER, CARD, INDEX, CAL = P('docs/data/predictions.json'), P('docs/data/scorecard.json'), P('docs/data/index.json'), P('docs/data/calibration.json')
SESSIONS = ['preopen', 'midday', 'close', 'weekahead', 'extra']
CATS = ['geopolitics', 'fed', 'policy', 'macro', 'investor', 'company', 'crypto']
HOLIDAYS = {'2026-12-25', '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18',
            '2027-07-05', '2027-09-06', '2027-11-25', '2027-12-24'}
MIN_FIT, STEP = 20, 0.10

def load(p, d):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d
def save(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(o, f, indent=1, ensure_ascii=False)
    os.replace(p + '.tmp', p)
def is24h(sym): return '/' in sym
def pfile(sym): return P('prices', sym.replace('/', '-') + '.csv')
def last_complete(sym):
    """Last date whose daily close is final. Stocks: after 16:15 New York. 24-hour markets: the last full UTC day."""
    if is24h(sym): return (dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)).isoformat()
    n = dt.datetime.now(ZoneInfo('America/New_York'))
    return (n.date() if (n.hour, n.minute) >= (16, 15) else n.date() - dt.timedelta(days=1)).isoformat()
def series(sym):
    if not os.path.exists(pfile(sym)): sys.exit(f'No prices for {sym}: fetch its daily series, then "mm.py import {sym} FILE"')
    lim = last_complete(sym)
    return [(r['date'], float(r['close'])) for r in csv.DictReader(open(pfile(sym))) if r['date'] <= lim]
def is_session(d, sym):
    return is24h(sym) or (dt.date.fromisoformat(d).weekday() < 5 and d not in HOLIDAYS)

def cmd_import(a):
    rows = {}
    for line in open(a.file, encoding='utf-8'):
        m = re.match(r'(\d{4}-\d\d-\d\d)[^;]*;([\d.]+);([\d.]+);([\d.]+);([\d.]+)', line.strip())
        if m: rows[m[1]] = m.groups()[1:]
    if not rows: sys.exit('No daily rows found in ' + a.file)
    if os.path.exists(pfile(a.symbol)):
        old = {r['date']: (r['open'], r['high'], r['low'], r['close']) for r in csv.DictReader(open(pfile(a.symbol)))}
        both = [d for d in old if d in rows and d <= last_complete(a.symbol)]
        if any(abs(float(old[d][3]) / float(rows[d][3]) - 1) > .02 for d in both):
            print('WARNING: overlapping closes differ by more than 2% (a split?). Using the new file only.')
        else: rows = {**old, **rows}
    os.makedirs(P('prices'), exist_ok=True)
    with open(pfile(a.symbol), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['date', 'open', 'high', 'low', 'close'])
        for d in sorted(rows): w.writerow([d, *rows[d]])
    print(a.symbol, len(rows), min(rows), '->', max(rows))

def react(sym, date):
    s = series(sym); i = next((k for k, r in enumerate(s) if r[0] >= date), None)
    if not i: return None
    b = s[i-1][1]; g = lambda n: round((s[i+n][1] / b - 1) * 100, 2) if i + n < len(s) else None
    return {'symbol': sym, 'first_session': s[i][0], 'd0': g(0), 'd1': g(1), 'd5': g(5), 'd20': g(20)}
def cmd_reaction(a):
    print('All moves are % versus the close BEFORE the event. d0 = first session, d5 = five sessions later.')
    for sym in a.symbols: print(json.dumps(react(sym, a.date) or {'symbol': sym, 'error': 'no data for this date'}))

def hit(rule, c):
    t = rule['type']
    if t == 'close_above': return c > rule['level']
    if t == 'close_below': return c < rule['level']
    if t == 'close_between': return rule['low'] <= c <= rule['high']
    raise ValueError(t)
def baserate(sym, days, rule, ref, since):
    s = [r for r in series(sym) if r[0] >= since]
    if len(s) <= days + 50: sys.exit(f'Not enough history for {sym}')
    n = len(s) - days
    k = sum(hit(rule, s[i+days][1] / s[i][1] * ref) for i in range(n))
    return round(k / n, 3), n
def cmd_baserate(a):
    rule = ({'type': 'close_above', 'level': a.above} if a.above is not None else
            {'type': 'close_below', 'level': a.below} if a.below is not None else
            {'type': 'close_between', 'low': a.between[0], 'high': a.between[1]})
    ref = a.ref or series(a.symbol)[-1][1]
    p, n = baserate(a.symbol, a.days, rule, ref, a.since)
    print(json.dumps({'symbol': a.symbol, 'ref': ref, 'rule': rule, 'days': a.days, 'base_rate': p, 'overlapping_windows': n, 'since': a.since}))

def problems(r):
    e = []
    need = lambda o, ks, w: e.extend(f'{w}: missing {k}' for k in ks if o.get(k) in (None, '', []))
    need(r, ['id', 'date', 'session', 'published_at', 'headline', 'summary', 'market', 'items', 'coverage'], 'report')
    if r.get('session') not in SESSIONS: e.append('bad session')
    if not re.fullmatch(re.escape(f"{r.get('date')}-{r.get('session')}") + (r'\d?' if r.get('session') == 'extra' else ''), str(r.get('id'))): e.append('id must be DATE-SESSION (extra2, extra3 for more on one day)')
    ids = [i.get('id') for i in r.get('items', [])]
    if len(set(ids)) != len(ids): e.append('duplicate item id')
    for i in r.get('items', []):
        w = 'item ' + str(i.get('id'))
        need(i, ['id', 'title', 'category', 'impact', 'what', 'posts', 'verification', 'history', 'challenge'], w)
        if i.get('category') not in CATS: e.append(w + ': bad category')
        if i.get('impact') not in ('high', 'medium', 'low'): e.append(w + ': bad impact')
        if i.get('verification') not in ('confirmed', 'reported', 'unverified'): e.append(w + ': bad verification')
        if i.get('verification') == 'confirmed' and not i.get('confirmed_by'): e.append(w + ': confirmed needs confirmed_by')
        for p in i.get('posts', []):
            if not re.fullmatch(r'https://x\.com/\w+/status/\d+', p.get('url', '')): e.append(w + ': post url must be https://x.com/HANDLE/status/ID')
        need(i.get('challenge') or {}, ['news', 'strongest_counter', 'verdict'], w + ' challenge')
        if (i.get('challenge') or {}).get('verdict') not in ('stands', 'weakened', 'rejected'): e.append(w + ': bad verdict')
    for p in r.get('predictions', []):
        w = 'prediction ' + str(p.get('id'))
        need(p, ['id', 'item_id', 'symbol', 'category', 'claim', 'rule', 'due', 'days', 'ref_price', 'base_rate', 'p_initial', 'p_raw', 'why', 'wrong_if'], w)
        if p.get('item_id') not in ids: e.append(w + ': item_id not in report')
        if p.get('category') not in CATS: e.append(w + ': bad category')
        if not str(p.get('id', '')).startswith(str(r.get('id')) + '-p'): e.append(w + ': id must be REPORTID-pN')
        for k in ('p_initial', 'p_raw'):
            if not .05 <= (p.get(k) or 0) <= .95: e.append(f'{w}: {k} must be 0.05 to 0.95')
        try:
            hit(p['rule'], 1.0)
            if not is_session(p['due'], p['symbol']): e.append(w + ': due is not a trading day')
            if p['due'] < r['date'] or (p['due'] == r['date'] and r['session'] in ('close', 'weekahead', 'extra')): e.append(w + ': due must be in the future')
        except Exception as x: e.append(f'{w}: bad rule or due ({x})')
    return e
def cmd_validate(a):
    e = problems(json.load(open(a.report, encoding='utf-8')))
    print('\n'.join(e) or 'OK'); sys.exit(bool(e))

def k_for(cal, cat): return cal.get('by_category', {}).get(cat, cal.get('default', 1.0))
def rebuild_index():
    d = P('docs/data/reports'); out = []
    for f in os.listdir(d):
        if f.endswith('.json'):
            r = load(os.path.join(d, f), {})
            out.append({k: r[k] for k in ('id', 'date', 'session', 'published_at', 'headline')} | {'items': len(r['items']), 'high': sum(i['impact'] == 'high' for i in r['items'])})
    save(INDEX, {'reports': sorted(out, key=lambda r: r['published_at'], reverse=True)})
def cmd_publish(a):
    r = json.load(open(a.report, encoding='utf-8')); e = problems(r)
    if e: sys.exit('Not published:\n' + '\n'.join(e))
    for i in r['items']:
        for q in i['posts']: q['posted'] = posttime(q['url'].rsplit('/', 1)[1])
    cal, led = load(CAL, {'default': 1.0, 'by_category': {}}), load(LEDGER, {'predictions': []})
    have = {p['id'] for p in led['predictions']}
    for p in r.get('predictions', []):
        if p['id'] in have: continue  # locked: a published prediction is never edited
        k = k_for(cal, p['category'])
        p['p'] = round(min(.95, max(.05, p['base_rate'] + k * (p['p_raw'] - p['base_rate']))), 2)
        led['predictions'].append(p | {'made_at': r['published_at'], 'report_id': r['id'], 'k_used': k, 'status': 'open'})
    locked = {p['id']: p for p in led['predictions']}
    r['predictions'] = [locked[p['id']] for p in r.get('predictions', [])]
    save(LEDGER, led); save(P('docs/data/reports', r['id'] + '.json'), r); rebuild_index(); scorecard(led)
    print('Published', r['id'], '-', len(r['items']), 'items,', len(r['predictions']), 'predictions')

def posttime(i):
    return dt.datetime.fromtimestamp(((int(i) >> 22) + 1288834974657) / 1000, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def cmd_posttime(a):
    for i in a.ids: print(i, posttime(i))
def cmd_due(a):
    d = [p for p in load(LEDGER, {'predictions': []})['predictions'] if p['status'] == 'open' and p['due'] <= last_complete(p['symbol'])]
    print(json.dumps({'due': [(p['id'], p['symbol'], p['due']) for p in d], 'prices_needed': sorted({p['symbol'] for p in d})}, indent=1))
def cmd_score(a):
    led = load(LEDGER, {'predictions': []}); n = 0
    for p in led['predictions']:
        if p['status'] != 'open' or p['due'] > last_complete(p['symbol']): continue
        if not os.path.exists(pfile(p['symbol'])): print('need prices for', p['symbol']); continue
        c = dict(series(p['symbol'])).get(p['due'])
        if c is None: print('no close yet for', p['symbol'], p['due']); continue
        o = hit(p['rule'], c)
        p.update(status='hit' if o else 'miss', outcome_price=c, brier=round((p['p'] - o) ** 2, 4), brier_base=round((p['base_rate'] - o) ** 2, 4), brier_initial=round((p['p_initial'] - o) ** 2, 4))
        n += 1; print(p['id'], p['status'], c)
    save(LEDGER, led)
    d = P('docs/data/reports'); by = {p['id']: p for p in led['predictions']}
    for f in os.listdir(d):
        r = load(os.path.join(d, f), {}); new = [by.get(p['id'], p) for p in r.get('predictions', [])]
        if new != r.get('predictions', []): r['predictions'] = new; save(os.path.join(d, f), r)
    scorecard(led); print('scored', n)
def scorecard(led):
    done = [p for p in led['predictions'] if p['status'] in ('hit', 'miss')]
    avg = lambda x: round(sum(x) / len(x), 4) if x else None
    def block(ps):
        b, bb = avg([p['brier'] for p in ps]), avg([p['brier_base'] for p in ps])
        return {'n': len(ps), 'hits': sum(p['status'] == 'hit' for p in ps), 'expected_hits': round(sum(p['p'] for p in ps), 1), 'brier': b, 'brier_base': bb,
                'brier_before_skeptic': avg([p['brier_initial'] for p in ps]), 'skill': round(1 - b / bb, 3) if bb else None}
    bins = []
    for lo in (0, .2, .4, .6, .8):
        ps = [p for p in done if lo <= p['p'] < lo + .2]
        bins.append({'from': lo, 'to': round(lo + .2, 1), 'n': len(ps), 'said': avg([p['p'] for p in ps]), 'happened': avg([p['status'] == 'hit' for p in ps])})
    save(CARD, {'open': sum(p['status'] == 'open' for p in led['predictions']), 'overall': block(done),
                'by_category': {c: block([p for p in done if p['category'] == c]) for c in CATS if any(p['category'] == c for p in done)}, 'calibration': bins})
def cmd_learn(a):
    """k = 1: trust the team's move away from the base rate fully. k = 0: just use the base rate."""
    cal = load(CAL, {'default': 1.0, 'by_category': {}})
    done = [p for p in load(LEDGER, {'predictions': []})['predictions'] if p['status'] in ('hit', 'miss')]
    def step(ps, old):
        best = min((sum((min(.95, max(.05, p['base_rate'] + k / 20 * (p['p_raw'] - p['base_rate']))) - (p['status'] == 'hit')) ** 2 for p in ps), abs(k / 20 - old), k / 20) for k in range(0, 31))[2]
        return round(old + max(-STEP, min(STEP, best - old)), 2)
    before = {c: k_for(cal, c) for c in CATS}
    if len(done) >= MIN_FIT: cal['default'] = step(done, cal['default'])
    for c in CATS:
        ps = [p for p in done if p['category'] == c]
        if len(ps) >= MIN_FIT: cal['by_category'][c] = step(ps, before[c])
    cal['updated'], cal['resolved'] = dt.date.today().isoformat(), len(done)
    save(CAL, cal); print(json.dumps(cal)); print(f'(changes start at {MIN_FIT} resolved predictions)')

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = ap.add_subparsers(dest='c', required=True)
    x = s.add_parser('import'); x.add_argument('symbol'); x.add_argument('file')
    x = s.add_parser('reaction'); x.add_argument('date'); x.add_argument('symbols', nargs='+')
    x = s.add_parser('baserate'); x.add_argument('symbol'); x.add_argument('--days', type=int, required=True)
    g = x.add_mutually_exclusive_group(required=True); g.add_argument('--above', type=float); g.add_argument('--below', type=float); g.add_argument('--between', type=float, nargs=2)
    x.add_argument('--ref', type=float); x.add_argument('--since', default='2016-01-01')
    for n in ('validate', 'publish'): s.add_parser(n).add_argument('report')
    s.add_parser('posttime').add_argument('ids', nargs='+')
    for n in ('due', 'score', 'learn'): s.add_parser(n)
    a = ap.parse_args(); globals()['cmd_' + a.c](a)
if __name__ == '__main__': main()
