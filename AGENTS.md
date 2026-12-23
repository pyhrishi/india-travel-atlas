# India Travel Atlas: notes for coding agents

Live site: https://pyhrishi.github.io/india-travel-atlas/ (GitHub Pages serves the `main` branch root; there is no build step on GitHub).

## What's where
- `index.html` — the app (HTML, CSS and JS in one file), apart from the Toolbox. Edit it directly.
- `more.js` — the Toolbox: ten tools in one file (photo import, waterfall check, road trip narrator, horizon finder, Show the driver, the year plan, rare events, light planner, trip film, Guess the place). It defines `window.MORE=function(A){…}`; `index.html` calls it once at start-up, hands it the helpers it needs, and uses what it returns as `X` (`X.views`, `X.after`, `X.place`, `X.placeTools`, `X.fillPlace`, `X.homeCard`, `X.trip`, `X.discover`, `X.driver`). A helper from `index.html` must be added to that hand-over list before `more.js` can use it.
- `data/places/<state-slug>.json` — every place, full detail. Shape: `{"places":[{...}]}`. Each place has
  `n` (number, unique within the state, never reuse or renumber), `name`, `district`, `category`, `g` (group),
  `lat`, `lng`, `why` (one-line description), `tier` (`icon` | `top` | `gem`), `months` ([from, to]), `time`,
  and optional detail objects: `trek`, `park`, `wet`, `bird`, `cave`, `sky`, `rail`, `drive`, `gi`, `art`, `eat`,
  `beach`, `fall`, `fort`, `wild`, `stay`, `circ`.
- `data/index.json` — compact index of all places, **generated** by `tools/build_index.py`. Never hand-edit.
- `data/states.json` — state list with `count`, refreshed by `tools/update_counts.py`.
- `data/facts/<state>.json` and `data/facts/_unverified.json` — **written by the "Verify places" GitHub Action**
  (`.github/scripts/facts.py`). Each entry keyed by place `n`: `w` = matched Wikipedia title, `u` = URL, `x` = extract,
  `ll` = article coordinates. `_unverified.json` lists places with no matching article. Read these; don't edit them.
  To correct a wrong match, edit `facts.py`: add the place to `RIGHT_ARTICLE` (the exact title to use) or `MANUAL_ARTICLE_EXCLUSIONS` (no article).
- `data/photos.json`, `data/photo-credits.json` — written by the photo Actions. Don't edit.
- `data/reach.json` — nearest station/airport per place. After adding places run `python3 tools/update_reach.py [stations.json]` (DataMeet railways file). Places without an entry show no "Getting there" card.
- `data/time.json` — dates for "India through time" (the time map, dynasty pages, the "Through time" card on a place, and the Passport's history). Edited by hand. `p`: state → `n` → `[from, to, code, dynasties]`; `l`: a line and later chapters for iconic places; `dyn`: dynasties; `mom`: moments on the slider (a fourth value of 1 means Play stops there). The first letter of the code is how exact the date is (`e` exact, `c` about or a century, `d` decade, `p` only the dynasty is known, `h` something happened here), the second is the kind (`b` built, `f` founded, `o` opened, `h` event, `p` period). Only add a date a source gives; leave a place out rather than guess. When a place is removed, remove its date or move it to the entry that stays. Run `python3 tools/check_time.py` after editing.
- `data/local.json` — place and district names in the local script and in Hindi, **generated** from Wikidata by `python3 tools/build_local.py`. Fix a wrong name in that file's `DROP` or `HDROP` list, not in the data.
- `data/phrases.json` — the driver phrases in 13 languages with a romanised line. Edited by hand; checked by translating back, not by native speakers.
- `data/rare.json` — events for "Once in 12 years". Edited by hand; every one needs a source. Say `expected` when the date isn't announced yet, and leave a passed event in place (the app hides it).
- `data/extra.json` — heights for peaks, forts and passes, and which waterfalls run all year, go nearly dry in winter or sit below a dam, **generated** by `tools/build_extra.py`.
- `sw.js` — service worker. After changing data, `index.html` or `more.js`, run `python3 tools/bump_sw.py` so installed apps refresh their offline copy.

## After changing place data
```
python3 tools/build_index.py      # needed when name, lat/lng, category, tier, months, time, district or detail fields change
python3 tools/update_counts.py    # needed when places are added or removed
python3 tools/bump_sw.py
```
`why` lives only in `data/places/*.json`, so a description-only change needs just `bump_sw.py`.

## Rules
- Write JSON with `ensure_ascii=False, indent=1` to keep diffs small.
- Always `git pull --rebase` before you start and before you push: the GitHub Actions commit to `data/facts/` and `data/photos.json` often.
- Every push to `main` triggers the "Verify places" workflow; a new waiting run replaces an older waiting one. Batch your changes into few pushes.
- Never delete a place without the owner (Hrishikesh) approving the list first. When a duplicate goes, add `old -> kept` to `MERGED` in `index.html` so saved marks and old links follow it, and never reuse its number.
- Facts must be checkable: when you change a description, base it on the matched Wikipedia article (`data/facts`) or another reliable source. No marketing words ("must-visit", "breathtaking", "hidden gem").
- Indian English spelling; place names as commonly signposted.
- Test by serving the folder (`python3 -m http.server`) and opening it in a browser; check the console for errors.
