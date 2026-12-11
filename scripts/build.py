#!/usr/bin/env python3
"""Draw every SVG in assets/ for the GitHub profile README.

Run by .github/workflows/refresh.yml once a day, so the stats stay current.
Needs only the Python standard library. Everything about you that is not
fetched from GitHub lives in the PROFILE block below: edit it there.
"""
import datetime as dt
import html
import json
import os
import pathlib
import re
import sys
import urllib.request

USER = "RAHULJADHAV-07"
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

# ─────────────────────────────── profile ────────────────────────────────
PROFILE = {
    "about": [
        ("Role", "Software Developer @ Samraj Music Rights Management"),
        ("Founder", "AVITA TECHNOLOGIES"),
        ("Education", "B.E. Information Technology"),
        ("Award", "Winner · YATRI Smart Mobility Hackathon 2025"),
        ("Focus", "Auth & RBAC · Royalties & billing · Automation"),
    ],
    "stack": [
        ("Languages", "JavaScript · Python · SQL"),
        ("Frontend", "React · Vite · Tailwind CSS"),
        ("Backend", "Node.js · Express · Flask · Django"),
        ("Databases", "MongoDB · PostgreSQL · MySQL · SQLite · Neon"),
        ("DevOps", "Docker · Git · Vercel · Render · Netlify · Coolify"),
    ],
    "contact": [
        ("Email", "rahuljadhav0417@gmail.com"),
        ("LinkedIn", "in/rahul-jadhav-a35b992a8"),
        ("Web", "avitatechnologies.com"),
    ],
    "status": "building @ Samraj",
    "timeline": [
        # (date, title, org, colour)
        ("2025", "Hackathon Winner", "YATRI Smart Mobility", "gold"),
        ("Jan 2026", "Web Developer & Product Engineer", "Goongoonalo", "violet"),
        ("Apr 2026", "Software Developer", "Samraj Music Rights Management", "cyan"),
    ],
}

# ─────────────────────────────── palette ────────────────────────────────
CYAN, VIOLET, GOLD, GREEN = "#00F7FF", "#7B2FF7", "#FFC83D", "#3FB950"
BG, PANEL, BORDER = "#0D1117", "#161B22", "#30363D"
TEXT, MUTED, WHITE, DIM = "#C9D1D9", "#8B949E", "#F0F6FC", "#484F58"
ACCENT = {"cyan": CYAN, "violet": "#A371F7", "gold": GOLD, "green": GREEN}
HEAT = ["#161B22", "#0B3D4A", "#0E7490", "#06B6D4", "#00F7FF"]
MONO = ("'JetBrains Mono','Fira Code','SFMono-Regular',Menlo,Consolas,"
        "'DejaVu Sans Mono','Liberation Mono',monospace")
SANS = ("'Segoe UI',Inter,-apple-system,BlinkMacSystemFont,'Helvetica Neue',"
        "Arial,'DejaVu Sans',sans-serif")
LANG_COLOURS = {
    "JavaScript": "#F1E05A", "TypeScript": "#3178C6", "Python": "#3572A5",
    "HTML": "#E34C26", "CSS": "#663399", "Java": "#B07219",
    "Jupyter Notebook": "#DA5B0B", "Shell": "#89E051", "EJS": "#A91E50",
    "SCSS": "#C6538C", "Dockerfile": "#384D54",
}

BASE_CSS = f"""
.m{{font-family:{MONO}}} .s{{font-family:{SANS}}}
@keyframes in{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:none}}}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes type{{to{{fill-opacity:1}}}}
@keyframes blink{{0%,49%{{fill-opacity:1}}50%,100%{{fill-opacity:0}}}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
@keyframes pulse{{0%{{opacity:.9;transform:scale(1)}}100%{{opacity:0;transform:scale(3)}}}}
@keyframes drift{{50%{{transform:translate(40px,-24px)}}}}
@keyframes drift2{{50%{{transform:translate(-50px,24px)}}}}
.in{{opacity:0;animation:in .7s cubic-bezier(.2,.7,.2,1) forwards}}
.fade{{opacity:0;animation:fade .6s ease-out forwards}}
.pulse{{transform-box:fill-box;transform-origin:center;animation:pulse 2s ease-out infinite}}
"""

esc = html.escape


def svg(w, h, label, body, defs="", css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">\n'
            f'<title>{esc(label)}</title>\n<defs>{defs}</defs>\n'
            f'<style>{BASE_CSS}{css}</style>\n{body}\n</svg>\n')


def delay(s):
    return f'style="animation-delay:{s:.2f}s"'


def mono_width(text, size):
    return len(text) * size * 0.6


BORDER_GRADIENT = f"""
<linearGradient id="bd" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{CYAN}" stop-opacity=".85"/>
  <stop offset=".45" stop-color="{BORDER}"/>
  <stop offset=".55" stop-color="{BORDER}"/>
  <stop offset="1" stop-color="{VIOLET}" stop-opacity=".85"/>
  <animateTransform attributeName="gradientTransform" type="rotate"
    values="0 .5 .5;360 .5 .5" dur="10s" repeatCount="indefinite"/>
</linearGradient>
<linearGradient id="brand" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="#A371F7"/>
</linearGradient>
<linearGradient id="line" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1200" y2="0">
  <stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="#A371F7"/>
</linearGradient>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="4" result="b"/>
  <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>"""


def card(w, h, inner, title=None):
    """A dark rounded card with an animated gradient border and, given a title, a window bar."""
    bar = ""
    if title:
        bar = (f'<rect width="{w}" height="44" fill="{PANEL}"/>'
               f'<line x1="0" y1="44" x2="{w}" y2="44" stroke="{BORDER}"/>'
               f'<circle cx="26" cy="22" r="6" fill="#FF5F56"/>'
               f'<circle cx="46" cy="22" r="6" fill="#FFBD2E"/>'
               f'<circle cx="66" cy="22" r="6" fill="#27C93F"/>'
               f'<text x="{w / 2}" y="27" text-anchor="middle" class="m" '
               f'font-size="13" fill="{MUTED}">{esc(title)}</text>')
    return (f'<clipPath id="card"><rect width="{w}" height="{h}" rx="16"/></clipPath>'
            f'<g clip-path="url(#card)"><rect width="{w}" height="{h}" fill="{BG}"/>'
            f'{inner}{bar}</g>'
            f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="16" '
            f'fill="none" stroke="url(#bd)" stroke-width="1.5"/>')


def chips(x, y, labels, colour=TEXT, size=13):
    out = []
    for i, label in enumerate(labels):
        w = mono_width(label, size) + 22
        out.append(
            f'<g class="fade" {delay(0.9 + i * 0.08)}>'
            f'<rect x="{x}" y="{y - 18}" width="{w:.0f}" height="26" rx="13" '
            f'fill="{PANEL}" stroke="{BORDER}"/>'
            f'<text x="{x + 11}" y="{y}" class="m" font-size="{size}" fill="{colour}">{esc(label)}</text></g>')
        x += w + 8
    return "".join(out)


def pill(x, y, label, colour):
    w = len(label) * (12 * 0.6 + 1) + 28
    return (f'<rect x="{x}" y="{y - 17}" width="{w:.0f}" height="26" rx="13" fill="{colour}" '
            f'fill-opacity=".12" stroke="{colour}" stroke-opacity=".6"/>'
            f'<text x="{x + 13}" y="{y + 1}" class="m" font-size="12" font-weight="700" '
            f'letter-spacing="1" fill="{colour}">{esc(label)}</text>')


# ─────────────────────────────── GitHub data ────────────────────────────
def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-builder"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode()


def contributions():
    """Daily contributions for the last year, read from the public calendar."""
    page = fetch(f"https://github.com/users/{USER}/contributions")
    days = {}
    for tag in re.findall(r"<td\b[^>]*ContributionCalendar-day[^>]*>", page):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        m = re.search(r"-(\d+)-(\d+)$", a.get("id", ""))
        if "data-date" in a and m:
            days[a["id"]] = {"date": a["data-date"], "level": int(a.get("data-level", 0)),
                             "row": int(m.group(1)), "col": int(m.group(2)), "count": 0}
    for tid, text in re.findall(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', page):
        m = re.match(r"\s*([\d,]+) contribution", text)
        if tid in days and m:
            days[tid]["count"] = int(m.group(1).replace(",", ""))
    if len(days) < 300:
        raise RuntimeError(f"contribution calendar looks wrong ({len(days)} days)")
    return sorted(days.values(), key=lambda d: d["date"])


def streaks(days):
    counts = [d["count"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current, i = 0, len(counts) - 1
    if counts and counts[-1] == 0:  # today is not over yet
        i -= 1
    while i >= 0 and counts[i]:
        current, i = current + 1, i - 1
    return current, longest


def languages():
    repos = json.loads(fetch(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner"))
    totals = {}
    for repo in repos:
        if repo["fork"] or repo["name"] == USER:
            continue
        for lang, size in json.loads(fetch(repo["languages_url"])).items():
            totals[lang] = totals.get(lang, 0) + size
    user = json.loads(fetch(f"https://api.github.com/users/{USER}"))
    return totals, user["public_repos"]


# ─────────────────────────────── hero ───────────────────────────────────
def hero():
    w, h = 1200, 400
    defs = f"""
<linearGradient id="name" x1="0" y1="0" x2="1" y2="0" spreadMethod="reflect">
  <stop offset="0" stop-color="{CYAN}"/><stop offset=".5" stop-color="#7DD3FC"/>
  <stop offset="1" stop-color="#A371F7"/>
  <animateTransform attributeName="gradientTransform" type="translate"
    values="0 0;1 0;0 0" dur="8s" repeatCount="indefinite"/>
</linearGradient>
<radialGradient id="gc"><stop offset="0" stop-color="{CYAN}" stop-opacity=".28"/>
  <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></radialGradient>
<radialGradient id="gv"><stop offset="0" stop-color="{VIOLET}" stop-opacity=".38"/>
  <stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="26" height="26" patternUnits="userSpaceOnUse">
  <circle cx="2" cy="2" r="1.1" fill="#fff" fill-opacity=".07"/></pattern>{BORDER_GRADIENT}"""

    line = "Building production software, end to end."
    start, step = 2.0, 0.045
    typed = "".join(f'<tspan class="ch" {delay(start + i * step)}>{esc(c)}</tspan>'
                    for i, c in enumerate(line))
    cursor = f'<tspan class="cur" {delay(start + len(line) * step)}>█</tspan>'

    cx, cy = 985, 205
    orbit_labels = [("React", -150, -118), ("Node.js", 118, -126),
                    ("Python", -178, 128), ("MongoDB", 112, 136)]
    labels = "".join(
        f'<text x="{cx + dx}" y="{cy + dy}" class="m fade" font-size="14" fill="{MUTED}" '
        f'{delay(1.4 + i * 0.15)}>{t}</text>'
        for i, (t, dx, dy) in enumerate(orbit_labels))

    def orbiter(r, dur, colour, size, start_angle, reverse=False):
        a, b = (start_angle, start_angle + 360) if not reverse else (start_angle, start_angle - 360)
        return (f'<g><animateTransform attributeName="transform" type="rotate" '
                f'from="{a} {cx} {cy}" to="{b} {cx} {cy}" dur="{dur}s" repeatCount="indefinite"/>'
                f'<circle cx="{cx + r}" cy="{cy}" r="{size}" fill="{colour}" filter="url(#glow)"/></g>')

    inner = f"""
<rect width="{w}" height="{h}" fill="url(#dots)"/>
<circle cx="170" cy="70" r="300" fill="url(#gc)" style="animation:drift 14s ease-in-out infinite"/>
<circle cx="1080" cy="380" r="340" fill="url(#gv)" style="animation:drift2 16s ease-in-out infinite"/>
<g transform="translate(28 30)">
  <circle r="6" fill="#FF5F56"/><circle cx="20" r="6" fill="#FFBD2E"/><circle cx="40" r="6" fill="#27C93F"/>
  <text x="64" y="5" class="m" font-size="13" fill="{MUTED}">rahul@github: ~</text>
</g>
<text x="80" y="128" class="m in" font-size="20" fill="{CYAN}" {delay(.2)}>$ whoami</text>
<text x="74" y="218" class="s in" font-size="80" font-weight="800" letter-spacing="-1.5"
  fill="url(#name)" {delay(.5)}>Rahul Jadhav</text>
<g class="in" {delay(.9)}>
  <rect x="80" y="246" width="4" height="30" rx="2" fill="url(#brand)"/>
  <text x="100" y="270" class="m" font-size="26" font-weight="600" fill="{WHITE}">Software Developer</text>
</g>
<text x="80" y="336" class="m" font-size="19" fill="{TEXT}" xml:space="preserve"><tspan class="ch" fill="#A371F7" {delay(start - .1)}>&gt; </tspan>{typed}{cursor}</text>

<g class="fade" {delay(.6)}>
  <circle cx="{cx}" cy="{cy}" r="160" fill="none" stroke="{CYAN}" stroke-opacity=".14"/>
  <circle cx="{cx}" cy="{cy}" r="118" fill="none" stroke="{BORDER}" stroke-dasharray="4 8"/>
  <circle cx="{cx}" cy="{cy}" r="78" fill="none" stroke="{VIOLET}" stroke-opacity=".45"/>
  {orbiter(160, 22, CYAN, 6, 20)}
  {orbiter(118, 14, "#A371F7", 5, 200, reverse=True)}
  {orbiter(78, 9, WHITE, 3.5, 90)}
  <rect x="{cx - 46}" y="{cy - 46}" width="92" height="92" rx="22" fill="{PANEL}" stroke="url(#brand)" stroke-width="2"/>
  <text x="{cx}" y="{cy + 12}" text-anchor="middle" class="m" font-size="32" font-weight="700" fill="url(#brand)">&lt;/&gt;</text>
</g>
{labels}"""
    css = (".ch{fill-opacity:0;animation:type .01s linear forwards}"
           ".cur{fill:" + CYAN + ";fill-opacity:0;animation:blink 1s step-end infinite}")
    return svg(w, h, "Rahul Jadhav, Software Developer", card(w, h, inner), defs, css)


# ─────────────────────────────── neofetch card ──────────────────────────
ASCII = [
    "██████      ██",
    "██   ██     ██",
    "██   ██     ██",
    "██████      ██",
    "██  ██      ██",
    "██   ██ ██  ██",
    "██   ██  ████ ",
]


def about(stats):
    w = 1200
    size, lh, key_w = 16, 27, 15
    rx, y0 = 470, 92

    rows = [("prompt",), ("rule",)]
    rows += [("kv", k, v) for k, v in PROFILE["about"]]
    rows += [("gap",), ("head", "Stack")]
    rows += [("kv", k, v) for k, v in PROFILE["stack"]]
    rows += [("gap",), ("head", "GitHub")]
    rows += [("kv", k, v) for k, v in stats]

    out, y, n = [], y0, 0
    for row in rows:
        d = delay(0.35 + n * 0.07)
        if row[0] == "prompt":
            out.append(f'<text x="{rx}" y="{y}" class="m fade" font-size="{size + 1}" font-weight="700" {d}>'
                       f'<tspan fill="{CYAN}">rahul</tspan><tspan fill="{TEXT}">@</tspan>'
                       f'<tspan fill="#A371F7">github</tspan></text>')
        elif row[0] == "rule":
            out.append(f'<line x1="{rx}" y1="{y - 6}" x2="{w - 50}" y2="{y - 6}" stroke="url(#line)" '
                       f'stroke-opacity=".6" class="fade" {d}/>')
        elif row[0] == "head":
            out.append(f'<text x="{rx}" y="{y}" class="m fade" font-size="{size}" font-weight="700" '
                       f'fill="#A371F7" {d}>{esc(row[1])}</text>'
                       f'<line x1="{rx + mono_width(row[1], size) + 14:.0f}" y1="{y - 5}" x2="{w - 50}" '
                       f'y2="{y - 5}" stroke="{BORDER}" class="fade" {d}/>')
        elif row[0] == "kv":
            key, value = row[1], row[2]
            dots = "." * max(2, key_w - len(key))
            out.append(f'<text x="{rx}" y="{y}" class="m fade" font-size="{size}" xml:space="preserve" {d}>'
                       f'<tspan fill="{CYAN}">{esc(key)}</tspan><tspan fill="{DIM}"> {dots} </tspan>'
                       f'<tspan fill="{TEXT}">{esc(value)}</tspan></text>')
        if row[0] != "gap":
            n += 1
        y += lh if row[0] != "gap" else lh * 0.55
    h = int(y + 24)

    art_size, art_lh = 26, 26
    art = "".join(f'<tspan x="48" dy="{art_lh if i else 0}">{esc(line)}</tspan>'
                  for i, line in enumerate(ASCII))
    left = [f'<text y="{y0 + 22}" class="m in" font-size="{art_size}" fill="url(#art)" '
            f'xml:space="preserve" {delay(.15)}>{art}</text>']
    py = y0 + 22 + art_lh * (len(ASCII) - 1) + 44
    swatches = [CYAN, "#06B6D4", "#0E7490", "#A371F7", VIOLET, GOLD, GREEN, "#FF5F56"]
    left += [f'<rect x="{48 + i * 42}" y="{py}" width="34" height="18" rx="4" fill="{c}" '
             f'class="fade" {delay(.6 + i * .06)}/>' for i, c in enumerate(swatches)]
    sy = py + 58
    left.append(f'<circle cx="57" cy="{sy - 5}" r="6" fill="{GREEN}"/>'
                f'<circle cx="57" cy="{sy - 5}" r="6" fill="{GREEN}" class="pulse"/>'
                f'<text x="74" y="{sy}" class="m" font-size="15" fill="{TEXT}">{esc(PROFILE["status"])}</text>')
    cy = sy + 52
    left.append(f'<text x="48" y="{cy}" class="m fade" font-size="15" font-weight="700" fill="#A371F7" '
                f'{delay(1)}>Contact</text><line x1="130" y1="{cy - 5}" x2="420" y2="{cy - 5}" stroke="{BORDER}"/>')
    for i, (k, v) in enumerate(PROFILE["contact"]):
        left.append(f'<text x="48" y="{cy + 30 + i * 26}" class="m fade" font-size="14" xml:space="preserve" '
                    f'{delay(1.1 + i * .08)}><tspan fill="{CYAN}">{esc(k):<9}</tspan>'
                    f'<tspan fill="{TEXT}">{esc(v)}</tspan></text>')
    h = max(h, int(cy + 30 + len(PROFILE["contact"]) * 26 + 10))

    defs = BORDER_GRADIENT + f"""
<linearGradient id="art" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{VIOLET}"/></linearGradient>"""
    inner = (f'<line x1="440" y1="70" x2="440" y2="{h - 26}" stroke="{BORDER}" stroke-dasharray="2 6"/>'
             + "".join(left) + "".join(out))
    label = "About Rahul Jadhav: " + "; ".join(f"{k}: {v}" for k, v in
                                                PROFILE["about"] + PROFILE["stack"] + stats)
    return svg(w, h, label, card(w, h, inner, "rahul@github: ~ — neofetch"), defs)


# ─────────────────────────────── activity ───────────────────────────────
def activity(days, repos, langs, fetched):
    w, h = 1200, 520
    total = sum(d["count"] for d in days)
    current, longest = streaks(days)
    best = max(days, key=lambda d: d["count"])
    tiles = [(f"{total:,}", "contributions · 12 months"),
             (f"{current}", "day current streak"),
             (f"{longest}", "day longest streak"),
             (f"{best['count']}", "best day · " + dt.date.fromisoformat(best["date"]).strftime("%d %b %Y"))]
    out = []
    tw, gap = 262, 18
    tx0 = (w - (tw * 4 + gap * 3)) / 2
    for i, (num, label) in enumerate(tiles):
        x = tx0 + i * (tw + gap)
        out.append(f'<g class="in" {delay(.2 + i * .12)}>'
                   f'<rect x="{x}" y="68" width="{tw}" height="96" rx="12" fill="{PANEL}" stroke="{BORDER}"/>'
                   f'<text x="{x + 22}" y="120" class="s" font-size="40" font-weight="800" fill="url(#brand)">{num}</text>'
                   f'<text x="{x + 22}" y="148" class="m" font-size="13" fill="{MUTED}">{esc(label)}</text></g>')

    cell, pitch = 15, 19
    cols = max(d["col"] for d in days) + 1
    gx = (w - cols * pitch) / 2 + 16
    gy = 226
    for name, row in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        out.append(f'<text x="{gx - 12}" y="{gy + row * pitch + 12}" text-anchor="end" class="m" '
                   f'font-size="11" fill="{MUTED}">{name}</text>')
    first_by_col = {}
    for d in days:
        first_by_col.setdefault(d["col"], d["date"])
    last_month, last_col = None, -9
    for col in sorted(first_by_col):
        month = first_by_col[col][:7]
        if month != last_month and col - last_col >= 3 and col < cols - 2:
            label = dt.date.fromisoformat(first_by_col[col]).strftime("%b")
            out.append(f'<text x="{gx + col * pitch}" y="{gy - 10}" class="m" font-size="11" '
                       f'fill="{MUTED}">{label}</text>')
            last_col = col
        last_month = month
    for d in days:
        x, y = gx + d["col"] * pitch, gy + d["row"] * pitch
        lvl = d["level"]
        stroke = f' stroke="{BORDER}" stroke-opacity=".6"' if lvl == 0 else ""
        glow = ' filter="url(#glow)"' if lvl == 4 else ""
        out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" fill="{HEAT[lvl]}"'
                   f'{stroke}{glow} class="fade" {delay(.5 + d["col"] * .022)}>'
                   f'<title>{d["count"]} on {d["date"]}</title></rect>')
    ly = gy + 7 * pitch + 22
    lx = gx + cols * pitch - 5 * 18 - 40
    out.append(f'<text x="{lx - 10}" y="{ly + 11}" text-anchor="end" class="m" font-size="11" fill="{MUTED}">less</text>')
    out += [f'<rect x="{lx + i * 18}" y="{ly}" width="14" height="14" rx="3" fill="{c}"/>' for i, c in enumerate(HEAT)]
    out.append(f'<text x="{lx + 5 * 18 + 6}" y="{ly + 11}" class="m" font-size="11" fill="{MUTED}">more</text>')
    out.append(f'<text x="{gx}" y="{ly + 11}" class="m" font-size="11" fill="{MUTED}">'
               f'{repos} public repositories · updated {fetched}</text>')

    by = ly + 62
    bx, bw = gx, cols * pitch - 4
    top = sorted(langs.items(), key=lambda kv: -kv[1])
    grand = sum(langs.values()) or 1
    shown = top[:6]
    other = grand - sum(v for _, v in shown)
    if other > 0:
        shown.append(("Other", other))
    out.append(f'<text x="{bx}" y="{by - 14}" class="m" font-size="13" font-weight="700" fill="#A371F7">'
               f'Languages</text><text x="{bx + 92}" y="{by - 14}" class="m" font-size="12" fill="{MUTED}">'
               f'by code size across my repositories</text>')
    out.append(f'<clipPath id="bar"><rect x="{bx}" y="{by}" width="0" height="12" rx="6">'
               f'<animate attributeName="width" from="0" to="{bw}" begin="1.4s" dur="1.2s" '
               f'fill="freeze" calcMode="spline" keySplines=".2 .7 .2 1" keyTimes="0;1"/></rect></clipPath>')
    out.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="12" rx="6" fill="{PANEL}"/><g clip-path="url(#bar)">')
    x = bx
    for name, size in shown:
        seg = bw * size / grand
        out.append(f'<rect x="{x:.1f}" y="{by}" width="{seg + .5:.1f}" height="12" '
                   f'fill="{LANG_COLOURS.get(name, MUTED)}"/>')
        x += seg
    out.append("</g>")
    x = bx
    for i, (name, size) in enumerate(shown):
        label = f"{name} {size * 100 / grand:.1f}%"
        out.append(f'<g class="fade" {delay(1.8 + i * .08)}><circle cx="{x + 5}" cy="{by + 35}" r="5" '
                   f'fill="{LANG_COLOURS.get(name, MUTED)}"/><text x="{x + 16}" y="{by + 40}" class="m" '
                   f'font-size="12.5" fill="{TEXT}">{esc(label)}</text></g>')
        x += mono_width(label, 12.5) + 38
    h = int(by + 66)
    label = (f"GitHub activity: {total} contributions in the last 12 months, current streak {current} days, "
             f"longest streak {longest} days. Top languages: " +
             ", ".join(f"{n} {s * 100 / grand:.0f}%" for n, s in shown))
    return svg(w, h, label, card(w, h, "".join(out), "contribution activity — last 12 months"),
               BORDER_GRADIENT)


# ─────────────────────────────── projects ───────────────────────────────
def project(w, h, badge, badge_colour, title, subtitle, bullets, tech, link, art, accent):
    defs = BORDER_GRADIENT + f"""
<radialGradient id="gl"><stop offset="0" stop-color="{accent}" stop-opacity=".22"/>
  <stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>
<pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse">
  <path d="M28 0H0V28" fill="none" stroke="#fff" stroke-opacity=".04"/></pattern>"""
    out = [f'<rect width="{w}" height="{h}" fill="url(#grid)"/>',
           f'<circle cx="{w - 120}" cy="80" r="260" fill="url(#gl)"/>', art,
           f'<g class="in" {delay(.1)}>{pill(40, 52, badge, badge_colour)}</g>',
           f'<text x="38" y="122" class="s in" font-size="46" font-weight="800" fill="{WHITE}" '
           f'{delay(.25)}>{esc(title)}</text>',
           f'<text x="40" y="158" class="s in" font-size="18" fill="{MUTED}" {delay(.35)}>{esc(subtitle)}</text>']
    for i, b in enumerate(bullets):
        out.append(f'<text x="40" y="{204 + i * 31}" class="s in" font-size="17.5" fill="{TEXT}" '
                   f'{delay(.5 + i * .1)}><tspan fill="{accent}" font-weight="700">▸ </tspan>{esc(b)}</text>')
    out.append(chips(40, h - 62, tech))
    out.append(f'<text x="40" y="{h - 22}" class="m fade" font-size="14" font-weight="700" fill="{accent}" '
               f'{delay(1.3)}>{esc(link)}</text>')
    label = f"{title}: {subtitle}. " + ". ".join(bullets) + ". Built with " + ", ".join(tech) + "."
    return svg(w, h, label, card(w, h, "".join(out)), defs)


def yatri():
    ox, oy = 760, 70
    stops = [(0, 150), (110, 70), (220, 130), (300, 40), (400, 110)]
    pts = [(ox + x, oy + y) for x, y in stops]
    modes = [("BUS", "#F59E0B"), ("TRAIN", "#3B82F6"), ("METRO", "#A371F7"), ("WALK", GREEN)]
    art = []
    path_d = "M" + " L".join(f"{x} {y}" for x, y in pts)
    for i, ((x1, y1), (x2, y2)) in enumerate(zip(pts, pts[1:])):
        name, colour = modes[i]
        length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
        art.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{colour}" stroke-width="5" '
                   f'stroke-linecap="round" stroke-dasharray="{length:.0f}" stroke-dashoffset="{length:.0f}" '
                   f'style="animation:draw .5s ease-out {0.6 + i * .5:.1f}s forwards"/>')
        art.append(f'<text x="{(x1 + x2) / 2 + (0 if y2 > y1 else -30)}" y="{(y1 + y2) / 2 + (26 if y2 > y1 else -14)}" '
                   f'text-anchor="middle" class="m fade" font-size="11" font-weight="700" letter-spacing="1" '
                   f'fill="{colour}" {delay(0.8 + i * .5)}>{name}</text>')
    for i, (x, y) in enumerate(pts):
        r = 9 if i in (0, len(pts) - 1) else 6
        art.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{BG}" stroke="{WHITE}" stroke-width="3" '
                   f'class="fade" {delay(0.5 + i * .5)}/>')
    art.append(f'<text x="{pts[0][0]}" y="{pts[0][1] + 34}" text-anchor="middle" class="m" font-size="12" '
               f'fill="{MUTED}">from</text><text x="{pts[-1][0]}" y="{pts[-1][1] + 34}" text-anchor="middle" '
               f'class="m" font-size="12" fill="{MUTED}">to</text>')
    art.append(f'<circle r="6" fill="{CYAN}" filter="url(#glow)" opacity="0">'
               f'<set attributeName="opacity" to="1" begin="2.8s"/>'
               f'<animateMotion path="{path_d}" dur="5s" begin="2.8s" repeatCount="indefinite"/></circle>')
    art.append(f'<g class="fade" {delay(2.6)}><rect x="{ox + 150}" y="{oy + 196}" width="262" height="58" rx="10" '
               f'fill="{PANEL}" stroke="{BORDER}"/><text x="{ox + 166}" y="{oy + 220}" class="m" font-size="12" '
               f'fill="{MUTED}">fastest · cheapest · greenest</text><text x="{ox + 166}" y="{oy + 242}" '
               f'class="m" font-size="13" font-weight="700" fill="{GREEN}">ranked by eco score</text></g>')
    return project(1200, 380, "HACKATHON WINNER 2025", GOLD, "YATRI",
                   "Smart mobility & multimodal journey planning for Mumbai",
                   ["Plans one journey across bus, train and metro",
                    "Ranks routes by travel time, fare and eco score",
                    "Shows every leg on an interactive map"],
                   ["React", "Python", "Flask", "OpenTripPlanner", "Leaflet"],
                   "→ multimodetravelmumbai.netlify.app", "".join(art), CYAN)


def stockest():
    ox, oy = 360, 36
    candles = [(70, 40, 60, 30), (62, 48, 75, 40), (52, 30, 58, 24), (44, 60, 66, 36),
               (36, 28, 44, 18), (24, 36, 40, 14), (18, 10, 28, 4)]
    art = [f'<rect x="{ox}" y="{oy}" width="200" height="110" rx="10" fill="{PANEL}" stroke="{BORDER}"/>']
    for i, (o, c, lo, hi) in enumerate(candles):
        x = ox + 22 + i * 25
        up = c < o
        colour = GREEN if up else "#F85149"
        top, bot = min(o, c), max(o, c)
        art.append(f'<g class="in" {delay(.4 + i * .12)}><line x1="{x + 5}" y1="{oy + 14 + hi}" x2="{x + 5}" '
                   f'y2="{oy + 14 + lo + 10}" stroke="{colour}"/><rect x="{x}" y="{oy + 14 + top}" width="10" '
                   f'height="{max(bot - top, 3)}" rx="1.5" fill="{colour}"/></g>')
    art.append(f'<text x="{ox + 14}" y="{oy + 104}" class="m fade" font-size="11" fill="{GREEN}" '
               f'{delay(1.4)}>▲ paper portfolio</text>')
    return project(590, 420, "AI-POWERED", "#A371F7", "StockEst", "Gamified stock-market learning",
                   ["Paper-trading simulator", "GPT-powered stock assistant",
                    "Multi-language support", "Market data via Upstox API"],
                   ["React", "Node.js", "MongoDB", "GPT"], "→ source on GitHub", "".join(art), "#A371F7")


def doctormap():
    ox, oy = 360, 36
    art = [f'<rect x="{ox}" y="{oy}" width="200" height="110" rx="10" fill="{PANEL}" stroke="{BORDER}"/>',
           f'<path d="M{ox} {oy + 70} C{ox + 60} {oy + 60} {ox + 110} {oy + 90} {ox + 200} {oy + 50}" '
           f'stroke="{DIM}" stroke-width="6" fill="none"/>',
           f'<path d="M{ox + 70} {oy} L{ox + 95} {oy + 110} M{ox + 150} {oy} L{ox + 140} {oy + 110}" '
           f'stroke="{DIM}" stroke-width="4" fill="none"/>']
    px, py = ox + 118, oy + 62
    art.append(f'<circle cx="{px}" cy="{py}" r="8" fill="{GREEN}" fill-opacity=".5" class="pulse"/>'
               f'<circle cx="{px}" cy="{py}" r="8" fill="{GREEN}" fill-opacity=".5" class="pulse" '
               f'style="animation-delay:1s"/>')
    art.append(f'<g class="in" {delay(.5)}><path d="M{px} {py} C{px - 4} {py - 10} {px - 16} {py - 18} '
               f'{px - 16} {py - 30} A16 16 0 1 1 {px + 16} {py - 30} C{px + 16} {py - 18} {px + 4} {py - 10} '
               f'{px} {py}Z" fill="{GREEN}"/><path d="M{px - 6} {py - 30}h12M{px} {py - 36}v12" '
               f'stroke="{BG}" stroke-width="3.2" stroke-linecap="round"/></g>')
    for i, (dx, dy) in enumerate([(-70, -30), (60, 22), (-40, 30)]):
        art.append(f'<circle cx="{px + dx}" cy="{py + dy}" r="4" fill="{CYAN}" class="fade" '
                   f'{delay(.9 + i * .15)}/>')
    return project(590, 420, "FULL STACK · MERN", GREEN, "DoctorMap", "Doctor discovery & appointments",
                   ["Location-based doctor search", "JWT auth for doctors & patients",
                    "Appointment management", "Interactive map search"],
                   ["MongoDB", "Express", "React", "Node.js", "Leaflet"], "→ doctormap.netlify.app",
                   "".join(art), GREEN)


# ─────────────────────────────── timeline ───────────────────────────────
def timeline():
    w, h = 1200, 330
    y = 150
    x0, x1 = 70, 1130
    events = PROFILE["timeline"]
    xs = [220 + i * 340 for i in range(len(events))]
    length = x1 - x0
    out = [f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="url(#line)" stroke-width="3" '
           f'stroke-linecap="round" stroke-dasharray="{length}" stroke-dashoffset="{length}" '
           f'style="animation:draw 1.6s ease-out .2s forwards"/>',
           f'<path d="M{x1 - 10} {y - 8} L{x1 + 2} {y} L{x1 - 10} {y + 8}" fill="none" stroke="#A371F7" '
           f'stroke-width="3" stroke-linecap="round" class="fade" {delay(1.7)}/>',
           f'<text x="{x1}" y="{y - 22}" text-anchor="end" class="m fade" font-size="13" fill="{MUTED}" '
           f'{delay(1.8)}>next →</text>']
    for i, ((date, title, org, colour), x) in enumerate(zip(events, xs)):
        c = ACCENT[colour]
        d = 0.5 + i * 0.4
        now = i == len(events) - 1
        if now:
            out.append(f'<circle cx="{x}" cy="{y}" r="11" fill="{c}" class="pulse" style="animation-delay:{d + .4:.1f}s"/>')
        out.append(f'<g class="in" {delay(d)}>'
                   f'<circle cx="{x}" cy="{y}" r="11" fill="{BG}" stroke="{c}" stroke-width="4"/>'
                   f'<circle cx="{x}" cy="{y}" r="4" fill="{c}"/>'
                   f'<text x="{x}" y="{y - 32}" text-anchor="middle" class="m" font-size="16" font-weight="700" '
                   f'fill="{c}">{esc(date)}</text>'
                   f'<text x="{x}" y="{y + 46}" text-anchor="middle" class="s" font-size="19" font-weight="700" '
                   f'fill="{WHITE}">{esc(title)}</text>'
                   f'<text x="{x}" y="{y + 72}" text-anchor="middle" class="s" font-size="15" '
                   f'fill="{MUTED}">{esc(org)}</text></g>')
        if now:
            out.append(f'<g class="in" {delay(d + .2)}>{pill(x - 28, y - 70, "NOW", c)}</g>')
    by = 278
    out.append(f'<g class="in" {delay(1.9)}><rect x="{x0}" y="{by}" width="{x1 - x0}" height="28" rx="14" '
               f'fill="{GOLD}" fill-opacity=".08" stroke="{GOLD}" stroke-opacity=".45" stroke-dasharray="5 5"/>'
               f'<text x="{(x0 + x1) / 2}" y="{by + 19}" text-anchor="middle" class="m" font-size="13.5" '
               f'fill="{GOLD}">Founder · AVITA TECHNOLOGIES  —  websites, apps &amp; support for clients, '
               f'running alongside</text></g>')
    label = "Journey: " + "; ".join(f"{d} {t}, {o}" for d, t, o, _ in events) + "; Founder of AVITA TECHNOLOGIES"
    return svg(w, h, label, card(w, h, "".join(out), "git log --oneline --career"), BORDER_GRADIENT)


# ─────────────────────────────── headers & footer ───────────────────────
def header(num, text):
    w, h = 1200, 76
    tw = mono_width(text, 30)
    start = 40 + mono_width(f"{num} ", 18) + tw + 26
    body = (f'<text x="40" y="50" class="m in" font-size="18" fill="#8B949E">{num}</text>'
            f'<text x="{40 + mono_width(f"{num} ", 18):.0f}" y="50" class="m in" font-size="30" '
            f'font-weight="800" fill="url(#hd)" {delay(.1)}>{esc(text)}</text>'
            f'<line x1="{start:.0f}" y1="40" x2="{w - 40}" y2="40" stroke="url(#hdl)" stroke-width="2" '
            f'stroke-opacity=".7" stroke-dasharray="{w}" stroke-dashoffset="{w}" '
            f'style="animation:draw 1.2s ease-out .3s forwards"/>'
            f'<circle cx="{w - 40}" cy="40" r="4" fill="#7C3AED" class="fade" {delay(1.2)}/>')
    defs = ('<linearGradient id="hd" x1="0" y1="0" x2="1" y2="0">'
            '<stop offset="0" stop-color="#0891B2"/><stop offset="1" stop-color="#7C3AED"/></linearGradient>'
            '<linearGradient id="hdl" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1200" y2="0">'
            '<stop offset="0" stop-color="#0891B2"/><stop offset="1" stop-color="#7C3AED"/></linearGradient>')
    return svg(w, h, text, body, defs)


def footer():
    w, h = 1200, 230
    wave = "M0 0 C150 -40 300 40 450 0 S750 -40 900 0 S1200 40 1350 0 S1650 -40 1800 0 S2100 40 2250 0 S2550 -40 2700 0 V200 H0Z"
    defs = BORDER_GRADIENT + f"""
<linearGradient id="wv" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{CYAN}" stop-opacity=".55"/><stop offset="1" stop-color="{VIOLET}" stop-opacity=".55"/>
</linearGradient>"""
    inner = f"""
<g transform="translate(0 168)"><path d="{wave}" fill="url(#wv)" opacity=".45">
  <animateTransform attributeName="transform" type="translate" from="0 0" to="-900 0" dur="14s" repeatCount="indefinite"/></path></g>
<g transform="translate(0 186)"><path d="{wave}" fill="url(#wv)" opacity=".7">
  <animateTransform attributeName="transform" type="translate" from="-900 0" to="0 0" dur="10s" repeatCount="indefinite"/></path></g>
<text x="{w / 2}" y="86" text-anchor="middle" class="s in" font-size="34" font-weight="800" fill="url(#brand)">Building products. Solving problems. Writing code.</text>
<text x="{w / 2}" y="124" text-anchor="middle" class="m in" font-size="16" fill="{MUTED}" {delay(.3)}>thanks for stopping by — let's build something together</text>"""
    return svg(w, h, "Building products. Solving problems. Writing code.", card(w, h, inner), defs)


# ─────────────────────────────── main ───────────────────────────────────
def write(name, content):
    (OUT / name).write_text(content, encoding="utf-8")
    print("wrote", name)


def main():
    OUT.mkdir(exist_ok=True)
    write("hero.svg", hero())
    write("timeline.svg", timeline())
    write("project-yatri.svg", yatri())
    write("project-stockest.svg", stockest())
    write("project-doctormap.svg", doctormap())
    write("footer.svg", footer())
    for i, name in enumerate(["whoami", "stack", "journey", "projects", "activity", "connect"], 1):
        write(f"h-{name}.svg", header(f"{i:02d}", f"~/{name}"))

    # Live data. Each run saves what it fetched to assets/data.json; if GitHub
    # cannot be reached, the cards are drawn from the last good fetch instead.
    cache = OUT / "data.json"
    try:
        days = contributions()
        langs, repos = languages()
        data = {"fetched": dt.date.today().isoformat(), "days": days, "langs": langs, "repos": repos}
        cache.write_text(json.dumps(data, indent=1), encoding="utf-8")
    except Exception as err:  # noqa: BLE001
        if not cache.exists():
            print(f"warning: could not fetch GitHub data ({err}) and no cache; skipping stat cards",
                  file=sys.stderr)
            return
        print(f"warning: could not fetch GitHub data ({err}); using {cache.name}", file=sys.stderr)
        data = json.loads(cache.read_text(encoding="utf-8"))
    days, langs, repos = data["days"], data["langs"], data["repos"]
    fetched = dt.date.fromisoformat(data["fetched"]).strftime("%d %b %Y")
    current, longest = streaks(days)
    total = sum(d["count"] for d in days)
    stats = [("Contributions", f"{total:,} in the last 12 months"),
             ("Streak", f"{current} days current · {longest} days longest"),
             ("Repos", f"{repos} public · refreshed {fetched}")]
    write("about.svg", about(stats))
    write("activity.svg", activity(days, repos, langs, fetched))

if __name__ == "__main__":
    main()
