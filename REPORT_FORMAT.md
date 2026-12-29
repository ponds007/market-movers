# Report format

`runs/<id>.json`, where id = `YYYY-MM-DD-<session>` (Pacific date; session is preopen, midday, close, weekahead or extra).

```
{
 "id", "date", "session", "published_at": "ISO time with offset",
 "headline": "one plain sentence", "summary": "2 to 4 plain sentences",
 "market": [{"symbol","label","price","change_pct","asof"}],
 "watchlist": [{"symbol","label","price","change_pct","asof","note"}],
 "items": [{
   "id": "n1", "title", "category": "geopolitics|fed|policy|macro|investor|company|crypto",
   "impact": "high|medium|low", "tickers": [],
   "what": "2 or 3 sentences in our own words", "why_it_matters": "one sentence",
   "posts": [{"handle","url": "https://x.com/HANDLE/status/ID","posted": "ISO time or null","says": "our short paraphrase"}],
   "verification": "confirmed|reported|unverified",   confirmed = a primary source or two independent outlets
   "confirmed_by": [{"name","url"}],
   "reaction": "what prices did so far, with numbers and as-of time",
   "history": {"summary", "cases": [{"date","event","symbol","d0","d1","d5","d20"}], "limits": "why this may not apply"},
   "challenge": {"news": "what is unproven or disputed", "strongest_counter", "verdict": "stands|weakened|rejected"}
 }],
 "predictions": [{
   "id": "<report id>-p1", "item_id", "symbol", "category",
   "claim": "plain sentence with symbol, level and date",
   "rule": {"type":"close_above|close_below","level"} or {"type":"close_between","low","high"},
   "due": "YYYY-MM-DD", "days": sessions until due (UTC days for crypto), "ref_price",
   "base_rate": from mm.py, "p_initial": forecaster, "p_raw": after the skeptic,
   "why", "wrong_if", "skeptic": "why the number moved or did not"
 }],
 "calendar": [{"date","time","event","why"}],
 "coverage": {"accounts_checked": [], "accounts_failed": [], "notes"}
}
```

`mm.py publish` adds `p`, the published probability: `base_rate + k * (p_raw - base_rate)`, with k from `docs/data/calibration.json`.
Stocks settle on the regular-session close. Crypto settles on the midnight UTC close. Unadjusted for later splits: void by hand and explain.
