# RC News Desk

A static front page of news tiles built from newspaper RSS feeds. A Python script fetches the headlines, a scheduler
refreshes them, and the site is rebuilt and published to GitHub Pages. Each tile shows image, headline, source, time
and a link to the original article.

## Repository layout
```
external_config/        everything you configure (no code)
  sections.json           the sections (tabs): names, colours, keyword rules
  newspaper_sections/      one file per newspaper: its own sections mapped onto your sections (many-to-one, e.g. Sports, AFL, NFL -> sports)
  settings.json           the refresh schedule, adhoc-refresh rules, time-range and story-count choices, relay topic
src/                    all code
  fetch_news.py           fetches feeds, sorts stories into sections, writes site/news.json
  config.py, settings.py  load and validate the files in external_config/
  build_site.py           builds site/ (page + sections.json + papers.json + settings.json)
  scheduled_refresh.py    the 4-hourly scheduled refresh job (+ refresh_schedule.py: the slot maths)
  adhoc_refresh.py        the Refresh-button listener (adhoc refreshes)
  refresh_runs.py         the small GitHub helper both of them use
  check_images.py         image health report (diagnostic)
  web/index.html          the front page
  web/newspaper-list/     the Newspaper Homepage page (published at .../newspaper-list/)
test/                   tests (they use their own sample data and mocks, never external_config/)
.github/workflows/      update.yml (fetch + deploy), scheduled_refresh.yml (the 4-hourly timer), adhoc_refresh.yml (Refresh-button requests)
site/                   generated, not committed
```

## Configuring
- **Newspapers** (`newspaper_sections/<newspaper>.json`, one file each; the only list of newspapers): `newspaper`, `homepage`, optional `country`/`continent`, `feeds` (each `section`, `url`, optional `label`/`state`) and the section map below.
- **Sections** (`sections.json`): the order here is the tab order. Each has `key`, `label` and `color` (light and dark).
  There are no keyword or place rules: a story's section comes from its feed plus the newspaper's section map, and its
  country and continent are always its newspaper's (`country` / `continent` in its file; "Other" if it has none).
- **Settings** (`settings.json`): `refresh.manual_cooldown_minutes` (after a refresh finishes, no other refresh is
  accepted for this long; 360 = 6 hours), `refresh.min_gap_seconds`, `refresh.request_topic`, `time_ranges` (the
  "Fetch stories from" choices and default) and `article_counts` (the "Stories per section" choices and default).
  `schedule` (see below) is the 4-hourly scheduled refresh. The page checks the adhoc cooldown first (using
  `refresh.json`, written by every refresh, and the server's clock) and shows a "please wait" popup; the adhoc listener
  and the workflow check it again, so it cannot be bypassed. A failed refresh does not start a cooldown.
  A code push only redeploys the site with the headlines it already has.

A mistake in these files stops the build with a message naming the file, the entry and what to fix.
Set `NEWSDESK_CONFIG_DIR` to read the configuration from another folder.

## Scheduled and adhoc refresh (two separate jobs)
- **Scheduled** (`scheduled_refresh.yml`, `src/scheduled_refresh.py`): at fixed clock slots (`schedule.every_hours` from
  `schedule.first_slot` in `schedule.timezone`: today 00:00, 04:00, ... 20:00 India time) it starts the update workflow with
  the schedule's own `range_hours` (24) and `count` (3000 per section). It keeps time itself, checks that a scheduled run
  really succeeded for the slot, retries a failed one (`retries`, `retry_gap_minutes` apart) and, after being down, catches up
  the newest missed slot. A cron every 30 minutes restarts the chain if it ever stops. Adhoc refreshes never count as the
  scheduled one and never move a slot. Slot maths: `src/refresh_schedule.py`.
- **Adhoc** (`adhoc_refresh.yml`, `src/adhoc_refresh.py`; no button on the page now, start it from GitHub Actions):  with the chosen range and count, obeying
  `refresh.manual_cooldown_minutes`; refused while any refresh is running. It replaces the headlines until the next slot.
- `update.yml` has a `kind` input (`scheduled` or `adhoc`; scheduled skips the cooldown) and never cancels a refresh in
  progress; a newer one waits its turn. The run is named "Refresh (scheduled)" / "Refresh (adhoc)".
- `refresh.json` records `refreshed_at`, `kind` and `last_scheduled_at`. The landing page has no Refresh button or range/count options any more; it shows an "Updated 2 hours ago" box (with the exact time, and a green, amber or red dot for fresh, late or failed). The old text: "Last Refresh" (with its kind),
  "Last scheduled" after an adhoc refresh, and "Next Refresh" = the next slot (counted from `schedule` in `settings.json`);
  "due (delayed)" when a slot is more than `catchup_grace_minutes` late.

## Running locally
```
python3 src/build_site.py          # page + config-derived files into site/
python3 src/fetch_news.py          # fetch and write site/news.json (WINDOW_HOURS / ARTICLE_COUNT env vars optional)
python3 -m http.server -d site     # preview
python3 -m unittest discover -s test     # or: python3 -m pytest test
```
Tests need PyYAML for the workflow checks; the browser tests need Playwright and Chrome and skip themselves without.

## The page
- Tabs (sections), continent chips, one Newspapers tree (tick a country for all its newspapers, or expand it to pick newspapers), and search
  that apply on top of the other filters. Reset clears every selection.
- **Newspaper Homepage** (link beside the headline; the arrow opens it in a new tab) is a separate page at
  `newspaper-list/`: filter by continent, then country, search by country or newspaper, pick one newspaper, and a
  front-page style tile shows its 4 most recent headlines from the latest refresh. Clicking the tile opens the
  newspaper's own homepage in a new tab. The chosen paper is kept in the address (`#paper=Name`) so it can be shared.
- Each section shows 50 stories, "Show more" adds 50 up to the story count kept by the last refresh, then
  "No more articles available."
- Refresh (top right) needs no login: it posts the chosen time range and story count to a public ntfy.sh topic
  (`refresh.request_topic`); the adhoc listener job checks the topic about every 30 seconds and starts the update workflow.
  The button stays disabled until the run finishes, then shows Last: Success or Failed. At most one refresh starts per
  `refresh.min_gap_seconds`; anything that is not a valid request is ignored.
- Many feeds only list their latest items, so long time ranges return what each feed still holds
  (Google News based sources honour the full range).

## Images
Each tile has the same 16:9 box. The fetcher picks the largest image in each feed and reads the article's `og:image`
when a feed has none; the page letterboxes odd shapes and falls back to a placeholder.

## Publish for free with GitHub Pages
Public repository, Settings -> Pages -> Source: GitHub Actions, then run "Update news and deploy" once.
The two timer jobs (`scheduled_refresh.yml`, `adhoc_refresh.yml`) restart themselves every ~3 hours; GitHub may delay its backup schedule and pauses scheduled workflows in repositories with no activity for 60 days.

## Newspaper section maps

`external_config/newspaper_sections/<newspaper>.json` maps a newspaper's own sections onto your sections:

```json
{"newspaper": "Hindustan Times",
 "section_map": {"sports": ["Sports", "Cricket", "US Sports"], "india": ["India News", "Delhi"]},
 "other": ["Videos", "Opinion"]}
```

A story is looked up by its feed tags (a tag such as `Sports,Cricket` counts as two) and by the folders in its web address (`/sports/cricket/...`). Names may be in any script (Bengali, Tamil, Devanagari ...): they are compared as written, ignoring case and punctuation. Every match adds that story to the mapped section, on top of the section of the feed it came from. There are no keyword rules: a story is in its feed's section plus whatever the map gives. A newspaper is on the site only if it has a file here. Pilot: Hindustan Times, Times of India, India Today, Deccan Herald. `legacy_newspapers.json` is the old, unused list.

## Home page and section tabs

- **Home** (`/`) shows the refresh controls (Refresh, Last/Next Refresh, "Fetch stories from", "Stories per section") and the Today's Picks panels (see Panel tiers below); there is no row of section buttons. Picks change on every page load, after a refresh, and with each panel's Shuffle button.
- **Section pages** (`/?section=<key>`) hold the filters, the Newspapers panel and the stories, and show nothing about refreshing. The headline reads "RC News Desk – {Section}" and links back to Home.
- Clicking a panel's title (or *Open section*) opens that section in its own browser tab (named `rcnd-<key>`); if that tab is already open it is just brought forward. A new tab starts with default filters; each tab keeps its filters in its URL and its own sessionStorage, so reloads restore them and tabs never affect each other.

## Repeated headlines

On every refresh, `src/dedupe.py` removes repeated headlines inside each section, across all newspapers: headlines at least 90% similar (character based, after lower-casing and dropping punctuation and a trailing " - Newspaper") count as the same story and only one is kept. The copy with an image, the longer summary and the longer headline wins. A story dropped in one section but kept in another stays only in the one where it was kept. This runs before the per-section story cap, so the cap fills with distinct stories.

The de-duplication is a self-contained step: `fetch_news.py` calls only `dedupe.apply(items) -> (items, removed)`, which never changes its input, never adds or reorders stories and touches only each story's `sections`. The method inside `src/dedupe.py` (threshold, similarity, speed-ups) can be changed or replaced without touching the fetcher, the page or `news.json`'s format, and `test/test_dedupe.py` checks that contract. If the step ever raises an error, the refresh carries on without it.

## Landing-page panels

The Home page is a stack of fixed panels, each a `<section class="hpanel">` with a title bar in `src/web/index.html` (currently one **Today's Picks - <section>** panel per section, built by the page script, then **Newspaper Homepage**). The Newspaper Homepage panel shows the separate `newspaper-list/` page inside the panel (there is no link to it) and grows to the height that page reports. To add a feature, add another `hpanel` section inside `#homeview` (and fill it from the page script); section pages never show the panels.

**The Newspaper Homepage panel is removed from the landing page for now.** The `web/newspaper-list/` page still exists and is still built; to bring the panel back, add a `<section class="hpanel" id="panel-papers">` with an `<iframe id="papersframe">` inside `#homeview` (`layout.js` and `layout.css` already handle it).

**Panel tiers.** Each section in `external_config/sections.json` can set `"tier"` (1, 2 or 3; default 3), `"rank"` (the order inside its tier; default the order in the file) and a one-line `"description"` (shown under the name; used for tier 1). Tier 1 panels are large (two to a row): a coloured banner with the name, the description and an *Open section* button, then a lead story with a wide picture and four picture headlines. Tier 2 panels (three to a row) have the same banner and show a lead story with a picture and two picture headlines (three stories). Every tier 3 section shares ONE panel with a tab per section; it shows five stories of the open tab: two large ones side by side, then three compact picture headlines, and its Shuffle, Maximise and *Open section* act on that tab. **Maximise** shows five stories with pictures on any panel (the Standard ones are the first of the five), and **Shuffle** changes only that panel (or the open tab). Tiers are stacked in that order. Section names in `sections.json` are written without the word "News".

Panels start compact (**Standard**): each holds five random stories (fewer if the section has fewer), with its own **Shuffle** (only that panel changes) and a title that opens the section in its own tab; the Newspaper Homepage panel spans the whole row, and the Newspaper Homepage panel has a short, scrollable view, one panel per row. Each panel's title bar has a **Maximise** button that gives that panel the whole window (a Today's Picks panel then shows the same five stories, side by side and with their pictures; Standard goes back to text only; only **Shuffle** changes the five, and stories with a picture are preferred when picking) (it becomes **Standard**; Esc also restores it). Only one panel is maximised at a time.

### Layout module

The page layout is separate from the page logic: `src/web/layout.css` (panels, compact/maximised states, headline link, landing-page-only section buttons) and `src/web/layout.js`. `index.html` (stories, filters, refresh) uses only three calls into it: `Layout.openSection(key)`, `Layout.applyMode({home, section, label})` and `Layout.setMax(panel, on)`, so the layout can be reworked without touching the page logic. Both files are published next to `index.html` by `build_site.py`.

Story-card styling (section tiles and the landing-page featured cards) is in `src/web/cards.css`; `index.html` keeps only the page chrome, colours and filter controls.

## Header pictures (external_config/backgrounds/)
The landing page and each section page have a picture behind the header. Pictures live in `external_config/backgrounds/<place>/`
(`landing/` or a section key such as `sports/`); every image file in a folder is in that place's set and the page shows one
at random per visit. Add or delete files to change a set; the next refresh/build (`src/backgrounds.py`) rebuilds `site/backgrounds/`
and `backgrounds.json`. No folder or no files = plain header. The page side is `src/web/backdrop.js` + `backdrop.css`.
The starting set is code-drawn SVG; replace or extend it with AI-made images (see external_config/backgrounds/README.md).

## Regional News
Indian outlets whose headlines are not in English (Hindi, Marathi, Gujarati, Tamil, Telugu, Kannada, Malayalam, Odia, Assamese, Garo ...) have every feed set to the `regional` section ("Regional News") and an empty `section_map`, so their stories appear only there (not in Indian News or the topic sections). Bengali outlets stay in Bengali News with their topic maps. To move an outlet in or out, change the `section` of its feeds in `external_config/newspaper_sections/<paper>.json` (and give it a `section_map` if its stories should also appear in topic sections).

## Section page buttons: continents, topics, or none
The row of buttons above a section's stories depends on the section:
- **Continents** (All, Asia, Europe ...) is the default.
- **None**: set `"continent_filter": false` on the section in `external_config/sections.json` (Bengali, Regional and Indian News do, because every story there is from India).
- **Topics**: add `external_config/topics/<section key>.json` (none are on right now; the previous settings of India, World, Bengali and Regional are kept in `external_config/topics/_off/` and can be moved back up). Two modes:
  - `"mode": "headlines"` (Bengali News): the buttons are the names, places and events that trend in the headlines of the section's stories at the last refresh (e.g. a cyclone or a person in the news). A word must appear in at least `min_count` headlines (default 8) from at least `min_newspapers` newspapers (default 1); the commonest `max_topics` (default 12; Bengali uses 20) become buttons. Case endings are merged (কলকাতার, কলকাতায় = কলকাতা), two words that always go together become one phrase, everyday words are ignored (list in `src/topic_words.py`; add yours under `stopwords`), `hide` lists words that are never a topic, and `native_only` ignores English words in the headline.
  - `"mode": "states"` (Regional News): the buttons are the states of the section's newspapers, written `English (local-language name)`, e.g. `Maharashtra (महाराष्ट्र)`, with the story count. The state comes from the newspaper's own file: `"state": {"en": "Maharashtra", "local": "महाराष्ट्र"}`, or a list of such objects for a paper that serves several states (it then appears under each). A newspaper with no `state` (a national paper) shows only under All.
  - default `tags` mode: the buttons are the most frequent feed tags (`min_count` default 5, `max_topics`), with `merge` (`{"Sports · খেলা": ["Sports", "খেলা"]}`) to combine names and `hide` for tags such as "Top Stories". Names compare without case or punctuation, in any script.
  Each button shows its story count; clicking one narrows the list to it (it is kept in the page address like the other filters, and Reset clears it).

## English headlines (Regional News)

Regional News has a **Show in English** button (top right). It swaps each headline for its English translation, keeps the original underneath, and makes the search box match the English words. Translations are made at refresh time by the open-source IndicTrans2 model on the GitHub runner (free): each new Regional News headline is translated once and carried over from the previous `news.json` (same link and headline). A story without a translation, because the time budget ran out or the model skipped it, keeps its own headline; the next refresh continues. The button appears only when the section has translations.

- `external_config/translation.json`: `section` (default `regional`), `model`, `budget_minutes` (default 30), `max_new_per_run` and `newspaper_language` (Devanagari and Bengali-script papers that are Marathi or Assamese rather than Hindi or Bengali).
- **One-time setup**: the model is gated on Hugging Face. Create a free account, open https://huggingface.co/ai4bharat/indictrans2-indic-en-dist-200M and accept the terms, create a *read* token (Settings > Access Tokens), then add it as the repository secret `HF_TOKEN` (Settings > Secrets and variables > Actions). Without the secret the translation steps are skipped and everything else works as before.
- The first refresh after setup translates the backlog (newest first, up to the budget); later refreshes translate only new headlines.

## Page loading (small per-section data files)

`src/split_news.py` runs at the end of every deploy and splits `site/news.json` into `site/data/<section>.json` (every story of that section) and `site/data/home.json` (a pool of the newest stories per section, picture stories first, for Today's Picks). A section page downloads only its own file and Home only the pool; the browser re-checks the file with the server and gets "not changed" (nothing downloaded) until the next refresh. If a data file is missing, the page falls back to the whole `news.json`. `news.json` is still produced (the newspaper-list page reads it) and is the source the data files are rebuilt from, including on a code push.
