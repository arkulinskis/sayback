---
name: sayback
description: Context, workflow and recipes for Spoken Miles (formerly Sayback; folder sayback-app, key sayback), the user's Anvil app built as native Anvil Forms (Python + HTML templates, a layout, custom components, RepeatingPanels). The shop + listening app for the Spoken Miles car audio courses (Spanish, French and Italian for English speakers, English for Spanish speakers): a language chooser, ad landing pages per language, Stripe checkout (lifetime, bundle, gifts), offline saving, and a member library that plays the 600 lessons with progress, car mode and EN/ES. Load this before any feature request, bug fix, restyle, content change or deploy for this app.
---

# Spoken Miles (formerly Sayback): working on the app

**What it is:** the store and player for Spoken Miles (renamed from Sayback 2026-11-23; domain spokenmiles.com planned;
the course is in `Documents/CLAUDE/sayback`, the audio in `Documents/CLAUDE/sayback-audio`: 4 courses (en-es, en-fr, en-it,
es-en) × 5 levels × 30 lessons × 45 min). Pages: `#landing` chooser, `#learn/<spanish|french|italian>` ad pages, `#es`,
`#gift`, `#gift/card/<code>`, `#redeem/<code>`, `#downloads` (Offline). Costs/pricing: `Documents/CLAUDE/sayback/PRICING.md`. Visitors: sales page (`#landing` EN,
`#es` ES) -> free account -> lesson 1 free -> buy (Stripe Payment Link) -> library. Members: `#home` library,
`#lesson/<course>/<code>` player + phrase sheet, `#buy`, `#thanks`, `#profile`. Admin: sales, waitlist, Shop & setup.

**Where it lives:**
- Folder `C:\Users\arkvi\Documents\CLAUDE\sayback-app\` = the git clone of **github.com/arkulinskis/sayback**, branch `master`.
  "git" layout: the folder *is* the Anvil app. Anvil pulls master; pushing is the deploy. Live: https://spokenmiles.com
  The folder is `sayback-app` because `sayback` is the course project.
- Made from `C:\Users\arkvi\Documents\CLAUDE\APP_MAKER\template-forms` (native Anvil Forms, Nov 2026). Anvil's own agent
  skills describe the same model: `client-forms`, `data-models`, `server-code`, `client-modules`, `anvil-yaml`
  (github.com/anvil-works/anvil-agent-references; see APP_MAKER/ANVIL_NOTES.md, "Native Anvil Forms").
- **README.md** lists every feature. Keep it up to date.

**What the user wants (2026-11-23):** "a proper project like the others" selling Spanish, Italian and French **in the car**
("let's focus on the car"); works in the background; lifetime purchase; download everything, or by level, or by lesson
pack, or stream; sell as a **gift** ("to their dad who wants to learn"); ads land on the right page; the main point:
this method actually gets you speaking, unlike Duolingo (say it fairly: no disparaging claims). Earlier: "build the
sales page for the product we created" + "we are trying to get all the learners to buy this", people listen in stolen moments (car, cleaning), specific sales focus (Expert Secrets: the Stolen-Minutes
Method, big domino = speaking out loud in time you already lose, three false beliefs, stack, guarantee; no fake
testimonials or scarcity). Design "Morning commute": bg #eef2f4, ink #14212b, brand tail-light orange #b53b18 (bright
#e4572e = `--c-signal`, decoration only), road teal #196b7b, asphalt `--c-road`; Bricolage Grotesque + Atkinson
Hyperlegible; 14px radius, soft low shadows; dark "windshield" panels (hero, Up next, player) in both modes.
Audio delivery chosen: listen in the app, files in a private Cloudflare R2 bucket. Claude assumes
details and builds; Claude deploys. Mobile-first: every page must fit 390 px. Light and dark.

## Workflow for any change

1. `git pull --ff-only` (Anvil commits "Edited ..." when the user changes something in the IDE; read those commits).
2. Edit: a page's template and Python side by side (`client_code/Pages/X/form_template.html` + `__init__.py`).
3. `python tools/check.py` (no -I) -> **ALL CHECKS PASSED**: Anvil's validator (`anvil validate`, type-checks every
   template and Python file against Anvil's API), JS syntax, asset hashes (`tools/assets.py`), server tests.
   Needs the Anvil CLI once: `npm install -g @anvil-works/anvil-cli`.
4. `python -I tools/ui_test.py` (Docker Desktop running) -> **ALL UI TESTS PASSED**: the folder runs as-is in the
   open-source Anvil App Server (container `sayback-dev`) and headless Chrome walks tools/ui/flow.js, phone.js
   (true 390 px, no sideways scroll), admin.js and a11y.js (axe-core WCAG 2.2 AA on every page, light + dark, plus
   keyboard checks). Client edits show on reload; server edits need `--restart`. `--only a11y.js` runs one script.
   `--shots DIR` = screenshots of every page, desktop + phone, light + dark, guest + member: Read them.
5. Commit only your files as arkulinskis with the Co-Authored-By line; `git push origin master`.
   New tables/columns: tell the user to accept the **Schema Mismatch** alert ("The schema of the source code is correct").

## Architecture

```
anvil.yaml                 startup: module `startup`; db_schema; services; head_html (fonts, Prepsto, theme assets with ?v=)
client_code/
  startup.py               get_me, Privacy & Terms kit, router.start()
  router.py                PAGES (who may open each page), NAV (main menu), _form (page -> Form), go/href/replace
  state.py                 me(), call() (expected {"ok": False} -> toast + None), toast(), store, set_attr, dates
  auth.py                  sign in / up / reset / Continue with Google / sign out
  legal.py                 Privacy & Terms (installed from APP_MAKER/legal-kit; don't edit here)
  Layouts/Shell            header + account menu + footer + phone tab bar; slot "content"; refresh(page)
  Pages/                   Landing, Auth, Home (EXAMPLE), Profile, Admin (overview, feedback, users, demo data)
  Components/              custom components (Initials = the example); wrap any JS engine here
  Items/                   RepeatingPanel item templates: NavLink, ItemCard (EXAMPLE), FeedbackRow, UserRow
  Dialogs/                 dialog Forms for alert(): AddItem (EXAMPLE)
server_code/               common.py (C.*), Accounts, Admin, DemoData, Feedback, ExampleItems (EXAMPLE), SchemaCheck
theme/assets/              app.css (tokens + pages + the role layer), icons.css (generated), app-kit.js, theme.css
                           (loading spinner), icon.svg + PNGs (tools/make_icons.py)
tools/                     check.py, assets.py, build_icons.py, make_icons.py, ui_test.py + ui/, live/drive.mjs, testing/
```

## How things are done here

- **Page** = `client_code/Pages/X/` with `<anvil-form layout="Sayback.Layouts.Shell"><anvil-block slot="content">`
  and `class X(XTemplate)` taking `args=()` (the URL parts after `#x/`). Register it in router.py: `PAGES`, `_form`,
  and `NAV` if it belongs in the menu (max 4). Add its address to tools/ui/phone.js and its journey to flow.js.
- **The layout is reused between pages** (open_form keeps the Shell when the layout matches): anything in the Shell
  that depends on the user or the page goes in `Shell.refresh(page)`.
- **Navigation** = plain `<a href="#page">`; in code `router.go("page", arg)`; build links with `router.href`.
- **Static copy** = plain HTML in the template. **Text that changes** = a `Label` (role for the look).
- **Actions** = Anvil `Button` + `@handle("name", "click")`, roles `["btn", "btn-primary", "ic-plus"]`. Button roles
  are aliases of `.ui-btn` in app.css: `btn-primary`, `btn-ghost`, `btn-danger` + `btn-solid`, `btn-sm`, `btn-lg`,
  `btn-icon`, `btn-block`. Icons: role `ic-<name>` on Buttons/Links, `<i class="ic ic-<name>">` in HTML
  (names in app-kit.js `UI.ICONS`; add one there and run tools/build_icons.py).
- **Inputs** = TextBox / TextArea / DropDown / CheckBox (styled by app.css through `.ui input`, `.ui textarea`).
  Read `.text` / `.selected_value` / `.checked`; `pressed_enter` for Enter.
- **Plain HTML that changes** = `anvil:name="x"`, then `self.x.visible`, `self.x.classes["on"] = ...`,
  `self.x.style[...]`; attributes with `state.set_attr(self.x, "href", ...)`. Native clicks:
  `anvil:on-dom:click="self.x_click"` + `def x_click(self, event)`.
- **Lists** = `RepeatingPanel` + an `Items/` Form; never build repeated HTML strings. Bind fields in the item template
  (`bind:text="self.item['title']"`). Grid/flex CSS goes on the panel's items container: `.anvil-role-<role> > div`.
  Item -> page: `self.parent.raise_event("x-something", ...)` + `panel.add_event_handler("x-something", ...)`.
  Role `contents` lets a panel's items join the surrounding grid.
- **Dialogs** = a Form in `Dialogs/`, `alert(Form(...), buttons=[], role="app-dialog")`; it closes itself with
  `self.raise_event("x-close-alert", value=...)`. Yes/no: `confirm(text, title=..., buttons=[("Cancel", False), ("Delete", True)])`.
- **Toasts** = `state.toast(msg, "ok" | "error")` (Anvil Notification with roles).
- **Server calls** = `state.call("fn", ...)` for normal flows (expected `{"ok": False, "error"}` -> toast, returns None);
  a page that shows a friendly state instead (not found, private) calls `anvil.server.call` and checks `ok` itself.
  Server functions: `@anvil.server.callable(require_user=True)`, `C.require_user()` / `C.require_admin()`, ownership
  checks, return plain dicts (`C.ok(...)` / `C.fail("...")`), never other people's emails. Tables are `client: none`.
- **JavaScript** only for engines Python is too slow for (canvas, SVG drawing, WebGL, audio, maps, PDF): put it in
  `theme/assets/<name>.js`, load it in head_html (then `python tools/assets.py`), wrap it in one Python module
  (`from anvil.js import window`) and/or a `Components/` custom component. Little Hero Books is the worked example.

- **Accessibility (WCAG 2.2 AA, the legal bar; 2026-11-04)**: tools/ui/a11y.js runs axe-core on every page (light +
  dark, guest + member) and fails on serious problems; add new pages to its PUBLIC/MEMBER lists. The rules:
  - Text colours reach 4.5:1 on every surface: check new tokens (`--c-faint`, `--c-accent` used as text, status
    colours on their `-soft` fills). Text on good/bad/warn fills is `var(--c-on-status)` (white light, ink dark).
  - Every field has a name: wrap it in `<label class="ui-field"><span>Caption</span>...</label>`, or
    `state.set_control_attr(box, "aria-label", "...")` when the caption isn't a label (set it AFTER `.items` on a
    DropDown: Anvil rebuilds the select). Name/email/phone/password get `autocomplete` (set_control_attr).
  - The page's title Label is a heading: `state.heading(label, 1)` (one per page; Labels render as divs).
  - Toggle buttons say they're on: `.ui-seg` buttons get aria-pressed from the "on" class automatically (app-kit.js);
    elsewhere `state.set_control_attr(btn, "aria-pressed", ...)`. Never `role="tablist"` without real tabs.
  - Messages that appear are read out: roles msg-error/msg-note get role alert/status automatically; other changing
    Labels: `state.live(label)`. Hidden text just for screen readers: Label role `sr`.
  - When a click redraws a RepeatingPanel, keep the keyboard's place: give the item's button a `data-key` and call
    `state.refocus(panel, key)` after the event (PlanPlate's Items/Chip). Buttons have no `.focus()`: `state.focus(btn)`.
  - Images: content images get real alt text (photos: their caption); decorative ones `alt=""`; a Button icon image
    is set to alt="" automatically. Hidden anti-spam fields: `tabindex=-1`, `autocomplete=off`.

- **Design kit (2026-11-05)**: `APP_MAKER/design/README.md` is the bar for every visual change (craft floor, the
  "AI-made" tells, motion rules, worst-case data). app.css carries its CSS between `design-kit:start/end` (easing and
  duration tokens, browser surfaces, text wrapping, press feedback, gentle reduced motion): every transition uses
  `--ease-*` / `--dur-*`, no `ease-in`, no `transition: all`, no eyebrow labels, no gradient text. Checks:
  `python -I APP_MAKER/tools/design_check.py sayback` (source; check.py prints its summary) and tools/ui/design.js
  (rendered, desktop + phone, inside ui_test.py; add new pages to its PUBLIC/MEMBER). Deliberate exceptions:
  `design-ok: <rule>` comment on the line.

- **Player and timelines (2026-12-26)**: `sb-player.js` takes `line` (10 base-36 characters per phrase, see
  `server_code/Timeline.py`). After re-rendering lesson audio run `python tools/make_timelines.py`, or Again / Next / trip
  stops land in the wrong place. Without `line` the old code path runs (old offline packs): keep both.
- **In the car**: car mode has play, Again, Next, Save, Exit and nothing else. No reading, no choices, no games there.
  Anything that asks for reading goes behind "I'm parked" (`#parked`).
- **Paid text never goes in this public repo**: trip pack phrases live in the table `pack_lessons` (Admin > Trip pack imports
  `Documents/CLAUDE/sayback/trip-pack/trip-pack.json`); Québec scripts in `Documents/CLAUDE/sayback/quebec/`.
- **Teachers**: `Teachers.shown` is empty until an admin lists a real person. Never write copy that hints at a review.
- **Text in `prop:text`** is not translated by itself: list the names in `i18n.texts(self, ...)`, then run
  `python tools/i18n_keys.py` (0 missing) and `python tools/i18n_es.py`.

## Recipes

- **New table or column:** `db_schema` in anvil.yaml (same shape as the existing tables, `client: none`), then add it
  to server tests. Deploy, then the Schema Mismatch step. Personal data -> the legal kit (below).
- **New server function:** in a server module + tests in tools/testing/test_server.py (happy path, bad input,
  someone not allowed; public ones in `PUBLIC`).
- **Demo content:** DemoData.py (`is_demo=True`, `DEMO_TABLES`, children first).
- **Restyle:** tokens at the top of app.css (light and dark blocks), fonts in head_html, the spinner in theme.css
  (`python -I APP_MAKER/tools/loaders.py apply sayback <preset>`), `LEGAL_THEME` in startup.py.
- **Icon:** edit theme/assets/icon.svg, `python -I tools/make_icons.py`, then `python tools/assets.py`.

## App recipes

- **Thinking-time cues** (`server_code/cues_data.py`, ~220 KB, imported only when a lesson opens): the end of every
  recall prompt (plan event `t + pd`, kinds recall/review, not `new`), 3 base-36 digits per cue in deciseconds.
  `python tools/make_catalog.py --cues-only` rebuilds just them; the full run rebuilds both. get_lesson sends `cues`
  only for unlocked lessons. sb-player.js holds (pauses) for `think` seconds when media time crosses a cue, never
  right after a seek, and the pause handler ignores the hold so the UI stays "playing".
- **Trip length / weekly goal / rest day:** sb-player.js `planStop()` = first of marks[1], marks[2] after
  start + minutes*60 - 120, planned on play (not on resuming from a hold); doStop seeks back to the mark so the saved
  position = the pep talk. Listening.streak_of = one forgiven miss per 7 days; goal_of/set_goal use table
  `listener_prefs` in try/except (works before the Schema Mismatch is accepted; the browser keeps `sb.goal` meanwhile).
- **Never lose your place:** Pages/Lesson mirrors every tick to `sb.pos.<course>.<code>` = [position, ms, unsent]
  (newer than get_lesson's `updated` wins), keeps failed `listened` in `_unsent` (sent with `queued=True`, server cap
  600 s), and on the player's `failed` event fetches get_lesson once and `swap()`s the new link in at the same second.
- **A lesson or sentence changed** (in `sayback/content`): re-render there, then here `python tools/make_catalog.py`,
  `python tools/make_landing_lists.py`, and re-upload with `sayback/tools/upload_r2.py` (skips unchanged sizes).
- **Prices / Stripe links / free lessons / test audio address:** Admin > Shop & setup (app_settings `shop`,
  `audio_base`, `free_lessons`). Real audio: App Secret `r2_url` = `r2://KEY:SECRET@ACCOUNT/BUCKET` (Audio.py signs
  6-hour links, AWS SigV4, checked against AWS's own example in the server tests).
- **Products (2026-11-26):** Shop.PRODUCTS: `<short>1`..`<short>5` (kind `level`, $15), `<short>all` (kind `complete`, $59),
  `trio` ($119); `<short>up` is legacy (never offered, checkout maps it to `all`). client_reference_id = `<row id digits
  with _>-<product>`. Offers (products_for): the next missing level (or `want`, from a locked lesson's #buy/<course>/<product>)
  + the rest of the course at max(0, complete - level x owned) + trio. A level costs min(level, rest); price 0 -> checkout
  grants it free (source `included`). Credit only with `stripe_secret_key` (Checkout Sessions via anvil.http, tested with
  the http mock); Payment Links fallback = fixed prices. Prices saved before 2026-11-26 (no `level` key) are ignored.
- **Spanish text:** templates mark English with `data-t` (attributes `data-ta`); Python uses `i18n.t("...")`. Add the
  Spanish in `tools/i18n_es.py`, run it (it rewrites sb-i18n.js and lists anything missing). The sales pages are two
  separate Forms (Landing, LandingEs): change both. Admin stays English.
- **Hero clip:** `tools/make_hero.py` cuts ~90 s of L1-01 per course to `APP_MAKER/media/public/sayback/<course>-hero-v1.mp3`
  + timings in sb-hero-data.js; deploy media with `firebase deploy --only hosting:arkvital-media --project arkvital`.
  Change the file name (v2) when a clip changes (cached for a year).

## Gotchas

- UI tests: `admin.js` runs first and points the audio at `tools/testing/audio_server.py` (127.0.0.1:8799, byte ranges,
  maps bucket names to the rendered files). drive.mjs has `--autoplay-policy=no-user-gesture-required`. Engines expose
  `SB._player` / `SB._road` for tests. Set `window.UI_READY = false` before clicking a link in a test, or the wait passes
  on the old page. Visiting `#es` switches the app to Spanish: tests call `SB.setLang('en')` before signing up.
- Player/hero are JS engines (sb-player.js, sb-road.js) wrapped by Components/Player and Components/RoadDemo; both stop
  on hide and the router calls `leave()` on the old page.
- `in-page links`: `<a href="#offer" data-scroll>` scrolls (router), any other `#x` routes. Links with ?utm_ don't reload.
- Prepsto: claude@claude.com is at the 60-link limit, so `__PREPSTO_CODE__` is still a placeholder (check.py lists it).


- The local App Server (1.18) lags hosted Anvil: no `HtmlComponent.attrs` (use state.set_attr), `Notification(role=)`
  raises (state.toast falls back), notifications are `.anvil-alert[data-notify]`, components are wrapped in
  `<anvil-dropzone>` (app.css: `display: contents`). app.css styles both. Test on hosted Anvil too for big changes.
- Anvil's alert() without `large=True` is a 300 px modal: our role `app-dialog` widens it.
- Headless Chrome: Anvil's service worker breaks reused profiles (drive.mjs bypasses it); phone width needs device
  emulation (`MOBILE=390,844`), windows can't go below ~500 px.
- `require_secure_passwords` rejects leaked passwords: tests use random ones.
- Heredocs in the Bash tool mangle quotes: write files with the Write tool.
- A script's `el.focus()` doesn't always match `:focus-visible`, so tests check focus rings through the CSS rules,
  not computed styles. Never put `outline: none` on `input:focus` without `:not([type=checkbox]):not([type=radio])`.
- Never write Anvil's theme-colour token pattern (percent, `color:`, name, percent) in theme.css.

## Privacy & Terms (legal kit)

From `C:/Users/arkvi/Documents/CLAUDE/APP_MAKER/legal-kit`: change `apps/sayback.json`, then there
`python -I build.py sayback && python -I install.py sayback` (writes theme/assets/legal-kit.js,
client_code/legal.py, server_code/legal_server.py and the head_html tag), then `python tools/assets.py` and deploy.
Sign-up keeps the tick box (`legal.consent_field()` in Pages/Auth). Feedback = Prepsto only ("Submit feedback").
- Client and server modules share ONE Python package: a server module can't have the same name as a client
  package or module (server `Items.py` + client `Items/` = "Cannot resolve imported module"). The template's example
  server module is `ExampleItems.py` for that reason.

## Spoken Miles recipes (2026-11-23)

- **Courses and products live in `client_code/courses.py`** (imported by client AND server; the server test harness copies
  it into its temp package). ORDER, COURSES (slug, short, learner, target, lang, name, sample), FOR_LEARNER, PRODUCTS
  (`<short>1/all/up` per course + `trio`), product_for(course, kind). Catalog.COURSES = the ones lessons_data has.
- **A new language** (e.g. German for English speakers): in `Documents/CLAUDE/sayback` add a side file per level with
  `tools/merge_langs.py` (format in its docstring; `--check` then `--merge`), a COURSES line in `tools/sayback.py`
  (+ VOICES/LANG_CODE), `python tools/sayback.py all en-de`; here: courses.py entry, VALUES in Pages/Landing, switch links
  (Landing, Library, Buy, Downloads, Gift), `tools/make_catalog.py`, `tools/make_hero.py` (+ firebase media deploy),
  upload_r2.py course list, i18n, PRICING.md, Stripe links.
- **French has one Kokoro voice (ff_siwis, a woman):** the generator uses `how_full_one_voice` narration for it, and the
  translators SKIP masculine twins / prefer neutral wording. Italian has a woman and a man.
- **Ad pages:** `#learn/<slug>` (one template, `<span data-v="key">` filled from VALUES), `#gift`, `#es`, `#landing`.
  UTM before the hash (`/?utm_source=meta#gift`) or after it (`#learn/french?utm_source=...`) both work (ads.py).
  Admin > Ads builds links and counts sign-ups/buyers/revenue per source·campaign·page.
- **Gifts:** `Shop.checkout(product, gift=True)` -> ref `<user>-g<product>` -> webhook -> `Gifts.create`. Redeem =
  `Shop.grant(..., "gift", intent=gift's payment_intent)` so a refund locks it. Admin free codes: `admin_make_gift`.
- **Offline:** `theme/assets/sb-offline.js` (Cache Storage `sm-lessons-v1`, keys `/__sm_offline__/<course>/<code>.mp3|.json`),
  server `Listening.downloads_info` / `offline_pack` (signed links + offline_meta, max 30 per call). Saving needs the R2
  bucket CORS rule (README). Lesson page: saved -> blob URL; AppOfflineError -> `_offline_lesson()`. Startup caches the
  account in `sm.me`; offline, Library redirects to `#downloads`.

## Spoken Miles gotchas

- `window.SB._player` must be cleared on destroy (it is now): a stale player made tests read the previous page's player.
- Anvil's validator: annotate mixed dicts (`COURSES: dict`, `r: dict = {}`), no iterating a JS NodeList (use
  `window.Array["from"](...)`), RepeatingPanel rows via `getattr(row, "item")`.
- The thinking-time hold is skipped while `document.hidden` (background audio can't be restarted from a timer on phones).
- `upload_r2.py` skips files whose size didn't change: every re-rendered lesson is exactly 45:00 at 64 kbps (same size),
  so after re-rendering, upload with a fresh bucket or delete the old objects first.
- The Spanish/English lessons were re-rendered 2026-11-23 so the spoken intro says "Spoken Miles".
