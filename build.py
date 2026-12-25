"""Baut die animierten SVG-Karten und das README.

  GH_TOKEN=... python build.py         Zahlen von GitHub holen, dann bauen
  python build.py offline              nur bauen (Zahlen aus data.json)
  python build.py portrait bild.png    portrait.txt neu erzeugen (braucht Pillow)
"""
import hashlib
import json
import math
import os
import random
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from html import escape
from itertools import count
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

HERE = Path(__file__).parent
USER = "ZombieEcki"

# ---------- Inhalte ----------
NAME = "ECKI"
CLAIM = "Entwickelt LUMIRA, den Infospiegel für Feuerwehrfamilien"
PLACE = "Deutschland"
ABOUT = [
    ("entwickle LUMIRA weiter", "Dez 2026"),
    ("Self-Service-Portal für LUMIRA gebaut", "Jul 2026"),
    ("eigene MagicMirror-Module geschrieben", "Jul 2026"),
    ("LUMIRA gestartet", "Jul 2026"),
    ("init: GitHub-Konto angelegt", "Mär 2019"),
]
STACK = [  # Name, Kürzel, Kachelfarbe, Schriftfarbe
    ("JavaScript", "JS", "#f7df1e", "#111"), ("Node.js", "N", "#3c873a", "#fff"),
    ("Python", "PY", "#3776ab", "#ffd43b"), ("C#", "C#", "#68217a", "#fff"),
    ("PHP", "PHP", "#4f5b93", "#fff"), ("Laravel", "LV", "#ff2d20", "#fff"),
    ("HTML", "<>", "#e34f26", "#fff"), ("CSS", "CSS", "#663399", "#fff"),
    ("Docker", "DK", "#2496ed", "#fff"), ("Bash", "SH", "#3a4750", "#7ee787"),
    ("PowerShell", "PS", "#012456", "#fff"), ("Raspberry Pi", "PI", "#c51a4a", "#fff"),
]
PROJECT = ("LUMIRA", "https://github.com/ZombieEcki/LUMIRA",
           ["MagicMirror²-System für Feuerwehrangehörige und ihre Familien.",
            "Alarm, Kalender und Familienplan auf einem Raspberry Pi."],
           ["Raspberry Pi", "MagicMirror²", "Node.js"])
PRIVATE = [  # Name, Text (höchstens 32 Zeichen je Zeile), Stichworte. Steht öffentlich im Profil!
    ("YGGDRASIL", ["Persönliches Portal mit dem", "Sprach-Agenten HUGIN und dem", "Heimnetz-Dashboard MIDGARD."],
     ["JavaScript", "Python"]),
    ("Concrete Homes Tycoon", ["Aufbauspiel rund um den Hausbau:", "Aufträge annehmen, Häuser bauen,", "Schlüssel übergeben."],
     ["C#", "Unity"]),
    ("KZB-Portal", ["Community-Portal mit Profilen,", "Spielzeiten, Steam-Anbindung", "und eigenem Discord-Bot."],
     ["Python", "Docker"]),
]

# ---------- Aussehen ----------
THEMES = {
    "dark": dict(bg="#050a14", line="#12233d", ink="#e6edf7", mute="#8b9bb4", a="#58a6ff", l0="#0c1626",
                 l1="#0e2d5c", l2="#134a94", l3="#1f6feb", l4="#58a6ff", l5="#cfe6ff",
                 g1="#1f6feb", g2="#cfe6ff", g3="#4a5f80", g4="#58a6ff", g5="#134a94", g6="#26344a"),
    "light": dict(bg="#f7faff", line="#d3e0f5", ink="#0d1b2e", mute="#55657d", a="#0b57c2", l0="#e6edf7",
                  l1="#c3dbfa", l2="#8fbdf7", l3="#1f6feb", l4="#0b4fb3", l5="#0a2a5e",
                  g1="#1f6feb", g2="#0a2a5e", g3="#6cb0ff", g4="#4b5b74", g5="#a9c4ea", g6="#d5dde9"),
}
CYCLE = 18  # Sekunden pro Durchlauf
CSS = """
text{font:14px ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;fill:var(--ink)}
.b{font-weight:700}.s{font-size:12px}.m{fill:var(--mute)}.a{fill:var(--a)}
.p{fill:var(--bg);stroke:var(--line)}.o{fill:none;stroke:var(--mute);stroke-width:1.5}
.l0{fill:var(--l0)}.l1{fill:var(--l1)}.l2{fill:var(--l2)}.l3{fill:var(--l3)}.l4{fill:var(--l4)}.l5{fill:var(--l5)}
.g1{fill:var(--g1)}.g2{fill:var(--g2)}.g3{fill:var(--g3)}.g4{fill:var(--g4)}.g5{fill:var(--g5)}.g6{fill:var(--g6)}
.d1{fill:#0e2d5c}.d2{fill:#134a94}.d3{fill:#1f6feb}.d4{fill:#58a6ff}.d5{fill:#cfe6ff}.d6{fill:#fff}
.noise{opacity:0}.wire{stroke:var(--l3);stroke-width:2;stroke-dasharray:1}
@media (prefers-reduced-motion:no-preference){
.pop,.lit,.flip,.row,.wire,.noise{animation:pop Ts infinite backwards;transform-box:fill-box;transform-origin:center}
.lit{animation-name:lit}.flip{animation-name:flip}.row{animation-name:row}.wire{animation-name:wire}.noise{animation-name:noise}
.k{animation:k 1.3s infinite alternate}.eye{animation:eye 2.4s infinite alternate ease-in-out}
}
@keyframes pop{0%{opacity:0;transform:scale(.2)}3%,95%{opacity:1;transform:none}98%,100%{opacity:0;transform:scale(.2)}}
@keyframes lit{0%{opacity:0;fill:var(--l5)}2%{opacity:1;fill:var(--l5)}8%,84%{opacity:1;fill:var(--l3)}86%,100%{opacity:0;fill:var(--l3)}}
@keyframes flip{0%{opacity:0;transform:scaleX(0)}4%,95%{opacity:1;transform:none}98%,100%{opacity:0;transform:scaleX(0)}}
@keyframes row{0%{opacity:0;transform:translateX(-12px)}4%,95%{opacity:1;transform:none}98%,100%{opacity:0}}
@keyframes wire{0%{stroke-dashoffset:1}14%,95%{stroke-dashoffset:0}98%,100%{stroke-dashoffset:1}}
@keyframes noise{0%,8%{opacity:1}11%,98%{opacity:0}100%{opacity:1}}
@keyframes k{from{opacity:.15}to{opacity:1}}
@keyframes eye{from{fill:#58a6ff}to{fill:#fff}}
""".replace("Ts", f"{CYCLE}s")

FONT = {  # 5x7-Pixelschrift, nur die benötigten Zeichen
    "E": "11111 10000 10000 11110 10000 10000 11111", "C": "01111 10000 10000 10000 10000 10000 01111",
    "K": "10001 10010 10100 11000 10100 10010 10001", "I": "11111 00100 00100 00100 00100 00100 11111",
    "J": "00111 00010 00010 00010 00010 10010 01100", "S": "01111 10000 10000 01110 00001 00001 11110",
    "N": "10001 11001 11001 10101 10011 10011 10001", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "H": "10001 10001 10001 11111 10001 10001 10001",
    "D": "11110 10001 10001 10001 10001 10001 11110", "L": "10000 10000 10000 10000 10000 10000 11111",
    "V": "10001 10001 10001 10001 10001 01010 00100", "#": "01010 01010 11111 01010 11111 01010 01010",
    "<": "00010 00100 01000 10000 01000 00100 00010", ">": "01000 00100 00010 00001 00010 00100 01000",
}


def pixels(text):
    """(Spalte, Zeile) aller gesetzten Pixel eines Textes."""
    return [(i * 6 + x, y) for i, ch in enumerate(text)
            for y, bits in enumerate(FONT[ch].split()) for x, bit in enumerate(bits) if bit == "1"]


# ---------- Zahlen ----------
def api(path):
    req = Request("https://api.github.com" + path, headers={
        "Authorization": "Bearer " + os.environ["GH_TOKEN"], "Accept": "application/vnd.github+json"})
    with urlopen(req, timeout=30) as res:
        return json.load(res)


def pages(path):
    for n in count(1):
        part = api(f"{path}{'&' if '?' in path else '?'}per_page=100&page={n}")
        yield from part
        if len(part) < 100:
            return


def load(repo):
    base = "/repos/" + repo["full_name"]
    try:
        commits = list(pages(base + "/commits"))
    except HTTPError as err:
        if err.code != 409:  # 409 = leeres Repo
            raise
        commits = []
    # Commits ohne verknüpftes Konto zählen mit, die anderer Konten nicht.
    # Schlüssel ohne SHA, damit in ein anderes Repo übernommene Historie nur einmal zählt.
    mine = {(c["commit"]["author"]["date"], c["commit"]["message"]) for c in commits
            if (c["author"] or {}).get("login", USER) == USER}
    return mine, api(base + "/languages")


def fetch():
    repos = [r for r in pages("/user/repos?affiliation=owner") if not r["fork"] and r["name"] != USER]
    if not any(r["private"] for r in repos):
        sys.exit("Abbruch: Das Token sieht keine privaten Repos, die Zahlen wären falsch.")
    with ThreadPoolExecutor(8) as pool:
        loaded = list(pool.map(load, repos))
    commits = set().union(*(mine for mine, _ in loaded))
    languages = Counter()
    for _, sizes in loaded:
        languages.update(sizes)
    return {  # landet öffentlich im Repo: nur Summen, keine Namen privater Repos
        "stand": date.today().isoformat(),
        "commits": len(commits),
        "prs": api(f"/search/issues?q=author:{USER}+type:pr")["total_count"],
        "repos": len(repos),
        "project_commits": next(len(m) for r, (m, _) in zip(repos, loaded) if r["name"] == PROJECT[0]),
        "languages": dict(languages.most_common()),
        # shortcut: Tage in UTC, Commits kurz nach Mitternacht zählen zum Vortag
        "days": dict(sorted(Counter(stamp[:10] for stamp, _ in commits).items())),
    }


def streaks(days, today):
    """(aktuelle, längste) Serie in Tagen; heute darf noch fehlen."""
    best = run = 0
    last = None
    for day in sorted(map(date.fromisoformat, days)):
        run = run + 1 if last and day - last == timedelta(1) else 1
        best, last = max(best, run), day
    return (run if last and today - last <= timedelta(1) else 0), best


def shares(languages, top=5):
    """[(Name, Prozent, Kästchen)], Kästchen ergeben zusammen genau 100."""
    items = list(languages.items())
    items = items[:top] + [("Andere", sum(n for _, n in items[top:]))]
    total = sum(n for _, n in items)
    exact = [100 * n / total for _, n in items]
    cells = [int(x) for x in exact]
    for i in sorted(range(len(items)), key=lambda i: cells[i] - exact[i])[:100 - sum(cells)]:
        cells[i] += 1
    return [(name, pct, n) for (name, _), pct, n in zip(items, exact, cells)]


def de(n, digits=0):
    return f"{n:,.{digits}f}".translate(str.maketrans(",.", ".,"))


# ---------- SVG-Bausteine ----------
def rect(x, y, w, h=None, cls="", delay=None, r=2, extra=""):
    wait = "" if delay is None else f' style="animation-delay:{delay:.2f}s"'
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h or w:g}" rx="{r}" class="{cls}"{wait}{extra}/>'


def text(x, y, content, cls="", extra=""):
    return f'<text x="{x:g}" y="{y:g}" class="{cls}"{extra}>{escape(content)}</text>'


def panel(x, w, h):
    return rect(x + .5, .5, w - 1, h - 1, "p", r=10)


def head(x, title, command=""):
    return (rect(x, 20, 11, cls="l3") + text(x + 20, 30, title, "b")
            + text(x + 34 + 8.5 * len(title), 30, command, "m s"))


def group(cls, delay, content):
    return f'<g class="{cls}" style="animation-delay:{delay:.2f}s">{content}</g>'


def hero(_):
    out = [panel(0, 840, 270), rect(16, 10, 230, 250, r=8, extra=' fill="#050a14"')]
    bands = {}
    for y, line in enumerate((HERE / "portrait.txt").read_text().split()):
        for x, level in enumerate(line):
            if level != "0":
                bands.setdefault((level, 0 if level == "6" else (x + y) // 6), []).append(f"M{17 + x * 5} {11 + y * 5}h4v4h-4z")
    for (level, band), cells in sorted(bands.items()):
        path = f'<path class="d{level}{" eye" if level == "6" else ""}" d="{"".join(cells)}"/>'
        out.append(group("pop", 2.2 if level == "6" else band * .1, path))
    rng = random.Random(7)
    noise = [rect(284 + x * 19, 24 + y * 19, 16, cls=f"k l{rng.randint(1, 5)}", delay=-rng.random() * 2.6, r=3)
             for x in range(28) for y in range(9)]
    out.append(f'<g class="noise">{"".join(noise)}</g>')
    out += [rect(303 + x * 19, 43 + y * 19, 16, cls="l3 lit", delay=1.4 + x * .05 + y * .02, r=3) for x, y in pixels(NAME)]
    out.append(group("row", 2.4, text(303, 224, CLAIM, "b", ' style="font-size:14px"')))
    out.append(group("row", 2.6, rect(303, 238, 9, cls="l3") + text(320, 247, PLACE, "m s")))
    return 840, 270, f"{NAME}. {CLAIM}. {PLACE}.", out


def about(_):
    step, last = 34, 64 + (len(ABOUT) - 1) * 34
    out = [panel(0, 840, last + 28), head(20, "about", "git log --graph"),
           f'<path class="wire" pathLength="1" d="M31 64V{last}"/>']
    for i, (line, when) in enumerate(ABOUT):
        y = 64 + i * step
        node = (rect(25, y - 6, 12, cls="pop l3", delay=.2 + i * .3, r=3) if i else
                rect(25, y - 6, 12, cls="p", r=3, extra=' style="stroke:var(--l3);stroke-width:2"'))
        ref = '<tspan class="a">(HEAD → main) </tspan>' if i == 0 else ""
        body = (f'<text x="56" y="{y + 5}"><tspan class="m">{hashlib.sha1(line.encode()).hexdigest()[:7]} </tspan>'
                f'{ref}<tspan class="b">{escape(line)}</tspan></text>'
                + text(820, y + 5, when, "m s", ' text-anchor="end"'))
        out += [node, group("row", .3 + i * .3, body)]
    return 840, last + 28, "Über mich: " + "; ".join(f"{line} ({when})" for line, when in ABOUT) + ".", out


def stack(_):
    out = [panel(0, 840, 256), head(20, "stack", f"ls ~/stack | wc -l  {len(STACK)}")]
    for i, (name, short, color, ink) in enumerate(STACK):
        x, y = 20 + i % 6 * 135, 48 + i // 6 * 98
        size = 4 if len(short) < 3 else 2.5
        left = x + 62.5 - (len(short) * 6 - 1) * size / 2
        top = y + 34 - 3.5 * size
        glyph = "".join(rect(left + px * size, top + py * size, size - .5, r=.5, extra=f' fill="{ink}"')
                        for px, py in pixels(short))
        out.append(rect(x + .5, y + .5, 124, 87, "p", r=8))
        out.append(group("flip", .2 + i * .15, rect(x + 36, y + 10, 53, 48, r=7, extra=f' fill="{color}"') + glyph
                         + text(x + 62.5, y + 76, name, "s b", ' text-anchor="middle"')))
    return 840, 256, "Stack: " + ", ".join(s[0] for s in STACK) + ".", out


def stats(data):
    bars = [("Commits", data["commits"]), ("aktive Tage", len(data["days"])), ("PRs", data["prs"]),
            ("Sprachen", len(data["languages"])), ("Repos", data["repos"])]
    out = [panel(0, 484, 268), head(20, "stats", "--scale log"), panel(500, 340, 268), head(520, "languages")]
    top = max(n for _, n in bars)
    for i, (label, n) in enumerate(bars):
        x = 28 + i * 90
        cells = max(1, round(14 * math.log(n + 1) / math.log(top + 1)))
        out += [rect(x, 224 - c * 11, 56, 9, f"pop l{4 if c == cells - 1 else 3}", .2 + i * .15 + c * .07) for c in range(cells)]
        out.append(group("row", 1.2 + i * .15, text(x + 28, 224 - cells * 11, de(n), "b", ' text-anchor="middle"')))
        out.append(text(x + 28, 252, label, "m s", ' text-anchor="middle"'))
    langs = shares(data["languages"])
    order = [i for i, (_, _, n) in enumerate(langs, 1) for _ in range(n)]
    out += [rect(520 + c % 10 * 14, 218 - c // 10 * 14 - 14 + 20, 12, cls=f"pop g{g}", delay=.3 + c * .02) for c, g in enumerate(order)]
    for i, (name, pct, _) in enumerate(langs, 1):
        y = 98 + (i - 1) * 25
        out.append(rect(680, y - 10, 11, cls=f"g{i}") + text(699, y, name, "s b")
                   + text(822, y, de(pct, 1) + " %", "m s", ' text-anchor="end"'))
    alt = ("Statistik: " + ", ".join(f"{de(n)} {label}" for label, n in bars) + ". Sprachen: "
           + ", ".join(f"{name} {de(pct, 1)} %" for name, pct, _ in langs) + ".")
    return 840, 268, alt, out


def streak(data):
    today = date.fromisoformat(data["stand"])
    start = today - timedelta(today.weekday() + 52 * 7)
    current, best = streaks(data["days"], today)
    year = {d: n for d, n in data["days"].items() if date.fromisoformat(d) >= start}
    top = max(year.values(), default=1)
    out = [panel(0, 840, 184), head(20, "streak")]
    for i, label in ((0, "Mo"), (2, "Mi"), (4, "Fr")):
        out.append(text(20, 83 + i * 11.5, label, "m s", ' style="font-size:10px"'))
    for week in range(53):
        monday, cells = start + timedelta(week * 7), []
        for wd in range(7):
            day = monday + timedelta(wd)
            if day <= today:
                n = year.get(day.isoformat(), 0)
                level = math.ceil(5 * math.log(n + 1) / math.log(top + 1))
                cells.append(rect(44 + week * 11.5, 74 + wd * 11.5, 9.5, cls=f"l{level}"))
        out.append(group("pop", .2 + week * .035, "".join(cells)))
        if monday.day <= 7:
            month = "Jan Feb Mär Apr Mai Jun Jul Aug Sep Okt Nov Dez".split()[monday.month - 1]
            out.append(text(44 + week * 11.5, 64, month, "m", ' style="font-size:10px"'))
    figures = [(sum(year.values()), "Commits in 12 Monaten", "a"), (current, "Tage aktuelle Serie", ""), (best, "Tage längste Serie", "")]
    for i, (n, label, cls) in enumerate(figures):
        out.append(group("row", 1.6 + i * .2, text(676, 64 + i * 40, de(n), "b " + cls, ' style="font-size:17px"')
                         + text(676, 79 + i * 40, label, "m", ' style="font-size:11px"')))
    return 840, 184, "Beitragskalender: " + ", ".join(f"{de(n)} {label}" for n, label, _ in figures) + ".", out


def pills(x, y, tags, delay):
    out = []
    for i, tag in enumerate(tags):
        width = 22 + 7.3 * len(tag)
        out.append(group("flip", delay + i * .15, rect(x + .5, y + .5, width, 23, "p", r=11)
                         + text(x + width / 2, y + 16, tag, "s b", ' text-anchor="middle"')))
        x += width + 8
    return out


def project(data):
    name, _, lines, tags = PROJECT
    out = [panel(0, 840, 176), head(20, "projects", "gh repo list --public"),
           '<path class="o" d="M23 54h12v16h-12zM23 66h12M26 70v4l2-1.5 2 1.5v-4"/>',
           text(46, 68, name, "b a", ' style="font-size:17px"'), rect(116, 54, 52, 18, "p", r=9), text(142, 67, "Public", "m", ' text-anchor="middle" style="font-size:11px"')]
    out += [rect(766 + i * 14, 56, 11, cls=f"k l{level}", delay=-i * .4) for i, level in enumerate((5, 2, 3, 4))]
    out += [group("row", .4 + i * .2, text(20, 98 + i * 21, line)) for i, line in enumerate(lines)]
    out += pills(20, 138, ["JavaScript", f"{data['project_commits']} Commits", *tags], .8)
    return 840, 176, f"Projekt {name}: {' '.join(lines)}", out


def private(_):
    out = [panel(0, 840, 210), head(20, "projects", "gh repo list --private")]
    for i, (name, lines, tags) in enumerate(PRIVATE):
        x = 20 + i * 270
        out += [rect(x + .5, 48.5, 259, 141, "p", r=8), text(x + 14, 74, name, "b a")]
        out += [group("row", .3 + i * .3 + n * .12, text(x + 14, 98 + n * 18, line, "s")) for n, line in enumerate(lines)]
        out += pills(x + 14, 154, tags, .8 + i * .3)
    return 840, 210, "Private Projekte: " + "; ".join(f"{name}: {' '.join(lines)}" for name, lines, _ in PRIVATE), out


def push(data):
    n = de(data["commits"])
    out = [panel(0, 840, 112), '<text x="20" y="34"><tspan class="a b">$ </tspan><tspan class="b">git push origin main</tspan></text>',
           group("row", .4, text(20, 58, f"Writing objects: 100% ({n}/{n}), done.", "m"))]
    out += [rect(20 + i * 14, 76, 11, cls=f"pop l{3 if i < 38 else 4}", delay=.6 + i * .04) for i in range(44)]
    out.append(group("row", 2.6, text(820, 86, "Everything up-to-date", "a s", ' text-anchor="end"')))
    return 840, 112, "git push origin main: Everything up-to-date", out


def build(data):
    (HERE / "cards").mkdir(exist_ok=True)
    readme = ["<!-- Erzeugt von build.py, Texte dort ändern. -->"]
    for make in (hero, about, stack, stats, streak, project, private, push):
        name = make.__name__
        w, h, alt, body = make(data)
        for theme, colors in THEMES.items():
            tokens = "svg{" + ";".join(f"--{k}:{v}" for k, v in colors.items()) + "}"
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
                   f'<title>{escape(alt)}</title><style>{tokens}{CSS}</style>{"".join(body)}</svg>')
            ET.fromstring(svg)  # bricht ab, bevor eine kaputte Karte geschrieben wird
            (HERE / "cards" / f"{name}-{theme}.svg").write_text(svg, encoding="utf-8")
        tag = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="cards/{name}-dark.svg">'
               f'<img src="cards/{name}-light.svg" width="100%" alt="{escape(alt)}"></picture>')
        readme.append(f'<a href="{PROJECT[1]}">{tag}</a>' if make is project else tag)
    (HERE / "README.md").write_text("\n\n".join(readme) + "\n", encoding="utf-8")


def portrait(source):
    from PIL import Image
    img = Image.open(source).convert("RGB").crop((210, 20, 790, 650)).resize((46, 50), Image.Resampling.BOX)
    rows = []
    for y in range(50):
        row = ""
        for x in range(46):
            r, g, b = img.getpixel((x, y))
            light = .3 * r + .59 * g + .11 * b
            row += "6" if b > 110 and b - r > 45 else str(sum(light > t for t in (24, 52, 74, 105, 150)))
        rows.append(row)
    (HERE / "portrait.txt").write_text("\n".join(rows) + "\n")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "portrait":
        portrait(sys.argv[2])
    else:
        store = HERE / "data.json"
        if mode != "offline":
            store.write_text(json.dumps(fetch(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        build(json.loads(store.read_text(encoding="utf-8")))
