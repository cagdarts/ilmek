# İLMEK

A snake arena for kids: browser version and Anbernic RG40XXH version, one set of rules.

- Build: `python3 tools/build.py`. Test and pack: `bash tests/run_all.sh` (must end with `ZINCIR TAMAM`).
- `web/sim.js` and `device/ilmek/sim.py` must stay identical in behaviour: whole numbers only, 30 steps a second. `tests/parity.*` compares them. Change numbers in `shared/rules.json`.
- `device/ilmek/data`, `rules.json` and `trig.json` there, `build/` and `dist/` are generated. Edit `tools/` or `shared/` instead.
- The handheld version may use only Python's standard library (3.8 syntax) and SDL2. Keep a frame well under 33 ms on the device.
- Text: Turkish in the code, passed through `say()`; the English of both versions is in `shared/en.json`. A text without an entry there stays Turkish. The game opens with the language menu (mode `lang`); page text around the web game uses `data-tr` / `data-en`.
- Clips: `tools/clips.py`; the console drawing around `docs/handheld.webp` is `tools/handheld.py`. Never use product photos or logos. Web page for cagdasagirtas.com/ilmek: `tools/site.py`, then copy `dist/site/` into that site's `public/`.
- The page's own Content-Security-Policy in `web/index.html` blocks every outside connection. Keep it that way: it covers the downloadable `dist/ilmek.html`.
- The one exception is the page on cagdasagirtas.com: `web/site.html` loads GA4 (events `game_start`, `game_end`, `game_away`) and `tools/site.py` opens the policy for Google Analytics only. It reads `window.__ilmek`; keep analytics out of `web/game.js`. `tests/site.js` checks both sides.
- Release: raise `version` in `shared/rules.json` (both versions show it on the first two screens), add the version to "What's new" in `README.md` and "Yenilikler" in `README.tr.md`, run the tests, then attach `dist/Ilmek-Anbernic.zip` and `dist/ilmek.html` under the same names, so the `latest/download` links keep working.

Product rules: no ads, no purchases, no accounts. No tracking and no network use in the downloadable and handheld versions; the website page measures visits and play time with GA4, and says so. Everything is original; never copy another game's art, names, sounds or layout.
