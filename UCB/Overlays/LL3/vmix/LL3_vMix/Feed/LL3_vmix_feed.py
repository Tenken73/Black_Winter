"""LL3 vMix feed: reads the published Google Sheet tabs and writes one CSV per game whose column names
match the XAML field names, so every title can bind to the same file.

  python LL3_vmix_feed.py            # loops every 4 s, writes out/LL3_feed_tekken8.csv and out/LL3_feed_sf6.csv
  python LL3_vmix_feed.py --once     # one pass (test)

Only Python 3 is needed (no packages). In vMix: Data Sources > Add > Excel/CSV > pick the CSV > tick "first row is
header" > set auto refresh 1-2 s. In each title: field > Data Source > LL3_feed_<game> > column with the SAME name > row 1.
Fields that are typed by hand (commentators, interview, sponsors, schedule, team battle) are not in the feed.
"""
import csv, io, json, os, sys, time, urllib.request, datetime

PUB = "https://docs.google.com/spreadsheets/d/e/2PACX-1vTaAgteflchmzRCDyA80XsnOXJojjjDzfgLb3jkrETlINnvcKE528xwNv4Hblpd3Qp63DryqP3V843N/pub?gid={}&single=true&output=csv"
TABS = dict(overlay=1657737695, res_tekken8=1610380139, res_sf6=831957625, entrants=402715452, red_roster=0, red_matches=0)   # Redemption: add the gid of REDEMPTION_STANDINGS_FEED / _MATCH_FEED once published (kept off the public copy)
GAMES = {"tekken8": "Tekken 8", "sf6": "Street Fighter 6"}
SIZE_OVERRIDE = {"tekken8": None, "sf6": None}      # set 16 / 32 / 64 to force a bracket size
SHOW_POT = False                                     # Redemption pot stays "TBA" until True
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")

def fetch(gid):
    url = PUB.format(gid) + f"&t={int(time.time())}"
    with urllib.request.urlopen(url, timeout=20) as r:
        txt = r.read().decode("utf-8-sig")
    return [{k.strip(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(io.StringIO(txt)) if any(row.values())]

U = lambda s: (s or "").upper()

# ---------------- bracket (same logic as LL3_Brackets.html) ----------------
ROUNDS = dict(WR1=32, WR2=16, WR3=8, WQF=4, WSF=2, WF=1, LR1=16, LR2=16, LR3=8, LR4=8, LR5=4, LR6=4, LR7=2, LQF=2, LSF=1, LF=1, GF=1, GFR=1)
USED = {16: dict(WR1=8, WQF=4, WSF=2, WF=1, LR1=4, LR2=4, LR3=2, LQF=2, LSF=1, LF=1, GF=1, GFR=1),
        32: dict(WR1=16, WR2=8, WQF=4, WSF=2, WF=1, LR1=8, LR2=8, LR3=4, LR4=4, LR5=2, LQF=2, LSF=1, LF=1, GF=1, GFR=1), 64: ROUNDS}
LMAX = {16: 3, 32: 5, 64: 7}
def seedgen(n):
    a = [1, 2]
    while len(a) < n:
        m = len(a) * 2 + 1; a = [x for s in a for x in (s, m - s)]
    return [(a[i], a[i + 1]) for i in range(0, n, 2)]
SEEDS = {16: [(1, 16), (8, 9), (5, 12), (4, 13), (3, 14), (6, 11), (7, 10), (2, 15)],
         32: [(1, 32), (16, 17), (9, 24), (8, 25), (5, 28), (12, 21), (13, 20), (4, 29), (3, 30), (14, 19), (11, 22), (6, 27), (7, 26), (10, 23), (15, 18), (2, 31)],
         64: seedgen(64)}
LABEL = dict(WR1="Winners R1", WR2="Winners R2", WR3="Winners R3", WQF="Winners QF", WSF="Winners Semis", WF="Winners Final", LR1="Losers R1", LR2="Losers R2",
             LR3="Losers R3", LR4="Losers R4", LR5="Losers R5", LR6="Losers R6", LR7="Losers R7", LQF="Losers QF", LSF="Losers Semis", LF="Losers Final", GF="Grand Final", GFR="GF Reset")
import re
def rnum(t):
    m = re.search(r"round\s*(\d+)", t or "", re.I); return int(m.group(1)) if m else 0
def round_id(t, off, size):
    t = (t or "").lower(); L = "loser" in t
    if "reset" in t: return "GFR"
    if "grand final" in t: return "GF"
    if "semi" in t: return "LSF" if L else "WSF"
    if "quarter" in t: return "LQF" if L else "WQF"
    if "final" in t: return "LF" if L else "WF"
    n = rnum(t)
    if not n: return None
    if L:
        rid = f"LR{n + off}"; return rid if rid in USED[size] else None
    return {1: "WR1", 2: "WR2" if size >= 32 else "WQF", 3: "WR3" if size == 64 else "WQF"}.get(n)
def same(a, b): return a and b and a.strip().lower() == b.strip().lower()
def fin(m): return m["s1"] != "" and m["s2"] != "" and m["s1"].isdigit() and m["s2"].isdigit() and int(m["s1"]) != int(m["s2"])
def wn(m): return m["p1"] if int(m["s1"]) > int(m["s2"]) else m["p2"]
def ls(m): return m["p2"] if int(m["s1"]) > int(m["s2"]) else m["p1"]

def bracket(rows, size_override):
    maxl = max([rnum(r.get("round")) for r in rows if "loser" in r.get("round", "").lower()] or [0])
    size = 16
    if maxl > 5 or any("winners round 3" in r.get("round", "").lower() for r in rows): size = 64
    elif maxl > 3 or any("winners round 2" in r.get("round", "").lower() for r in rows): size = 32
    size = size_override or size
    off = LMAX[size] - maxl if maxl else 0
    M = {r: [dict(p1="", p2="", s1="", s2="") for _ in range(n)] for r, n in ROUNDS.items()}; dd = set()
    for r in reversed(rows):
        rid = round_id(r.get("round"), off, size)
        if not rid: continue
        a, _, b = (r.get("score") or "").partition("-"); a, b = a.strip(), b.strip()
        p1, p2 = r.get("p1", ""), r.get("p2", "")
        if r.get("p1_dd") == "TRUE": dd.add(p1.lower())
        if r.get("p2_dd") == "TRUE": dd.add(p2.lower())
        arr = M[rid][:USED[size][rid]]
        m = next((x for x in arr if (same(x["p1"], p1) and same(x["p2"], p2)) or (same(x["p1"], p2) and same(x["p2"], p1))), None) \
            or next((x for x in arr if same(x["p1"], p1) or same(x["p2"], p2) or same(x["p1"], p2) or same(x["p2"], p1)), None) \
            or next((x for x in arr if not x["p1"] and not x["p2"]), None)
        if not m: continue
        if same(m["p1"], p2) or same(m["p2"], p1): m.update(p1=p2, p2=p1, s1=b, s2=a)
        else: m.update(p1=p1, p2=p2, s1=a, s2=b)
    return size, M, dd

def bracket_fields(size, M, dd, o):
    nm = lambda n: U(n) + (" DD" if n and n.lower() in dd else "")
    seeds = {}
    for i, (a, b) in enumerate(SEEDS[size]):
        m = M["WR1"][i]
        if m["p1"]: seeds[m["p1"].lower()] = a
        if m["p2"]: seeds[m["p2"].lower()] = b
    for r, n in ROUNDS.items():            # every column always exists; rounds beyond the current size stay blank
        for i in range(n):
            m = M[r][i] if i < USED[size].get(r, 0) else dict(p1="", p2="", s1="", s2="")
            for k in (1, 2):
                p = m[f"p{k}"]
                o[f"{r}_{i+1}_p{k}"] = nm(p); o[f"{r}_{i+1}_s{k}"] = m[f"s{k}"]
                o[f"{r}_{i+1}_sd{k}"] = (str(SEEDS[size][i][k - 1]) if i < len(SEEDS[size]) else "") if r == "WR1" else str(seeds.get(p.lower(), "")) if p else ""
    lt = f"LR{LMAX[size]}"
    for i in range(2):
        for k in (1, 2):
            for f in ("p", "s", "sd"): o[f"LTOP_{i+1}_{f}{k}"] = o.get(f"{lt}_{i+1}_{f}{k}", "")
    st = [""] * 8; g = lambda r: M[r][:USED[size].get(r, 0)]
    gf, gr = M["GF"][0], M["GFR"][0]
    if fin(gr): st[0], st[1] = wn(gr), ls(gr)
    elif fin(gf) and wn(gf) == gf["p1"]: st[0], st[1] = gf["p1"], gf["p2"]
    if fin(M["LF"][0]): st[2] = ls(M["LF"][0])
    if fin(M["LSF"][0]): st[3] = ls(M["LSF"][0])
    for i, m in enumerate(M["LQF"][:2]):
        if fin(m): st[4 + i] = ls(m)
    for i, m in enumerate(M[lt][:2]):
        if fin(m): st[6 + i] = ls(m)
    for i, x in enumerate(st): o[f"st{i}"] = nm(x)
    champ = st[0]; o["champ"] = o["champion"] = nm(champ)
    rows = []
    if champ:
        for r in ["WR1", "WR2", "WR3", "WQF", "WSF", "WF", "LR1", "LR2", "LR3", "LR4", "LR5", "LR6", "LR7", "LQF", "LSF", "LF", "GF", "GFR"]:
            for m in g(r):
                if fin(m) and (same(m["p1"], champ) or same(m["p2"], champ)):
                    me = same(m["p1"], champ); ms, os_ = (m["s1"], m["s2"]) if me else (m["s2"], m["s1"])
                    rows.append([U(LABEL[r]), "VS " + U(m["p2"] if me else m["p1"]), f"{ms}–{os_}", "W" if int(ms) > int(os_) else "L"])
    for i in range(8):
        for c in range(4): o[f"cp{i}_{c}"] = rows[i][c] if i < len(rows) else ""
    o["bracket_size"] = str(size)


# ---------------- history (Head to Head, Up Next / Now Fighting stats) ----------------
HIST = {}
try:
    HIST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "LL3_history.json"), encoding="utf-8"))
except Exception: pass
def ordn(n): return f"{n}{'TH' if 10 < n % 100 < 14 else {1: 'ST', 2: 'ND', 3: 'RD'}.get(n % 10, 'TH')}" if n else ""
def huid(tag): return (HIST.get("ix") or {}).get((tag or "").strip().lower())
def hname(u, fb=""): return (HIST.get("n") or {}).get(u) or fb
def hsets(G, live): return [s for s in (HIST.get("m") or []) + live if s[7] == G]
def hstats(G, tag, live):
    if not tag: return None
    u = huid(tag)
    if not u: return dict(sets="NEW TO UCB", best="—", events="0", last="—")
    my = [s for s in hsets(G, live) if u in (s[3], s[4])]; w = sum(1 for s in my if s[8] == u)
    en = [e for e in (HIST.get("e") or []) if e[0] == u and e[2] == G]; pl = [e[3] for e in en if e[3]]
    best = "—"
    if pl:
        b = min(pl); best = ordn(b) + " · " + U(next(e[1] for e in en if e[3] == b))
    return dict(sets=f"{w}–{len(my)-w}" if my else "FIRST SETS TODAY", best=best, events=str(len({e[1] for e in en} | {s[1] for s in my})))
def hh2h(G, a, b, live):
    ua, ub = huid(a), huid(b)
    if not a or not b: return "", []
    if not ua or not ub: return "FIRST MEETING", []
    hs = sorted([s for s in hsets(G, live) if {s[3], s[4]} == {ua, ub}], key=lambda s: s[0], reverse=True)
    if not hs: return "FIRST MEETING", []
    wa = sum(1 for s in hs if s[8] == ua); return f"{wa} – {len(hs)-wa}", hs
def hrecent(tag, live):
    u = huid(tag)
    if not u: return []
    out = []
    for s in sorted([s for s in (HIST.get("m") or []) + live if u in (s[3], s[4])], key=lambda s: s[0], reverse=True)[:4]:
        me = s[3] == u; ms, os_ = (s[5], s[6]) if me else (s[6], s[5])
        out.append(["SF6" if s[7] == "SF6" else "T8", U(tag), ms, U(hname(s[4] if me else s[3])), os_, U(" · ".join([s[1], s[2], s[0][5:].replace("-", "/")]))])
    return out

def history_fields(G, o, live, p1, p2, up1, up2):
    for pre, a, b in (("ua", up1, up2), ("na", p1, p2)):
        for side, t in enumerate((a, b)):
            st = hstats(G, t, live)
            o[f"{pre}{side}_0_0"], o[f"{pre}{side}_0_1"] = ("SET RECORD", st["sets"]) if st else ("", "")
            o[f"{pre}{side}_1_0"], o[f"{pre}{side}_1_1"] = ("BEST FINISH", st["best"]) if st else ("", "")
        o[pre + "h2h"] = hh2h(G, a, b, live)[0]
    o["hp1"], o["hp2"] = U(p1), U(p2); o["h2h"] = hh2h(G, p1, p2, live)[0]
    for side, t in enumerate((p1, p2)):
        st = hstats(G, t, live); o[f"hl{side}"] = f"{'TEKKEN 8' if G == 'TEKKEN8' else 'STREET FIGHTER 6'} · SETS {st['sets']} · BEST {st['best']}" if st else ""
        rows = hrecent(t, live)
        for i in range(4):
            r = rows[i] if i < len(rows) else (["", "NEW TO UCB · FIRST SETS TODAY", "", "", "", ""] if i == 0 and t else [""] * 6)
            for c in range(6): o[f"mr{side}_{i}_{c}"] = r[c]

# ---------------- one game ----------------
def build(gkey, data):
    G = GAMES[gkey]; o = {"game": U(G)}
    feed = next((r for r in data["overlay"] if r.get("game") == G), {})
    dd1, dd2 = feed.get("p1_dd") == "TRUE", feed.get("p2_dd") == "TRUE"
    p1, p2 = feed.get("player1_tag", ""), feed.get("player2_tag", "")
    o.update(p1=U(p1) + (" DD" if dd1 else ""), p2=U(p2) + (" DD" if dd2 else ""), s1=feed.get("p1_score", "0") or "0", s2=feed.get("p2_score", "0") or "0",
             round=U(feed.get("live_round", "")))
    up = (feed.get("upnext_1") or "").split(" vs ")
    o["up_p1"], o["up_p2"] = (U(up[0]), U(up[1])) if len(up) == 2 else ("", "")
    o["nextP1"], o["nextP2"] = o["up_p1"], o["up_p2"]
    ent = {r["gamer_tag"].lower(): r for r in data["entrants"] if r.get("game") == G}
    tag = lambda n: " · ".join(x for x in [ent.get(n.lower(), {}).get("team_prefix", ""), ("SEED " + ent[n.lower()]["seed"]) if n.lower() in ent and ent[n.lower()].get("seed") else ""] if x)
    o["t1x"], o["t2x"] = U(tag(p1)), U(tag(p2))
    o["up_t1x"], o["up_t2x"] = (U(tag(up[0])), U(tag(up[1]))) if len(up) == 2 else ("", "")
    # results screen (from the live pair)
    try: w1 = int(o["s1"]) >= int(o["s2"])
    except ValueError: w1 = True
    o.update(rw=o["p1"] if w1 else o["p2"], rl=o["p2"] if w1 else o["p1"], rws=o["s1"] if w1 else o["s2"], rls=o["s2"] if w1 else o["s1"])
    o["replayline"] = " • ".join(x for x in [U(G), f"{o['p1']} VS {o['p2']}" if p1 and p2 else "", o["round"]] if x)
    # bracket
    res = data["res_" + gkey]
    size, M, dd = bracket(res, SIZE_OVERRIDE[gkey]); bracket_fields(size, M, dd, o)
    o["format"] = f"{len(ent)} PLAYERS · 1V1" if ent else ""
    # match history (latest finished sets, newest first)
    raw = [dict(r, _i=i) for i, r in enumerate(res) if r.get("p1") and r.get("p2")]
    raw.sort(key=lambda r: (r.get("completed_at") or r.get("updated_at") or "", r["_i"]), reverse=True)
    o["recentScope"] = U(G)
    for i in range(6):
        r = raw[i] if i < len(raw) else None
        if r:
            a, _, b = (r.get("score") or "").partition("-"); a, b = a.strip(), b.strip()
            vals = ["SF6" if gkey == "sf6" else "T8", U(r["p1"]), a, U(r["p2"]), b, U(r.get("round", ""))]
        else: vals = [""] * 6
        for c, v in enumerate(vals): o[f"rr{i}_{c}"] = v
    # history: past UCB sets (LL3_history.json) + today's finished sets
    HG = "SF6" if gkey == "sf6" else "TEKKEN8"; today = datetime.date.today().isoformat(); live = []
    for r in res:
        ua, ub = huid(r.get("p1")), huid(r.get("p2")); a, _, b = (r.get("score") or "").partition("-")
        if ua and ub and a.strip().isdigit() and b.strip().isdigit():
            live.append([today, "LL3", r.get("round", ""), ua, ub, a.strip(), b.strip(), HG, ua if int(a) > int(b) else ub])
    history_fields(HG, o, live, p1, p2, *(up if len(up) == 2 else ("", "")))
    # redemption
    ros = [r for r in data["red_roster"] if r.get("game") == G]
    T = lambda r: int(float(r.get("tokens") or 0)); W = lambda r: int(float(r.get("wins") or 0))
    ros.sort(key=lambda r: (-T(r), -W(r)))
    o["active"] = str(sum(1 for r in ros if r.get("status", "").lower().startswith("active")))
    o["winners"] = str(sum(W(r) for r in ros)); o["entries"] = str(sum(int(float(r.get("buyins") or 0)) for r in ros))
    lead = next((r for r in ros if r.get("is_champion") == "TRUE"), ros[0] if ros else None)
    o["king"], o["streak"] = (U(lead["gamer_tag"]), str(T(lead))) if lead else ("", "0")
    pot = sum(float(r.get("prize_pot_contribution_usd") or 0) for r in ros)
    o["potx"] = f"${pot:,.0f}" if SHOW_POT else "TBA"
    for i in range(10):
        r = ros[i] if i < len(ros) else None
        vals = [str(i + 1), U(r["gamer_tag"]), str(T(r)), f"{W(r)}–{r.get('losses','0')}", U(r.get("status", ""))] if r else [""] * 5
        for c, v in enumerate(vals): o[f"rs{i}_{c}"] = v
    q = [r for r in data["red_matches"] if r.get("game") == G and "completed" not in (r.get("status") or r.get("state") or "").lower()]
    q.sort(key=lambda r: 0 if "live" in (r.get("status") or r.get("state") or "").lower() else 1)
    for i in range(7):
        r = q[i] if i < len(q) else None
        vals = [U(r.get("setup") or r.get("rotation") or ""), U(r.get("p1_tag") or r.get("p1")), r.get("score") or "VS", U(r.get("p2_tag") or r.get("p2")), U(r.get("status") or r.get("state"))] if r else [""] * 5
        for c, v in enumerate(vals): o[f"rq{i}_{c}"] = v
    o["queue"] = f"{o['rq0_1']} VS {o['rq0_3']} · {o['rq0_0']}" if q else ""
    o["last_sync"] = datetime.datetime.now().strftime("%H:%M:%S")
    return o

def write(name, o):
    os.makedirs(OUT, exist_ok=True); tmp = os.path.join(OUT, name + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(list(o.keys())); w.writerow(list(o.values()))
    os.replace(tmp, os.path.join(OUT, name + ".csv"))   # atomic swap so vMix never reads half a file

def once():
    data = {}
    for k, gid in TABS.items():
        if not gid: data[k] = []; continue
        try: data[k] = fetch(gid)
        except Exception as e: print("fetch failed", k, e); data[k] = []
    for g in GAMES:
        o = build(g, data); write(f"LL3_feed_{g}", o)
    print(time.strftime("%H:%M:%S"), "wrote", ", ".join(f"LL3_feed_{g}.csv" for g in GAMES), f"({len(o)} columns each)")

if __name__ == "__main__":
    if "--once" in sys.argv: once()
    else:
        while True:
            try: once()
            except Exception as e: print("error:", e)
            time.sleep(4)
