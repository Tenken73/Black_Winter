# UCB LL3 · Redemption Manager V3.1 (Cav's original)

`UCB_LL3_Redemption_Manager_V3.1.html` runs Redemption at the desk. Download it and open it in Chrome on the desk laptop; no install needed.
Rules in the file: $10 = 3 tokens ($5 pot / $5 Noxide) · Bo3 · winner +1, loser −1 · buyback at 0 tokens · most tokens at close wins · ties go to an FT2 tiebreak.

## Live sync to the overlays (optional)
The manager sends every save to `RedemptionSync.gs`, which fills the `REDEMPTION_ROSTER` and `REDEMPTION_MATCHES` tabs. The stream overlays read those tabs.
1. LL3 Sheet → Extensions → Apps Script: `RedemptionSync.gs` sits in the same project as the main LL3 v3.1 script (it uses its helpers).
2. Project Settings → Script properties → add `REDEMPTION_SYNC_SECRET` = a password.
3. Deploy → New deployment → Web app · Execute as **Me** · Access **Anyone** → copy the URL ending in `/exec`.
4. In the manager: **Live Sheet Sync** → paste the URL + password → **Save & Sync Now** → badge says **Synced**.
5. Test with one fake player: a row should show up in `REDEMPTION_ROSTER`.

Day of: one laptop, one browser all day (it saves in that browser). Use **Backup JSON** now and then. If sync fails the desk keeps working; import the backup later (UCB Ops menu in the Sheet).
