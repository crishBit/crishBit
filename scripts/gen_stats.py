#!/usr/bin/env python3
"""Builds the live cards (stats, streak, projects) from GitHub data.
Usage: GH_TOKEN=... python3 scripts/gen_stats.py <login> <outdir> [--demo | --empty]"""
import json, os, sys, urllib.request, datetime, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

QUERY = """query($login:String!){user(login:$login){
 contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions
  contributionCalendar{totalContributions weeks{contributionDays{contributionCount date weekday}}}}
 repositories(first:100, ownerAffiliations:OWNER, isFork:false){totalCount nodes{stargazerCount
  languages(first:6, orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
 pinnedItems(first:4, types:REPOSITORY){nodes{... on Repository{name description stargazerCount forkCount primaryLanguage{name}}}}}}"""

def fetch(login):
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": "bearer " + os.environ["GH_TOKEN"], "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in d: raise SystemExit(str(d["errors"]))
    return d["data"]["user"]

def calendar(fill):
    start = datetime.date.today() - datetime.timedelta(days=370)
    start -= datetime.timedelta(days=(start.weekday() + 1) % 7)
    weeks, d = [], start
    while d <= datetime.date.today():
        days = []
        for i in range(7):
            n = 0 if d > datetime.date.today() else fill()
            days.append({"contributionCount": n, "date": d.isoformat(), "weekday": i}); d += datetime.timedelta(days=1)
        weeks.append({"contributionDays": days})
    return weeks

def sample(demo):
    random.seed(3)
    fill = (lambda: 0 if random.random() < .72 else random.choice([1, 2, 3, 5, 8, 12])) if demo else (lambda: 0)
    langs = [("Dart", 5200), ("JavaScript", 3100), ("Python", 1800), ("HTML", 900), ("CSS", 500)] if demo else []
    pinned = [{"name": "fitness-tracker-app", "description": "Flutter fitness tracker built for my first client.", "stargazerCount": 3, "forkCount": 0, "primaryLanguage": {"name": "Dart"}},
              {"name": "crishBit", "description": "This animated profile README.", "stargazerCount": 1, "forkCount": 0, "primaryLanguage": {"name": "SVG"}}] if demo else []
    k = (312, 24, 9, 6, 14) if demo else (0, 0, 0, 0, 0)
    return {"contributionsCollection": {"totalCommitContributions": k[0], "totalPullRequestContributions": k[1], "totalIssueContributions": k[2],
            "contributionCalendar": {"totalContributions": 66 if demo else 0, "weeks": calendar(fill)}},
            "repositories": {"totalCount": k[4], "nodes": [{"stargazerCount": k[3], "languages": {"edges": [{"size": s, "node": {"name": n}} for n, s in langs]}}]},
            "pinnedItems": {"nodes": pinned}}

def wrap(s, w, n):
    out, cur = [], ""
    for word in (s or "").split():
        if len(cur) + len(word) + 1 > w: out.append(cur); cur = word
        else: cur = (cur + " " + word).strip()
    if cur: out.append(cur)
    return out[:n]

def stats_svg(u):
    cc = u["contributionsCollection"]
    stars = sum(r["stargazerCount"] for r in u["repositories"]["nodes"])
    items = [("commits", cc["totalCommitContributions"]), ("PRs", cc["totalPullRequestContributions"]),
             ("issues", cc["totalIssueContributions"]), ("stars", stars), ("repos", u["repositories"]["totalCount"])]
    mx = max(1, max(v for _, v in items))
    W, H = 880, 270
    css = ".seg{animation:sg 2.4s infinite ease-in-out}@keyframes sg{0%,100%{opacity:1}50%{opacity:.6}}"
    css += wipe("gw", "width", 14, 170)
    s = heading("stats", "gh api user --jq .stats", W)
    base, maxh, bw = 214, 140, 62
    for i, (k, v) in enumerate(items):
        x = 50 + i * 100
        h = max(10, int(maxh * (v / mx) ** 0.6)) if v else 10
        segs = int(h // 8)
        s += f'<g class="r{2+i}">'
        for j in range(segs):
            shade = RED_RAMP[min(4, 1 + j * 4 // max(1, segs))]
            s += f'<rect class="seg" style="animation-delay:{j*.12:.2f}s" x="{x}" y="{base-(j+1)*8}" width="{bw}" height="6" fill="{shade}"/>'
        s += (f'<text x="{x+bw/2}" y="{base-segs*8-8}" class="m" font-size="14" fill="#fff" text-anchor="middle">{v:,}</text>'
              f'<text x="{x+bw/2}" y="{base+22}" class="m" font-size="12" fill="{DIM}" text-anchor="middle">{k}</text></g>')
    tot = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            tot[e["node"]["name"]] = tot.get(e["node"]["name"], 0) + e["size"]
    top = sorted(tot.items(), key=lambda kv: -kv[1])[:5]
    total = sum(v for _, v in top) or 1
    shades = ["#ff2d3d", "#ff6b6b", "#c02a3a", "#8f2430", "#ffb0b0"]
    cells = []
    for idx, (n, v) in enumerate(top): cells += [idx] * max(1, round(100 * v / total))
    gx, gy = 590, 66
    s += f'<text x="{gx}" y="58" class="m r7" font-size="13" fill="{DIM}">languages</text>'
    s += f'<defs><clipPath id="gc"><rect class="gw" x="{gx}" y="{gy}" width="0" height="160"/></clipPath></defs><g clip-path="url(#gc)">'
    for i in range(100):
        c = cells[i] if i < len(cells) else None
        fill = shades[c] if c is not None else "#1a0a0c"
        s += f'<rect class="pulse" style="animation-delay:{(i%10+i//10)*0.12:.2f}s" x="{gx+(i%10)*15}" y="{gy+(i//10)*15}" width="12" height="12" fill="{fill}"/>'
    s += '</g>'
    for idx, (n, v) in enumerate(top):
        ly = 84 + idx * 28
        s += (f'<g class="r{8+idx}"><rect x="760" y="{ly-9}" width="9" height="9" fill="{shades[idx]}"/>'
              f'<text x="776" y="{ly}" class="m" font-size="12" fill="{TXT}">{esc(n[:10])}</text>'
              f'<text x="776" y="{ly+12}" class="m" font-size="10" fill="{DIM}">{100*v/total:.1f}%</text></g>')
    return wrap_svg(W, H, "stats", s, css)

def streaks(days):
    today = datetime.date.today().isoformat()
    days = [d for d in days if d["date"] <= today]
    best = run = 0
    for d in days:
        if d["contributionCount"] > 0: run += 1; best = max(best, run)
        else: run = 0
    cur = 0
    for d in reversed(days):
        if d["contributionCount"] > 0: cur += 1
        elif d["date"] == today: continue
        else: break
    return cur, best

def streak_svg(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"][-53:]
    days = [d for w in weeks for d in w["contributionDays"]]
    cur, best = streaks(days)
    mx = max([d["contributionCount"] for d in days] + [1])
    W, H = 880, 260
    cs, gap, x0, y0 = 11, 3, 52, 74
    full = len(weeks) * (cs + gap)
    css = (".cell{animation:cw 3.2s infinite ease-in-out}@keyframes cw{0%,100%{opacity:1}50%{opacity:.55}}" + wipe("sw", "width", 14, full + 4))
    css += f".sweep{{animation:sp {P}s infinite linear}}@keyframes sp{{0%,14%{{transform:translateX(0);opacity:1}}28%{{transform:translateX({full}px);opacity:1}}29%,100%{{transform:translateX(0);opacity:0}}}}"
    s = heading("streak", 'git log --since="1 year ago"', W)
    s += f'<defs><clipPath id="sc"><rect class="sw" x="{x0}" y="{y0-4}" width="0" height="120"/></clipPath></defs><g clip-path="url(#sc)">'
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            n = d["contributionCount"]
            lvl = 0 if n == 0 else min(4, 1 + int(3 * n / mx))
            s += f'<rect class="cell" style="animation-delay:{wi*0.06:.2f}s" x="{x0+wi*(cs+gap)}" y="{y0+d["weekday"]*(cs+gap)}" width="{cs}" height="{cs}" fill="{RAMP[lvl]}"/>'
    s += '</g>'
    s += f'<rect class="sweep" x="{x0}" y="{y0-4}" width="3" height="120" fill="{RED}"/>'
    last = None
    s += '<g class="r2">'
    for wi, w in enumerate(weeks):
        m = datetime.date.fromisoformat(w["contributionDays"][0]["date"]).strftime("%b")
        if m != last: s += f'<text x="{x0+wi*(cs+gap)}" y="64" class="m" font-size="10" fill="{DIM}">{m}</text>'; last = m
    for r, lab in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        s += f'<text x="22" y="{y0+r*(cs+gap)+9}" class="m" font-size="10" fill="{DIM}">{lab}</text>'
    s += '</g>'
    for i, (v, lab) in enumerate([(cal["totalContributions"], "contributions this year"), (cur, "days current streak"), (best, "days longest streak")]):
        s += (f'<g class="r{4+i}"><text x="{22+i*290}" y="228" class="m" font-size="24" fill="#fff">{v:,}</text>'
              f'<text x="{22+i*290+len(f"{v:,}")*15+8}" y="228" class="m" font-size="12" fill="{DIM}">{lab}</text></g>')
    return wrap_svg(W, H, "streak", s, css)

def projects_svg(u):
    nodes = u["pinnedItems"]["nodes"][:4]
    if not nodes:
        nodes = [{"name": "pin your repos", "description": "Pin up to 4 repos on your GitHub profile and they show up here after the next run.", "stargazerCount": 0, "forkCount": 0, "primaryLanguage": None}]
    rows = (len(nodes) + 1) // 2
    W, H = 880, 60 + rows * 124
    css = ".card{animation:cd 4s infinite ease-in-out}@keyframes cd{0%,100%{stroke-opacity:1}50%{stroke-opacity:.3}}"
    s = heading("projects", "gh repo list --pinned", W)
    for i, r in enumerate(nodes):
        x, y = 22 + (i % 2) * 420, 54 + (i // 2) * 124
        s += f'<g class="r{2+i}"><rect class="card" style="animation-delay:{i*.5}s" x="{x}" y="{y}" width="416" height="110" rx="6" fill="#120709" stroke="{RED}"/>'
        s += f'<rect x="{x+14}" y="{y+16}" width="10" height="12" fill="{RED}"/><text x="{x+32}" y="{y+27}" class="m" font-size="15" fill="{RED}">{esc(r["name"][:30])}</text>'
        s += f'<text x="{x+400}" y="{y+27}" class="m" font-size="11" fill="{DIM}" text-anchor="end">Public</text>'
        for j, line in enumerate(wrap(r["description"], 48, 2)):
            s += f'<text x="{x+14}" y="{y+54+j*17}" class="m" font-size="12" fill="{TXT}">{esc(line)}</text>'
        lang = (r["primaryLanguage"] or {}).get("name", "")
        s += f'<text x="{x+14}" y="{y+98}" class="m" font-size="11" fill="{DIM}">{esc(lang)}   * {r["stargazerCount"]}   fork {r["forkCount"]}</text></g>'
    return wrap_svg(W, H, "projects", s, css)

RED_RAMP = RAMP
if __name__ == "__main__":
    login, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    u = sample(True) if "--demo" in sys.argv else sample(False) if "--empty" in sys.argv else fetch(login)
    for name, fn in (("stats", stats_svg), ("streak", streak_svg), ("projects", projects_svg)):
        open(f"{out}/{name}.svg", "w").write(fn(u))
    print("generated", out)
