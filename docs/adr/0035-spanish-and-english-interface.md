# 0035 — Spanish and English interface, chosen from the browser and changeable any time

- Status: accepted
- Date: 2026-12-12

## Context
The page was English only. The owner asked that it use the language of the person's browser, and that the person can
change it whenever they want from the left bar, in a menu with Español and English, with the right one already
selected. `doctor.md` also listed "Spanish UI" as a missing requirement for its first users.

## Decision
- **Two message files** (`lang_en.js`, `lang_es.js`) with the same keys, loaded by `i18n.js` (`t(key, values)`,
  `{name}` placeholders). No library and no build step. English is the fallback for any missing key.
- **Which language:** the address (`?lang=es`) if given, else the person's last choice (`localStorage` `ptt-lang`), else
  the first language in `navigator.languages` that we have, else English. A browser in French gets English; one that
  lists French then Spanish gets Spanish.
- **The menu** is a globe button in the left bar (the top bar on narrow screens), with the language in use written on
  it (`ES` or `EN`) and a menu with Español and English where the one in use is checked. It is an ARIA menu: Escape
  and a click outside close it. Changing the language redraws everything immediately and does not touch the connection:
  nobody leaves the call, and each person reads the call in their own language.
- **Fixed text** in the page is marked `data-i18n` (text) and `data-i18n-attr` (attributes such as `aria-label`,
  `placeholder`, `title`); text the code builds goes through `t()` and is redrawn by a listener when the language
  changes (the whole meeting view is redrawn from the last message the server sent). Dates use the chosen language.
- **State is code, not words.** A participant's state used to be the English word and also a CSS class; it is now a
  code (`speaking`, `pending`, `hand`, `waiting`) and the words come from the messages. This also fixed the "taking the
  turn" colour, which never matched its CSS class.
- **CSS cannot translate**, so the empty-queue text moved from a CSS string to an attribute the messages fill in.
- **A test keeps the two files honest** (`tests/test_i18n_files.py`): same keys, same placeholders, nothing copied
  untranslated, every key the code or the markup asks for exists, no key is left unused, and no visible text in the
  markup is outside the message system.

## Consequences
- Adding a text now means adding a key to both files, or the suite fails.
- The server sends no human text, so it needs no translation; refusals are close codes the page words itself.
- Not translated: the audio library's own errors, names people type, and the project documents (they stay English).
  The language is per device, not per meeting.
- Spanish is neutral (tú, "palabra" for the floor, "mano levantada" for the raised hand); it was written by us, not by
  a native review, and the longer Spanish lines needed layout fixes (badges, header row) that were checked only at a
  desktop and an iPhone-size window.
- Adding a third language is one file and one entry in `i18n.js` and the menu.

## Alternatives Considered
| Option | Why not |
|--------|---------|
| A translation library (i18next and similar) | A dependency and a build for two languages and ~150 messages |
| Choose the language on the server from `Accept-Language` | The page is static and cached by a service worker; the choice also has to change without a reload |
| One language per meeting | Each person reads their own screen: the meeting does not need to agree |
| Translate in the DOM by searching English text | Fragile, and the tests would then depend on the translation |

## Links
- Related: ADR 0020 (page), 0023 (phone layout), 0027 (`doctor.md`, Spanish UI), 0031 (service worker caches the files)
