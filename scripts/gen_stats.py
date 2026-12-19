#!/usr/bin/env python3
"""Generates animated red stats SVGs from live GitHub data.
Usage: GH_TOKEN=... python3 scripts/gen_stats.py <login> <outdir>   (add --demo for fake data)"""
import json, os, sys, urllib.request, datetime, random

RED = ["#1a0a0c", "#5c1a22", "#8f2430", "#c02a3a", "#ff2d3d"]
MONO = "font-family=\"'Courier New',Consolas,monospace\""
BG, LINE, TXT, DIM = "#0a0506", "#ff2d3d", "#f5e6e8", "#8f2430"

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
    if "errors" in d: raise SystemExit(d["errors"])
    return d["data"]["user"]

def demo():
    random.seed(3)
    start = datetime.date.today() - datetime.timedelta(days=370)
    start -= datetime.timedelta(days=(start.weekday() + 1) % 7)
    weeks, d = [], start
    while d <= datetime.date.today():
        days = []
        for i in range(7):
            n = 0 if (d > datetime.date.today() or random.random() < .72) else random.choice([1, 2, 3, 5, 8, 12])
            days.append({"contributionCount": n, "date": d.isoformat(), "weekday": i}); d += datetime.timedelta(days=1)
        weeks.append({"contributionDays": days})
    langs = [("Dart", 5200), ("JavaScript", 3100), ("Python", 1800), ("HTML", 900), ("CSS", 500)]
    return {"contributionsCollection": {"totalCommitContributions": 312, "totalPullRequestContributions": 24,
            "totalIssueContributions": 9, "contributionCalendar": {"totalContributions": 66, "weeks": weeks}},
            "repositories": {"totalCount": 14, "nodes": [{"stargazerCount": 6, "languages": {"edges": [
                {"size": s, "node": {"name": n}} for n, s in langs]}}]},
            "pinnedItems": {"nodes": [
                {"name": "fitness-tracker-app", "description": "Flutter fitness tracker built for my first client.", "stargazerCount": 3, "forkCount": 0, "primaryLanguage": {"name": "Dart"}},
                {"name": "crishBit", "description": "This animated profile README.", "stargazerCount": 1, "forkCount": 0, "primaryLanguage": {"name": "SVG"}}]}}

def esc(s): return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def wrap(s, w, n):
    out, cur = [], ""
    for word in (s or "").split():
        if len(cur) + len(word) + 1 > w: out.append(cur); cur = word
        else: cur = (cur + " " + word).strip()
    if cur: out.append(cur)
    return out[:n]

def head(w, h, title, sub, extra=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{title}">'
            f'<style>.m{{font-family:\'Courier New\',Consolas,monospace}}'
            f'.blink{{animation:b 1s infinite steps(1,end)}}@keyframes b{{0%,50%{{opacity:1}}51%,100%{{opacity:0}}}}'
            f'.pulse{{animation:p 1.8s infinite ease-in-out}}@keyframes p{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}{extra}</style>'
            f'<rect width="{w}" height="{h}" rx="10" fill="{BG}"/><rect x="2" y="2" width="{w-4}" height="{h-4}" rx="9" fill="none" stroke="{LINE}" stroke-width="1.5"/>'
            f'<rect x="22" y="20" width="10" height="10" fill="{LINE}"/>'
            f'<text x="42" y="30" class="m" font-size="16" fill="#fff">{title}</text>'
            f'<text x="{58 + len(title)*10}" y="30" class="m" font-size="13" fill="{DIM}">{esc(sub)}</text>')

def stats_svg(u):
    cc = u["contributionsCollection"]
    stars = sum(r["stargazerCount"] for r in u["repositories"]["nodes"])
    items = [("commits", cc["totalCommitContributions"]), ("PRs", cc["totalPullRequestContributions"]),
             ("issues", cc["totalIssueContributions"]), ("stars", stars), ("repos", u["repositories"]["totalCount"])]
    mx = max(1, max(v for _, v in items))
    W, H = 860, 270
    css = ".seg{animation:up 5s infinite}@keyframes up{0%{opacity:0}12%,85%{opacity:1}100%{opacity:0}}"
    s = head(W, H, "stats", "gh api user --jq .stats", css)
    base, maxh, bw = 205, 140, 62
    for i, (k, v) in enumerate(items):
        x = 50 + i * 100
        h = max(10, int(maxh * (v / mx) ** 0.6)) if v else 10
        segs = int(h // 8)
        for j in range(segs):
            y = base - (j + 1) * 8
            shade = RED[min(4, 1 + j * 4 // max(1, segs))]
            s += f'<rect class="seg" style="animation-delay:{i*.2 + j*.04:.2f}s" x="{x}" y="{y}" width="{bw}" height="6" fill="{shade}"/>'
        s += f'<text x="{x + bw/2}" y="{base - segs*8 - 8}" class="m" font-size="14" fill="#fff" text-anchor="middle">{v:,}</text>'
        s += f'<text x="{x + bw/2}" y="{base + 22}" class="m" font-size="12" fill="{DIM}" text-anchor="middle">{k}</text>'
    # languages as a square grid (100 cells)
    tot = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            tot[e["node"]["name"]] = tot.get(e["node"]["name"], 0) + e["size"]
    top = sorted(tot.items(), key=lambda kv: -kv[1])[:5]
    total = sum(v for _, v in top) or 1
    cells, shades = [], ["#ff2d3d", "#ff6b6b", "#c02a3a", "#8f2430", "#ffb0b0"]
    for idx, (n, v) in enumerate(top):
        cells += [idx] * max(1, round(100 * v / total))
    cells = (cells + [len(top) - 1] * 100)[:100] if top else [0] * 100
    gx, gy = 560, 52
    for i, c in enumerate(cells):
        cx, cy = gx + (i % 10) * 15, gy + (i // 10) * 15
        s += f'<rect class="pulse" style="animation-delay:{(i%10+i//10)*0.12:.2f}s" x="{cx}" y="{cy}" width="12" height="12" fill="{shades[c]}"/>'
    for idx, (n, v) in enumerate(top):
        ly = 62 + idx * 22
        s += f'<rect x="730" y="{ly-9}" width="9" height="9" fill="{shades[idx]}"/>'
        s += f'<text x="744" y="{ly}" class="m" font-size="11" fill="{TXT}">{esc(n[:11])}</text>'
        s += f'<text x="744" y="{ly+11}" class="m" font-size="10" fill="{DIM}">{100*v/total:.1f}%</text>'
    s += f'<text x="560" y="40" class="m" font-size="13" fill="{DIM}">languages</text></svg>'
    return s

def streaks(days):
    cur = best = run = 0
    today = datetime.date.today().isoformat()
    for d in days:
        if d["date"] > today: continue
        if d["contributionCount"] > 0: run += 1; best = max(best, run)
        else: run = 0
    cur = 0
    for d in reversed([d for d in days if d["date"] <= today]):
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
    W, H = 860, 250
    css = ".cell{animation:w 3.2s infinite ease-in-out}@keyframes w{0%,100%{opacity:1}50%{opacity:.55}}"
    s = head(W, H, "streak", "git log --since=\"1 year ago\"", css)
    cs, gap, x0, y0 = 11, 3, 40, 58
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            n = d["contributionCount"]
            lvl = 0 if n == 0 else min(4, 1 + int(3 * n / mx))
            s += f'<rect class="cell" style="animation-delay:{(wi*0.06):.2f}s" x="{x0 + wi*(cs+gap)}" y="{y0 + d["weekday"]*(cs+gap)}" width="{cs}" height="{cs}" fill="{RED[lvl]}"/>'
    last = None
    for wi, w in enumerate(weeks):
        m = datetime.date.fromisoformat(w["contributionDays"][0]["date"]).strftime("%b")
        if m != last: s += f'<text x="{x0 + wi*(cs+gap)}" y="50" class="m" font-size="10" fill="{DIM}">{m}</text>'; last = m
    for i, (v, lab) in enumerate([(cal["totalContributions"], "contributions this year"), (cur, "days current streak"), (best, "days longest streak")]):
        s += f'<text x="{40 + i*280}" y="215" class="m" font-size="22" fill="#fff">{v:,}</text>'
        s += f'<text x="{40 + i*280 + len(f"{v:,}")*14 + 8}" y="215" class="m" font-size="12" fill="{DIM}">{lab}</text>'
    return s + '</svg>'

def projects_svg(u):
    nodes = u["pinnedItems"]["nodes"][:4]
    if not nodes:
        nodes = [{"name": "no pinned repos yet", "description": "Pin up to 6 repos on your profile and they show up here.", "stargazerCount": 0, "forkCount": 0, "primaryLanguage": None}]
    rows = (len(nodes) + 1) // 2
    W, H = 860, 60 + rows * 120
    css = ".card{animation:c 4s infinite ease-in-out}@keyframes c{0%,100%{stroke-opacity:1}50%{stroke-opacity:.35}}"
    s = head(W, H, "projects", "gh repo list --pinned", css)
    for i, r in enumerate(nodes):
        x, y = 22 + (i % 2) * 410, 50 + (i // 2) * 120
        s += f'<rect class="card" style="animation-delay:{i*.5}s" x="{x}" y="{y}" width="396" height="106" rx="6" fill="#120709" stroke="{LINE}"/>'
        s += f'<rect x="{x+14}" y="{y+16}" width="10" height="12" fill="{LINE}"/>'
        s += f'<text x="{x+32}" y="{y+27}" class="m" font-size="15" fill="{LINE}">{esc(r["name"][:30])}</text>'
        for j, line in enumerate(wrap(r["description"], 46, 2)):
            s += f'<text x="{x+14}" y="{y+52+j*17}" class="m" font-size="12" fill="{TXT}">{esc(line)}</text>'
        lang = (r["primaryLanguage"] or {}).get("name", "")
        s += f'<text x="{x+14}" y="{y+94}" class="m" font-size="11" fill="{DIM}">{esc(lang)}   * {r["stargazerCount"]}   fork {r["forkCount"]}</text>'
    return s + '</svg>'

if __name__ == "__main__":
    login, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    u = demo() if "--demo" in sys.argv else fetch(login)
    for name, fn in (("stats", stats_svg), ("streak", streak_svg), ("projects", projects_svg)):
        open(f"{out}/{name}.svg", "w").write(fn(u))
    print("generated", out)
