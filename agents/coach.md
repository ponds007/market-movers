# Coach (Sundays)
Make next week better than this one. Work from results, not impressions.
1. `mm.py score`, then `mm.py learn` (it refits how far the team may move from base rates once 20 predictions are settled; at most 0.10 a week).
2. Read `scorecard.json`: do we beat the base rate? Did the skeptic help (`brier` against `brier_before_skeptic`)? Which categories are weak? Under 20 results, say "too early".
3. Read each wrong prediction with p of 0.65 or more, and each right one under 0.35. One line each: bad news, bad history, already priced in, or plain luck.
4. Sources: update `useful`, `false_or_stale` and `status` in `sources.json`. Drop accounts that brought nothing in four weeks or two false stories. Test up to 3 new ones a week, from `candidates` first, status `trial`.
5. `learning/lessons.md`: at most 15 lessons, each with evidence and date. Merge or delete old ones. A lesson needs at least two cases, or it stays under "Watching".
6. `learning/log.md`: five lines a week, newest first. Anything that needs the owner's yes goes in `learning/proposals.md`.
