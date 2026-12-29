"""Self-check of the scoring maths in a throwaway copy. Run: python3 tools/test_mm.py"""
import datetime as dt, importlib.util, json, os, tempfile, types
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mm.py')
spec = importlib.util.spec_from_file_location('mm', src); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
T = tempfile.mkdtemp(); m.ROOT = T
m.LEDGER, m.CARD, m.INDEX, m.CAL = [m.P('docs/data/' + f) for f in ('predictions.json', 'scorecard.json', 'index.json', 'calibration.json')]
os.makedirs(m.P('prices')); os.makedirs(m.P('docs/data/reports'))
d, rows, c = dt.date(2015, 1, 1), [], 100.0
while d <= dt.date(2026, 12, 28):
    if d.weekday() < 5: rows.append((d.isoformat(), c)); c += 1 if len(rows) % 2 else -1
    d += dt.timedelta(days=1)
open(m.pfile('XX'), 'w').write('date,open,high,low,close\n' + ''.join(f'{a},{b},{b},{b},{b}\n' for a, b in rows))
assert m.baserate('XX', 1, {'type': 'close_above', 'level': 100}, 100, '2016-01-01')[0] == .5
r = m.react('XX', rows[10][0]); assert r['d0'] == round((rows[10][1] / rows[9][1] - 1) * 100, 2)
def rep(n, date, due, p_raw, level):
    i = f'{date}-close'
    return {'id': i, 'date': date, 'session': 'close', 'published_at': date + 'T14:30:00-08:00', 'headline': 'h', 'summary': 's', 'market': [1], 'coverage': {'x': 1},
     'items': [{'id': 'n1', 'title': 't', 'category': 'macro', 'impact': 'low', 'what': 'w', 'verification': 'reported', 'history': {'summary': 'x'}, 'posts': [{'handle': 'a', 'url': 'https://x.com/a/status/1'}], 'challenge': {'news': 'n', 'strongest_counter': 's', 'verdict': 'stands'}}],
     'predictions': [{'id': f'{i}-p{k}', 'item_id': 'n1', 'symbol': 'XX', 'category': 'macro', 'claim': 'c', 'rule': {'type': 'close_above', 'level': level}, 'due': due, 'days': 1, 'ref_price': 100, 'base_rate': .5, 'p_initial': .9, 'p_raw': p_raw, 'why': 'w', 'wrong_if': 'x'} for k in range(1, n + 1)]}
f = m.P('r.json'); a = types.SimpleNamespace(report=f)
json.dump(rep(20, '2026-12-01', '2026-12-02', .9, 1000), open(f, 'w')); m.cmd_publish(a); m.cmd_score(None)
card = m.load(m.CARD, {}); assert card['overall']['n'] == 20 and card['overall']['hits'] == 0 and card['overall']['brier'] == .81 and card['overall']['brier_base'] == .25
before = open(m.LEDGER).read(); m.cmd_publish(a); assert open(m.LEDGER).read() == before, 'published predictions must stay locked'
m.cmd_learn(None); cal = m.load(m.CAL, {}); assert cal['by_category']['macro'] == cal['default'] == .9, cal
bad = rep(1, '2026-12-01', '2026-12-05', .9, 1); assert any('trading day' in e for e in m.problems(bad))
bad = rep(1, '2026-12-01', '2026-12-02', .99, 1); assert any('p_raw' in e for e in m.problems(bad))
ok = rep(1, '2026-12-01', '2026-12-02', .5, 1); ok.update(id='2026-12-01-extra2', session='extra'); ok['predictions'][0]['id'] = '2026-12-01-extra2-p1'
assert not m.problems(ok), m.problems(ok)
ok['id'] = '2026-12-01-close2'; assert m.problems(ok)
print('ALL TESTS PASS')
