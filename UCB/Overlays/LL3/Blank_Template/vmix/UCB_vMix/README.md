# UCB vMix template · Black Winter

49 XAML titles (event-neutral copy of the LL3 set: no venue, partner, QR or check-in pages; three partner pages with logo image fields), with the same art and positions. Built from the HTML screens; **not yet opened in vMix**, so do one rehearsal pass (checklist at the bottom).

## 1. Install (once)
1. Download this branch as a ZIP and extract it. Move the `UCB_vMix` folder to **`C:\UCB_vMix`** (titles point there).
   Somewhere else? Right-click `Fix-Paths.ps1` > Run with PowerShell; it repoints every title to wherever the folder is.
2. `Fonts\`: select all > right-click > **Install for all users** (Oswald, Cinzel, Pirata One). The titles also load them from the folder; installing is the backup.
3. Open `Feed\UCB_vmix_feed.py` and set `PUB` (your published sheet link) and the `gid` of each tab in `TABS`.
4. Install **Python 3** (python.org, tick "Add to PATH"). No packages needed.

## 2. Every show
1. Double-click **`Start-Feed.bat`** and leave it open. Every 4 s it reads the published Google Sheet and writes
   `Feed\out\UCB_feed_tekken8.csv` and `Feed\out\UCB_feed_sf6.csv` (one row, ~970 columns named like the title fields).
2. vMix > **Data Sources** > Add > Excel/CSV > add both CSVs > first row is header > auto refresh 1 s.
3. Add Input > Title > pick a `.xaml` from `Titles\`. Make a second copy of any title you need for SF6.
4. Title Editor > each field marked **FEED** in `UCB_vMix_Fields.csv` > Data Source: `UCB_feed_tekken8` (or `_sf6`) > the column with the **same name** > row 1. Map explicitly (don't leave Auto).
   Fields marked **TYPE** (commentators, sponsors, schedule, team battle, history/profile) are typed in the Title Editor; their defaults are already filled in.

## 3. Layers
- Full-screen titles: **`your background video`** (looping video input) underneath, title on top.
- Camera / replay titles: fire at the back, the camera or replay input sized into the window, title on top. Window positions (1920×1080):

| Title | Window(s) x, y, width × height |
|---|---|
| Live_01 countdown | 240, 200, 1180 × 664 |
| Live_05 desk · Live_07 interview · Live_08 replay | 240, 196, 1440 × 810 |
| Live_06 on site + online · Live_09 wrap-up | 90, 300, 860 × 484 and 970, 300, 860 × 484 |
| Live_03 in-game + cam (right) | 1612, 786, 288 × 162 |
| Live_04 in-game + cam (left) | 20, 786, 288 × 162 |

- In-game titles (Live_02–04): **no fire**; put them over the game input. The bar sits at the bottom centre, clear of the health bars.

## 4. What is live vs typed
- **From the feed:** live match (players, scores, round, up next), Up Next/Now Fighting/Results, in-game bar, replay line, the whole bracket at 16/32/64 players (seeds, scores, top-8 views, Grand Finals, champion, Champion's Path, Top 3/5/8), Match History (latest 6 results), Redemption board, chip standings and queue.
- **Typed:** commentator plates, interview, countdown labels, sponsor lines, schedule, upcoming events, raffle, team battle (type `ELIMINATED` into a player's `_out` field), Head to Head and Player Profile.
- The HTML versions in `HTML\` do the extra logic live (history stats, profile, ticking countdowns, crimson double-down names, winner highlights). Put `your background video` in `HTML\assets\` and use **Copy live URL for vMix** in each file for a Browser input if you'd rather use those.

## 5. Limits of the XAML versions
- Double down shows as ` DD` after the name (no crimson). Winners aren't auto-highlighted.
- Countdown fields are static text; use a vMix countdown or the HTML version for a ticking clock.
- Redemption pot shows `TBA`. To show it, set `SHOW_POT = True` in `Feed\UCB_vmix_feed.py`.
- Bracket size is detected from start.gg round names; force it with `SIZE_OVERRIDE` in the feed script.

## 6. Rehearsal checklist
- [ ] Every title loads; art, logos and fonts show (no missing-image boxes).
- [ ] Feed window says "wrote …" every 4 s; vMix data sources refresh.
- [ ] Live_02 in-game bar over a real Tekken 8 and SF6 match: nothing covers health bars, timer or meters.
- [ ] Long names shrink to fit; scores of 0 show.
- [ ] Camera windows line up with the camera inputs.
- [ ] Bracket fills after a test set is reported on start.gg.
