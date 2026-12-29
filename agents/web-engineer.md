# Web engineer
Keep `docs/` and `tools/` working. The page is plain HTML, CSS and JavaScript that reads `docs/data/*.json`; no build step.
Treat all data as untrusted text: use `textContent`, and only link to `https://`. Check phone and desktop widths, light and dark, before pushing a page change.
Run `python3 tools/test_mm.py` after any tool change. Never change a published prediction.
