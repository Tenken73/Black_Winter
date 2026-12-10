# LL3 overlays · UCB x Noxide Local Legends 3 (Sat Dec 5)

Open any `LL3_*.html` in Chrome or a vMix Browser input. Keep `assets/LL3_fire-2.mp4` next to them (the fire is not inside the files).
**Clean view (new tab)** opens a frozen capture of the current view (your text as it is now, fire still playing).
For vMix: press **Copy live URL for vMix** and paste it into the Browser input (hides controls, keeps your text, keeps Sheet sync running).
Still graphics (check-in slides, schedule) are in `../graphics/`.
See-through windows (camera, replay, in-game bar) are transparent in the clean URL.

| File | Views | Stage screen |
|---|---|---|
| LL3_Brackets.html | Overall (16) · Winners top 8 · Losers top 8 · Grand Finals · 32-player pages · Champion's Path · Top 3 / 5 / 8 | 1 (Rotate) |
| LL3_Matchup.html | Up Next · Now Fighting · Match Results · Match History · Player Profile | 2 and 4 |
| LL3_Live.html | Pre-event countdown · In-game bar · Commentary on site · On site + online · Interview · Replay · Wrap-up · Socials · QR | stream |
| LL3_Broadcast.html | One page per sponsor (Rotate; UCB + Noxide pages carry a socials QR) · Starting Soon · Be Right Back · Halftime raffle · Thanks for Watching · Check-in UCB/Noxide/Black Winter · P1/P2 sides · Schedule · Upcoming · Socials · QR · Transition | 5 |
| LL3_Redemption.html | Board (on the hill, streak, pot, challenger, active players, total wins) · Standings · Match queue | stream / stage |
| LL3_TeamBattle.html | 5v5 Team Battle, loser off the sticks | stream / stage |
| LL3_MatchInfo.html | Omen vs Ravenger card: series score + who is on the sticks | stream / stage |

Art-only PNG per view (for vMix titles): `layers/LL3_<file>_L2_<view>.png`.
Rebuild after edits: `python layers/src/LL3_build_brackets.py`, `LL3_build_teambattle.py`, `LL3_build_screens.py` (needs `pip install playwright qrcode` + `playwright install chromium`).
Sheet links: `../LL3_Sheet_Links.md`.
History snapshot comes from `../data/LL3_HIST_*.csv`; replace those CSVs and rebuild to refresh.

Before results: with Sheet sync on, Brackets fills registered players from STARTGG_ENTRANTS by start.gg seed ("PROJECTED SEEDS", byes advance, redraws if seeds change). Real results take over as they arrive.

Double down: names turn crimson. Bracket = Edit → Double-down players (comma list), or automatic from the results tabs. Matchup/Live = P1/P2 double down fields, or automatic from OVERLAY_FEED.

Countdowns use your computer's clock: type a time like `3:25 PM` in Edit.
Print: `../graphics/staff/` (4x3 in tags + LL3_Staff_Tags_Letter.pdf). Video: `../video/LL3_Partners_Loop.mp4` (48 s loop, sponsors + QR).
Rebuild tags/video: `python layers/src/LL3_build_print.py`.
