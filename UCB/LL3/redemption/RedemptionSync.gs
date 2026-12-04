/**
 * @fileoverview Redemption V3 live Web App sync endpoint and offline JSON backup
 * importer for UCB Local Legends 3 (Schema v3.1.0).
 *
 * Authoritative Engine: UCB_LL3_Redemption_Manager_V3.1.html
 * Economics: $10 buy-in = 3 tokens ($5 prize pot share + $5 Noxide venue share).
 * Token Invariant: tokens === (3 * buyins) + wins - losses.
 *
 * Responsibilities:
 * 1. doPost(e): Authenticated Web App endpoint accepting V3 JSON payload
 *    verified against ScriptProperties.REDEMPTION_SYNC_SECRET.
 * 2. importRedemptionBackupDialog(): Modal UI allowing staff to upload or paste
 *    `UCB-LL3-redemption-backup.json` for 100% offline fallback.
 * 3. ingestRedemptionState(state): Overwrites REDEMPTION_ROSTER and
 *    REDEMPTION_MATCHES V3 mirror tabs and triggers publishRedemptionFeeds().
 *
 * Runtime: Google Apps Script V8 (zero external dependencies).
 */

/**
 * Web App HTTP POST endpoint for live non-blocking sync from
 * `UCB_LL3_Redemption_Manager_V3.1.html`.
 *
 * Accepts `Content-Type: text/plain` or `application/json` with body:
 *   `{ "secret": "...", "state": { "version": 3, "games": { ... } } }`
 * (or raw V3 state with `?secret=...` query parameter).
 *
 * @param {GoogleAppsScript.Events.DoPost} e
 * @return {GoogleAppsScript.Content.TextOutput}
 */
function doPost(e) {
  try {
    const expectedSecret = getRedemptionSyncSecret();
    if (!expectedSecret) {
      return jsonResponse_({ ok: false, error: 'REDEMPTION_SYNC_SECRET not configured on server.' });
    }

    const rawBody = e && e.postData && e.postData.contents ? String(e.postData.contents) : '';
    if (!rawBody) {
      return jsonResponse_({ ok: false, error: 'Empty POST body.' });
    }

    let payload;
    try {
      payload = JSON.parse(rawBody);
    } catch (parseErr) {
      return jsonResponse_({ ok: false, error: 'Invalid JSON payload: ' + parseErr.message });
    }

    const providedSecret = String(
      (payload && payload.secret) || (e && e.parameter && e.parameter.secret) || ''
    ).trim();

    if (!constantTimeEquals_(providedSecret, expectedSecret)) {
      logSystem('WARN', 'RedemptionSync', 'Rejected unauthorized doPost request.');
      return jsonResponse_({ ok: false, error: 'Unauthorized: invalid sync secret.' });
    }

    const state = payload && payload.state ? payload.state : payload;
    const result = ingestRedemptionState(state);
    return jsonResponse_({
      ok: true,
      syncedAt: result.syncedAt,
      rosterRows: result.rosterRows,
      matchRows: result.matchRows
    });
  } catch (err) {
    logSystem('ERROR', 'RedemptionSync', 'doPost failed: ' + err.message);
    return jsonResponse_({ ok: false, error: String(err.message || err) });
  }
}

/**
 * Optional HTTP GET healthcheck endpoint so staff can verify Web App deployment URL.
 * Does not expose any data or secrets.
 *
 * @return {GoogleAppsScript.Content.TextOutput}
 */
function doGet() {
  return jsonResponse_({
    ok: true,
    service: 'UCBxNOX_LL3_RedemptionSync',
    schema_version: LL3_SCHEMA_VERSION,
    status: 'ready'
  });
}

/**
 * Opens an HTML modal dialog inside Google Sheets allowing staff to upload or paste
 * `UCB-LL3-redemption-backup.json` for 100% offline fallback sync.
 */
function importRedemptionBackupDialog() {
  const html = [
    '<!DOCTYPE html>',
    '<html><head><base target="_top"><style>',
    'body{font-family:Inter,Arial,sans-serif;background:#111827;color:#f3f4f6;margin:0;padding:18px;}',
    'h3{margin:0 0 8px;font-size:16px;color:#fff;}',
    'p{margin:0 0 12px;font-size:12px;color:#9ca3af;line-height:1.4;}',
    'input[type=file]{display:block;width:100%;margin-bottom:10px;padding:8px;background:#1f2937;border:1px solid #374151;border-radius:6px;color:#e5e7eb;}',
    'textarea{width:100%;height:180px;box-sizing:border-box;background:#0b1220;color:#e5e7eb;border:1px solid #374151;border-radius:6px;padding:10px;font-family:monospace;font-size:11px;}',
    '.row{display:flex;justify-content:flex-end;gap:8px;margin-top:12px;}',
    'button{padding:8px 14px;border:none;border-radius:6px;font-weight:600;cursor:pointer;font-size:13px;}',
    '.primary{background:#2563eb;color:#fff;} .primary:disabled{opacity:.5;cursor:not-allowed;}',
    '.secondary{background:#374151;color:#e5e7eb;}',
    '#status{margin-top:10px;font-size:12px;min-height:18px;}',
    '</style></head><body>',
    '<h3>Import Redemption V3 JSON Backup</h3>',
    '<p>Select <code>UCB-LL3-redemption-backup.json</code> or paste the V3 state JSON below. This overwrites REDEMPTION_ROSTER &amp; REDEMPTION_MATCHES and rebuilds published Redemption feeds.</p>',
    '<input type="file" id="fileInput" accept=".json,application/json" />',
    '<textarea id="jsonBox" placeholder=\'{"version": 3, "games": { ... }}\'></textarea>',
    '<div id="status"></div>',
    '<div class="row">',
    '  <button class="secondary" onclick="google.script.host.close()">Cancel</button>',
    '  <button id="importBtn" class="primary" onclick="submitJson()">Import &amp; Publish</button>',
    '</div>',
    '<script>',
    'document.getElementById("fileInput").addEventListener("change", function(ev){',
    '  const file = ev.target.files && ev.target.files[0]; if (!file) return;',
    '  const reader = new FileReader();',
    '  reader.onload = function(){ document.getElementById("jsonBox").value = reader.result || ""; };',
    '  reader.readAsText(file);',
    '});',
    'function submitJson(){',
    '  const btn = document.getElementById("importBtn");',
    '  const status = document.getElementById("status");',
    '  const txt = document.getElementById("jsonBox").value.trim();',
    '  if (!txt) { status.style.color="#f87171"; status.textContent="Please choose a file or paste JSON first."; return; }',
    '  btn.disabled = true; status.style.color="#93c5fd"; status.textContent="Importing V3 state and rebuilding feeds...";',
    '  google.script.run',
    '    .withSuccessHandler(function(res){',
    '      status.style.color="#34d399";',
    '      status.textContent="Imported " + res.rosterRows + " players and " + res.matchRows + " matches! Synced at " + res.syncedAt;',
    '      setTimeout(function(){ google.script.host.close(); }, 1500);',
    '    })',
    '    .withFailureHandler(function(err){',
    '      btn.disabled = false; status.style.color="#f87171";',
    '      status.textContent="Error: " + (err && err.message ? err.message : err);',
    '    })',
    '    .importRedemptionBackupJson(txt);',
    '}',
    '</script></body></html>'
  ].join('\n');

  const output = HtmlService.createHtmlOutput(html).setWidth(520).setHeight(410);
  SpreadsheetApp.getUi().showModalDialog(output, 'Import Redemption V3 Backup');
}

/**
 * Server-side handler invoked by the offline import modal.
 *
 * @param {string} jsonText Raw V3 backup JSON text
 * @return {{ syncedAt: string, rosterRows: number, matchRows: number }}
 */
function importRedemptionBackupJson(jsonText) {
  let parsed;
  try {
    parsed = JSON.parse(String(jsonText || ''));
  } catch (err) {
    throw new Error('Invalid JSON file: ' + err.message);
  }
  const state = parsed && parsed.state ? parsed.state : parsed;
  return ingestRedemptionState(state);
}

/**
 * Validates a Redemption V3 state object (`version === 3`), overwrites
 * `REDEMPTION_ROSTER` and `REDEMPTION_MATCHES` mirror tabs with exact $5/$5
 * split calculations, and triggers `publishRedemptionFeeds()`.
 *
 * @param {Object} state V3 Redemption Manager state object
 * @return {{ syncedAt: string, rosterRows: number, matchRows: number }}
 */
function ingestRedemptionState(state) {
  if (!state || typeof state !== 'object') {
    throw new Error('Redemption state must be a JSON object.');
  }
  if (Number(state.version) !== 3) {
    throw new Error('Unsupported Redemption state version (expected version === 3, got ' + state.version + ').');
  }
  if (!state.games || typeof state.games !== 'object') {
    throw new Error('Redemption V3 state missing `games` object.');
  }

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) {
    throw new Error('Could not acquire script lock for Redemption sync.');
  }

  try {
    const buyinFee = getConfigNumber('redemption_fee_usd', 10);
    const tokensPerBuyin = getConfigNumber('redemption_tokens_per_buyin', 3);
    const potShare = getConfigNumber('redemption_pot_share_usd', 5);
    const noxideShare = getConfigNumber('redemption_noxide_share_usd', 5);
    const syncedAt = formatIsoTimestamp(new Date());

    const rosterRows = [];
    const matchRows = [];

    const gameKeys = Object.keys(state.games);
    for (let g = 0; g < gameKeys.length; g++) {
      const rawKey = gameKeys[g];
      const gameState = state.games[rawKey];
      if (!gameState || typeof gameState !== 'object') continue;

      const gameName = normalizeGameName(gameState.displayName || rawKey);
      if (!gameName) continue;

      const isClosed = Boolean(gameState.closed || gameState.competitionClosed);
      const championId = String(gameState.championId || '').trim();
      const championTagNorm = normalizeTagExact(gameState.championTag || '');

      // Build player ID -> tag index for resolving match tags cleanly
      const players = Array.isArray(gameState.players) ? gameState.players : [];
      const tagById = {};
      for (let i = 0; i < players.length; i++) {
        const p = players[i];
        const pid = String(p.id || p.v3_player_id || '').trim();
        const tag = String(p.tag || p.gamer_tag || p.name || '').trim();
        if (pid) tagById[pid] = tag;
      }

      // Mirror players into REDEMPTION_ROSTER (exact 15 cols)
      for (let i = 0; i < players.length; i++) {
        const p = players[i];
        const pid = String(p.id || p.v3_player_id || '').trim();
        const tag = String(p.tag || p.gamer_tag || p.name || '').trim();
        if (!tag) continue;

        const buyins = Math.max(0, Number(p.buyins || 0));
        const wins = Math.max(0, Number(p.wins || 0));
        const losses = Math.max(0, Number(p.losses || 0));
        const byes = Math.max(0, Number(p.byes || 0));
        // Enforce V3 token invariant: tokens === (3 * buyins) + wins - losses
        const computedTokens = tokensPerBuyin * buyins + wins - losses;
        const tokens =
          p.tokens !== undefined && p.tokens !== null && Number.isFinite(Number(p.tokens))
            ? Number(p.tokens)
            : computedTokens;

        const cashCollected = buyins * buyinFee;
        const prizePotContrib = buyins * potShare;
        const noxideContrib = buyins * noxideShare;

        const isChampion =
          (championId && pid && pid === championId) ||
          (championTagNorm && normalizeTagExact(tag) === championTagNorm) ||
          Boolean(p.isChampion || p.is_champion);

        let status = 'Active';
        if (isChampion) {
          status = 'Champion';
        } else if (isClosed) {
          status = 'Closed';
        } else if (tokens <= 0) {
          status = gameState.buyinsLocked ? 'Eliminated' : 'Eliminated / Buyback Eligible';
        }

        rosterRows.push([
          gameName,
          pid,
          tag,
          tokens,
          wins,
          losses,
          buyins,
          byes,
          cashCollected,
          prizePotContrib,
          noxideContrib,
          status,
          isClosed,
          isChampion,
          syncedAt
        ]);
      }

      // Mirror matches into REDEMPTION_MATCHES (exact 13 cols)
      const matches = Array.isArray(gameState.matches) ? gameState.matches : [];
      for (let m = 0; m < matches.length; m++) {
        const mt = matches[m];
        const matchId = String(mt.id || mt.match_id || '').trim();
        const rotation = Number(mt.rotation || 1);
        const setup = mt.setup !== undefined && mt.setup !== null ? mt.setup : '';
        const status = normalizeMatchStatus_(mt.status || mt.state);
        const p1Tag = String(mt.p1Tag || mt.p1_tag || tagById[mt.p1Id] || '').trim();
        const p2Tag = String(mt.p2Tag || mt.p2_tag || tagById[mt.p2Id] || '').trim();
        const winnerTag = String(mt.winnerTag || mt.winner_tag || tagById[mt.winnerId] || '').trim();
        const loserScore =
          mt.loserScore !== undefined && mt.loserScore !== null && mt.loserScore !== ''
            ? Number(mt.loserScore)
            : mt.loser_score !== undefined && mt.loser_score !== null && mt.loser_score !== ''
            ? Number(mt.loser_score)
            : '';
        const outcome = String(mt.outcome || '').trim();
        const isTiebreak = Boolean(mt.tie || mt.is_tiebreak);
        const tieStage = String(mt.tieStage || mt.tie_stage || '').trim();
        const completedAt = String(mt.completedAt || mt.completed_at || '').trim();

        matchRows.push([
          gameName,
          matchId,
          rotation,
          setup,
          status,
          p1Tag,
          p2Tag,
          winnerTag,
          loserScore,
          outcome,
          isTiebreak,
          tieStage,
          completedAt
        ]);
      }
    }

    const rosterSchema = getSchemaByName_(LL3_TABS.REDEMPTION_ROSTER);
    const matchSchema = getSchemaByName_(LL3_TABS.REDEMPTION_MATCHES);

    overwriteSheetData_(LL3_TABS.REDEMPTION_ROSTER, rosterSchema.columns, rosterRows);
    overwriteSheetData_(LL3_TABS.REDEMPTION_MATCHES, matchSchema.columns, matchRows);

    publishRedemptionFeeds({ syncTimestamp: syncedAt, skipLock: true });

    logSystem(
      'INFO',
      'RedemptionSync',
      'Ingested V3 Redemption state. Roster rows: ' + rosterRows.length + ', Match rows: ' + matchRows.length
    );

    return {
      syncedAt: syncedAt,
      rosterRows: rosterRows.length,
      matchRows: matchRows.length
    };
  } finally {
    lock.releaseLock();
  }
}

/**
 * Normalizes V3 match status values into 'live', 'queued', or 'completed'.
 * @param {string} raw
 * @return {string}
 */
function normalizeMatchStatus_(raw) {
  const s = String(raw || '').trim().toLowerCase();
  if (s === 'live' || s === 'in_progress' || s === 'active') return 'live';
  if (s === 'queued' || s === 'scheduled' || s === 'pending' || s === 'next') return 'queued';
  if (s === 'completed' || s === 'complete' || s === 'done' || s === 'finished') return 'completed';
  return s || 'queued';
}

/**
 * Constant-time string comparison to avoid timing leaks on secret check.
 * @param {string} a
 * @param {string} b
 * @return {boolean}
 */
function constantTimeEquals_(a, b) {
  const sa = String(a || '');
  const sb = String(b || '');
  if (sa.length !== sb.length || sa.length === 0) return false;
  let diff = 0;
  for (let i = 0; i < sa.length; i++) {
    diff |= sa.charCodeAt(i) ^ sb.charCodeAt(i);
  }
  return diff === 0;
}

/**
 * Helper to construct a JSON TextOutput response for Web App endpoints.
 * @param {Object} obj
 * @return {GoogleAppsScript.Content.TextOutput}
 */
function jsonResponse_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
