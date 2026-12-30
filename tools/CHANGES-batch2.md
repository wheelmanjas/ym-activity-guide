# Batch 2 changes: /home/claude/ux/fix2/site/

Output: `/home/claude/ux/fix2/site/` is the whole static site. Upload the folder as it is: no build step.

| File or folder | What it holds |
|---|---|
| `index.html` | 382 KB raw, 98 KB with brotli. The original was 2.83 MB raw, 806 KB brotli. |
| `data/a/<id>.json` | 256 activity write-ups (155 YM, 101 YW). |
| `data/x/<id>.json` | 14 combined activities. |
| `data/c/<id>.json` | 41 campout pages. |
| `img/quarry.webp` | 59 KB, 900x668. This was the 158 KB base64 JPEG inside the HTML. |
| `_headers` | Cloudflare Pages cache rule: images cached for 1 day. |

How it was built:
- Starting point: `/home/claude/ux/fix2/index.orig.html`, a byte-for-byte copy of the repo's `index.html` (batch 1 included).
- Build script: `/home/claude/ux/fix2w/build.py`. Every text replacement checks that its anchor appears exactly the expected number of times.
- The repo was not touched (`git status` is clean). Nothing was committed, pushed or published.

Tests are in `/home/claude/ux/fix2w/` and their output is saved next to them. Screenshots are in `/home/claude/ux/fix2w/shots/`.

## Results summary

| Test | Result |
|---|---|
| `t_routes2.js`: every route, both sides, 1280x900 / 390x844 / 360x740 (219 YM + 165 YW routes per size) | 0 page errors, 0 sideways scroll, 0 side flips, 0 "Page not found", 0 undefined/NaN, 0 pages stuck on "Loading", every a-/x-/c- page shows its full write-up |
| `t_content.js`: write-up text, original single file vs split site | **325 of 325 pages identical**: all 256 activities, 14 combined on both sides, 41 campouts. Web addresses are normalized before comparing, because the new links shorten their display text. Main column, At a glance panel, headings and photo count all compared. |
| `t_fixes2.js`: batch-1 tests, now over http | **112 passed, 0 failed**. Two checks were updated on purpose: the Photos check now expects the new one-line link, and one phone tap scrolls the row into view first because the new, shorter nav moved that row under the pick bar. `go()` now waits for the page file to load. |
| `t_batch2.js`: new checks for this batch | **155 passed, 0 failed**. Run twice, both clean. |
| axe-core WCAG 2 A/AA on 10 routes (home, ideas, a-car, a-w1_mending_kit, x-c1, campouts, c-goblin, plan, series, leaders), at 1280 and 390 | **0 violations** |

## Speed

Test conditions:
- Slow 4G (562.5 ms round trip, 180 KB/s down) plus 4x CPU slowdown, at 390x844. These are report 4's settings.
- Brotli compression, as Cloudflare Pages serves it, with Google Fonts blocked.
- Median of 5 runs. Script: `perf.js`, output in `perf.out`.

| Page | Before | After |
|---|---|---|
| `#home` usable | 5.26 s (787 KB) | **1.20 s** (96 KB) |
| `#ideas` first card on screen | 5.47 s | **1.37 s** |
| `#a-car` opened directly from a link | 5.30 s | **1.74 s** |
| `#c-goblin` opened directly | 5.26 s | **1.72 s** |
| Open a card that was on screen for 2.5 s | 0.09 s | **0.09 s** (fetched in the background) |
| Open a card that was never on screen | 0.11 s | 0.71 s (one round trip, about 3 KB) |

Each page has its own small file, about 3 KB compressed. That is faster than one big file per side, which would be about 300 KB compressed for YM: roughly 2 s extra on Slow 4G for the first card.

Files are fetched early in three cases:
- Cards that stay on screen for 0.8 s. This is skipped when the phone has Data Saver on.
- A link the user touches, hovers over or tabs to.
- The page the user is opening, while a short "Loading the full plan…" state shows.

Fonts are no longer render-blocking. On a real phone this also removes a round trip to Google before the first paint. The sandbox blocks Google, so I couldn't measure that saving here.

## What changed, and how it was checked

### 1. Speed: big data split out
- **Removed from `index.html`:** DETAIL, DETAILW, CX and SRC, plus everything on CAMPS except the table fields. Each activity, combined or campout page is now its own JSON file. Numbered sources are written into each file, so `src.json` isn't needed.
- **Kept inline:**
  - The CAMPS table fields, plus a pin count.
  - A 20 KB `META` index, holding only what list pages need: status, draft, bishop approval, FSY topics, "done in our ward", and a short length.
  - Search still runs on inline data and covers everything it covered before.
- **Planner:** it only uses `YMGuide`, which is unchanged.
- **Loading:** an activity page shows its name, summary, cost and length, and "+ Add to pool" right away, with "Loading the full plan…". If the fetch fails, it shows "This page didn't load" with a **Try again** button.
- **Caching:** file URLs carry `?v=<content hash>`.
- **How it was checked:** the route and content tests above. `t_batch2` §1 holds the request (loading state shown, then the page) and aborts it (error, then Try again works).

### 2. Phone nav
- At 700 px and narrower, the nav is one sticky bar: the YM mark, the YM/YW switch and a **☰ Menu** button. Menu opens the 8 links in a list. It closes when you pick a link, press Escape, or tap outside it.
- The logo text is hidden at 520 px and below, because it doesn't fit beside the switch. It's still read by screen readers.
- At 340 px and below, the Menu button shows only its icon.

| Phone | Nav height before | Nav height after |
|---|---|---|
| 390x844 | 200 px (24%) | 63 px (7.5%) |
| 360x740 | 236 px (32%) | 63 px (8.5%) |
| 320x640 | — | 63 px (9.8%) |

- Desktop is unchanged.
- **How it was checked:** `t_batch2` §2 at three phone sizes, plus desktop.

### 3. Back button keeps your place
- Browser Back and Forward return you to where you were on any page: lists, activity pages, the campouts table.
- A fresh click, such as a nav link or a card, starts at the top.
- The new "← Back to ideas" link uses browser history when you came from the list, so it also returns to the same spot.
- **How it was checked:** `t_batch2` §3 at 1280 and 390.
  - Ideas list: 1852 → 1852 px on desktop, 5525 → 5525 px on a phone.
  - Forward to the activity page restores its spot too.
  - Campouts table restores its spot.
  - The nav link starts at the top.

### 4. Activity ideas: decluttered
- **Top of the page:**
  - The lead paragraph and the 3-step how-to are replaced by a one-line tip in the pool bar: "Open any idea for the full plan. Tap **+ Add to pool** on the ones your quorum wants, then plan your year." A **How it works** button opens the 3 steps, with corrected wording.
  - The pool bar shows the count once you have ideas.
- **Your mix:** hidden while the pool is empty. After that it's a one-line expandable "Your mix · N in pool".
- **Controls:**
  - Search, then a **Filters** group, then the category chips. On phones the category chips are one row that scrolls sideways.
  - Filters is folded on phones and always open on desktop. When it's folded, its label shows how many filters are on.
  - The Filters group holds: All / **One-night** / Series, the quorum or age-group menu, the topic menu, a "Mission & life prep" toggle chip, Only my pool, and Big screen (TV).
  - "Mission & life prep" replaces the one-option "Any focus" menu (YM only, 19 activities).
  - The topic menu now reads "Any FSY monthly topic / FSY topic 3: You can help with God's work (March)".
- **Cards:**
  - Every card has a facts line: cost, length and groups, e.g. "About $40 · 90 min · Deacons, Teachers".
    - 148 of 155 YM cards and all 101 YW cards show a length. The other 7 have no length in their write-up.
    - Length is shortened for cards; the full text stays on the page.
  - "✓ Vetted" is gone from cards and pages. Only "Needs leader review", "Draft" and "Bishop approval" still show.
  - Badges kept on cards: category, "★ N boxes", the status badges above, and "Done in our ward". That's an average of 1.8 per card, down from 8.2.
  - FSY tags now read "FSY topic 3: …". On cards they show only while a topic filter is on. Pages show all of them, under the heading "For the Strength of Youth monthly topic".
  - Combined cards got the same facts line and lost "Vetted".
- **First card position:**

| Screen | Before | After |
|---|---|---|
| Desktop 1280x900 | 877 px (not on the first screen) | 506 px |
| Phone 390x844 | 1638 px | 579 px |
| Phone 360x740 | — | 579 px |

- **How it was checked:** `t_batch2` §4 at 4 size/side combinations. Screenshots: `before_/after_ideas_390/1280.png`.

### 5. Search
- Search now also looks at:
  - the category name
  - the five-box names
  - focus tags
  - quorum or age-group names
  - simple word endings (cooking → cook, sports → sport)
  - a short synonym list (sports → basketball, volleyball, soccer, physical…; cook → food, meal, bake…; and money, jobs, service, spiritual, camping, cars, emergency, science/tech, water, snow, shooting, family history, mission).
- The old substring match still applies, so nothing it found before is lost.
- An empty result now says: "Nothing matches "…". Try a broader word like sports, cooking or service, or pick a category above."

| Search | YM before | YM after | YW after |
|---|---|---|---|
| "basketball" | 0 | 38 | 23 |
| "sports" | 0 | 38 | 23 |
| "cooking" | 5 | 22 (same as "cook") | 15 |
| "service" | 10 | 26 | 18 |

- "sports" covers every Physical & team activity (18 of them on YM).
- **How it was checked:** `t_batch2` §5, both sides.

### 6. Activity pages on phones
- Under the title there's a quick bar: cost · length · groups, plus **+ Add to pool**. For example, on #a-knife it starts at 400 px instead of at 9,325 px.
- Campout pages get the same bar with drive time · cost.
- Every activity, combined and campout page starts with **← Back to ideas** (or "← Back to combined activities" / "← Back to campout ideas").
- On desktop the quick bar is hidden, because At a glance is already beside the text.
- **How it was checked:** `t_batch2` §6.

### 7. Planner on phones
- The intro no longer says the pool is "on the right". It now says the pool sits beside the calendar on a computer and above it on a phone, and that you can drag ideas or tap an idea and then tap a date. Both sides were changed: the static HTML and the YM/YW text.
- The pool hint now starts with "Tap an idea, then tap a date to place it (or drag it onto a date)."
- The how-to step reads "Your pool shows up next to the calendar (above it on a phone)."
- **How it was checked:** `t_batch2` §7, and no "right side of the planner" text remains anywhere.

### 8. Accessibility and tap targets
- **Tap targets:** every button, select, input, summary, chip, "+ Add to pool", nav link and back link is at least 44 px tall at 700 px and narrower, planner included. `t_batch2` checks every visible control on #ideas, #a-knife, #campouts, #series and #plan (with a plan open) and found 0 under 44 px.
- **Colors:**
  - `--amber` is now `#8a4f0a`.
  - Category text colors were darkened in light mode only, where they failed: food, outdoor, emergency, careers, service, physical, campouts and combined.
  - The Service box color changed `#b06a1f` → `#93591a`.
  - `.tag.tg` is now `#245c96`, and tags are .75rem.
  - Dark mode is unchanged.
- **Skip link and focus:**
  - "Skip to content" is the first thing in `<body>`. It focuses the page heading without changing the hash.
  - After each route change, focus moves to the new `h1`, but not on the first load.
- **Head:** `<title>`, a new `meta description` and the claude meta tags are now in `<head>`.
- **"+ Add to pool" names:** each button carries a visually hidden activity name. Its accessible name is "+ Add to pool: Sew it yourself…", or "✓ In pool: …".
- **`.qtabs`:** now `role="group"` with `aria-pressed`, replacing a `tablist` that had no tabs.
- **Tables:** tables that scroll sideways are focusable, labeled regions. axe flagged this on phones.
- **How it was checked:** `t_batch2` §8. axe found 0 violations at both sizes.

### 9. Photos, pins, links in text
- **Photos:** the empty "Photos" box is gone. Pages without photos get one line: "Have a photo of this activity? Send it." (links to #submit). #a-quarry keeps its photo box and adds "Have another photo…".
- **Pins claim:** the home card now reads "41 spots by drive time from South Jordan, with costs, map pins for 40 of them, and a new-leader checklist". #c-miners has no pins, on purpose.
- **Links in text:**
  - Plain web addresses in write-ups and campout text are now links: full URLs, and bare site names ending in .gov/.org/.com/.edu/.net/.us. That's 128 distinct links.
  - The display text drops "https://www." and is shortened past 44 characters.
  - Left as text: emails, the teaching examples on #a-w5_code_webpage (`https://example.org`, `https://...`), and source labels that are already links.
  - Also linked by hand: "utahfireinfo.gov" in the campout checklist, and "camping.ChurchofJesusChrist.org" on Leader basics.
- **How it was checked:** `t_batch2` §9.

## Not done / notes
- **New planner finding (not fixed):** on phones the fixed blue "Placing …" bar can cover the bottom row of the calendar. You have to scroll that row up before tapping it. This showed up as a test failure once the nav got shorter.
- **Planner items from reports 2 and 4 that weren't in this batch:**
  - keyboard placement in the planner
  - focus trap in the New plan dialog
  - the toast covering the pick bar
  - 16 px planner inputs for iOS
  - series edge cases
  - example plan balance
- **Not opened:** the 128 newly linked addresses were not checked for dead links. A few bare names come straight from the text, for example `binghamcreekregionalpark.gov` and `sjc.utah.gov/police`.
- **Kept as is:**
  - The Big screen choice still persists between visits.
  - "Series" kept its name.
  - Leader basics' "Gatherers of Light and priests plan both" (batch 1 note) is still unchanged.

## Decisions for Jason
1. **How the site gets edited from now on.** Before, everything lived in one `index.html`. Now each activity, combined or campout page is its own small JSON file in `data/`, while names, summaries, costs and the planner are still in `index.html`. There are two ways forward:
   - (a) Treat `site/` as the source and edit the JSON files directly. Simplest. A file's `?v=` only changes when `build.py` is re-run, but the browser rechecks data files on every load, so a direct edit still shows right away.
   - (b) Keep a single-file master and re-run a split script before each deploy. `build.py` is tied to today's text anchors, so it would need a small generic version.
   - Also: the claude.ai artifact copy can't fetch files. If that copy matters, it needs to stay the single-file version.
2. **Cards show less.** They dropped the box tags (Skills/Service…), the quorum tags (now in the facts line), "Mission & life prep" and the FSY tags (shown only when you filter by topic). Everything is still on the activity page. Say if any of these should come back on cards.
3. **"Your mix" is folded** to one line once you have ideas. It used to always show full size.
4. **On phones the site name text is hidden.** Only the "YM"/"YW" mark and the Young Men / Young Women switch show. The other choice is a 2-row bar (about 100 px).
5. **Auto-linking bare site names.** It's helpful, but some names may not be real pages. Keep it, or limit it to full `https://` addresses?
6. **Trade-off on very slow phones:** opening a card that was never on screen takes about 0.7 s on Slow 4G, versus instant before. In exchange, every first visit loads about 4 s faster. On normal connections the difference is a few tens of milliseconds.
