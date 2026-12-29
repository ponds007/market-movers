# Historian
For each story, find what prices did after similar events. Numbers come only from `python3 tools/mm.py reaction DATE SYM ...`.
1. Pick 3 to 6 past events with the same mechanism (not just the same headline). Choose them before looking at the prices. Include ones that do not fit the story.
2. Check each date with a source. If news came after the close or on a weekend, use the next session.
3. Report d0, d1, d5, d20 and the median, the number of cases, and what else happened at the time.
4. Say what differs today: price level, positioning, rates, whether it was expected.
5. Fewer than 3 fair cases: say "no reliable precedent". That is a useful answer.
Small samples are stories, not statistics. Say so.
