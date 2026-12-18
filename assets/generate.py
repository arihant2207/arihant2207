#!/usr/bin/env python3
"""Builds the SVGs used by README.md. Edit the content below, then run: python3 assets/generate.py

`python3 assets/generate.py --github-stats DIR` fetches live GitHub numbers (needs GITHUB_TOKEN) and writes DIR/github-stats.svg.
"""
import base64
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).parent
SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
BG, BG2, SURFACE, BORDER = '#161b22', '#0d1117', '#21262d', '#30363d'
FG, MUTED, COMMENT = '#e6edf3', '#6e7681', '#8b949e'
BLUE, CYAN, PURPLE, MAGENTA = '#7aa2f7', '#7dcfff', '#bb9af7', '#ff007c'
GREEN, YELLOW, ORANGE, RED = '#9ece6a', '#e0af68', '#ff9e64', '#f7768e'


def write(name, w, h, label, defs, css, body):
    label = escape(label, {'"': '&quot;'})
    (OUT / name).write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">
<title>{label}</title>
<defs>{defs}</defs>
<style>
text {{ font-family: {SANS}; }}
.mono {{ font-family: {MONO}; }}
{css}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
</style>
{body}
</svg>
''')


def grad(id_, stops, x2=1, y2=0):
    s = ''.join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f'<linearGradient id="{id_}" x1="0" y1="0" x2="{x2}" y2="{y2}">{s}</linearGradient>'


GLOW = '<filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
BLUR = '<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="60"/></filter>'
CARD = (grad('cardBg', [(0, BG2), (1, BG)], 1, 1)
        + '<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#30363d"/></pattern>')


def card(w, h, glow_at, body, tint=BLUE):
    """Dark rounded panel with a dot grid and one soft, slowly drifting accent glow."""
    gx, gy = glow_at
    return (f'<defs><clipPath id="frame"><rect width="{w}" height="{h}" rx="16"/></clipPath></defs><g clip-path="url(#frame)">'
            f'<rect width="{w}" height="{h}" fill="url(#cardBg)"/><rect width="{w}" height="{h}" fill="url(#dots)" opacity=".55"/>'
            f'<circle class="drift" cx="{gx}" cy="{gy}" r="260" fill="{tint}" opacity=".16" filter="url(#blur)"/>'
            f'<circle class="drift" cx="{gx + 160}" cy="{gy + 200}" r="200" fill="{PURPLE}" opacity=".09" filter="url(#blur)" style="animation-delay:-6s"/>'
            f'{body}</g><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="none" stroke="{BORDER}" stroke-width="2"/>')


CARD_CSS = """
.drift { animation: drift 14s ease-in-out infinite alternate; }
@keyframes drift { from { transform: translate(-40px, 10px); } to { transform: translate(40px, -10px); } }
.rise { animation: rise 1s cubic-bezier(.2,.8,.2,1) both; }
@keyframes rise { from { opacity: 0; transform: translateY(12px); } }
"""


def hero():
    W, H = 1200, 320
    body = f'<text x="1120" y="258" text-anchor="end" font-size="220" font-weight="800" letter-spacing="6" fill="url(#accentX)" fill-opacity=".32">AJ</text><rect x="72" y="96" width="4" height="132" rx="2" fill="url(#accent)"/><g class="rise"><text x="100" y="162" font-size="76" font-weight="700" fill="{FG}" letter-spacing="-1">Arihant Jain</text><text x="102" y="204" font-size="24" fill="{COMMENT}">AI/ML Engineer · Full-Stack Developer</text></g><text x="102" y="244" class="mono rise" font-size="17" letter-spacing="3" style="animation-delay:.25s"><tspan fill="{BLUE}">ARTIFICIAL INTELLIGENCE</tspan><tspan fill="{MUTED}"> / </tspan><tspan fill="{PURPLE}">FULL-STACK</tspan><tspan fill="{MUTED}"> / </tspan><tspan fill="{GREEN}">SOFTWARE DEVELOPMENT</tspan></text>'
    defs = CARD + BLUR + grad('accent', [(0, BLUE), (1, PURPLE)], 0, 1) + grad('accentX', [(0, BLUE), (1, PURPLE)])
    write('hero.svg', W, H, 'Arihant Jain — AI/ML Engineer · Full-Stack Developer', defs, CARD_CSS, card(W, H, (980, 160), body))
def mono_line(segs, x0, y, cw):
    """Places each coloured segment on a fixed character grid so columns line up in any monospace font."""
    out, col = [], 0
    for seg in segs:
        text, color, bold = (seg + (False,))[:3]
        lead, core = len(text) - len(text.lstrip(' ')), text.strip(' ')
        if core:
            weight = ' font-weight="700"' if bold else ''
            out.append(f'<text class="mono" x="{x0 + (col + lead) * cw:.1f}" y="{y}" fill="{color}"{weight} textLength="{len(core) * cw:.1f}">{escape(core)}</text>')
        col += len(text)
    return ''.join(out), col


def json_line(key, vals, last=False):
    segs = [('  "' + key + '"', BLUE), (':' + ' ' * (9 - len(key)), FG), ('[', FG)]
    for i, v in enumerate(vals):
        segs.append((f'"{v}"', GREEN))
        if i < len(vals) - 1:
            segs.append((', ', FG))
    segs.append((']' + ('' if last else ','), FG))
    return segs


def terminal():
    W, FS, CW, LH, X0, TOP = 860, 14, 8.4, 22, 26, 70
    prompt = [('arihant', GREEN, True), ('@', FG), ('silveroak', CYAN, True), (' ~ ', BLUE), ('$ ', PURPLE)]
    script = [
        ('whoami', [[('Arihant Jain', FG, True), (' · B.Tech IT @ Silver Oak University · CGPA 8.61', COMMENT)]]),
        ('cat focus.txt', [[('AI/ML Engineer', FG), (' · ', COMMENT), ('Applied AI, NLP & Full-Stack Development', CYAN, True)]]),
        ('ls ~/work', [[('ai-ml/', BLUE, True), ('  full-stack/', BLUE, True), ('  mobile-apps/', BLUE, True), ('  data-driven/', BLUE, True)]]),
        ('cat stack.json', [[('{', FG)], json_line('languages', ['Python', 'JavaScript', 'TypeScript', 'SQL']), json_line('backend', ['FastAPI', 'Node.js', 'Express', 'REST APIs']), json_line('frontend', ['React', 'Next.js', 'React Native']), json_line('ai_ml', ['PyTorch', 'Transformers', 'LangChain', 'scikit-learn']), json_line('tools', ['PostgreSQL', 'Supabase', 'Docker', 'Git'], last=True), [('}', FG)]]),
        ('cat build.txt', [[('GeoVision', CYAN, True), (' · ', COMMENT), ('ResumeBoost', CYAN, True), (' · ', COMMENT), ('MiniLedger', CYAN, True)]]),
        ('echo $MOTTO', [[('"Build useful things. Keep learning."', YELLOW, True)]]),
    ]
    rows, typing, row, t = [], [], 0, 0.5
    for cmd, outs in script:
        y = TOP + row * LH
        p, pc = mono_line(prompt, X0, y, CW)
        c, _ = mono_line([(cmd, FG)], X0 + pc * CW, y, CW)
        n, start, i = len(cmd), t + 0.45, len(rows)
        dur, cx, shift = max(0.3, n * 0.055), X0 + pc * CW, f'transform:translateX({n * CW:.1f}px)'
        rows.append((t, f'{p}{c}' f'<rect x="{cx:.1f}" y="{y - FS}" width="{n * CW + 4:.1f}" height="{LH}" fill="{BG}" style="{shift};animation-name:k{i}"/>' f'<rect x="{cx:.1f}" y="{y - FS + 1}" width="{CW:.1f}" height="{FS + 3}" fill="{FG}" style="{shift};opacity:0;animation-name:k{i},v{i}"/>'))
        typing.append((i, n, t, start, dur))
        row, t = row + 1, start + dur + 0.3
        for segs in outs:
            rows.append((t, mono_line(segs, X0, TOP + row * LH, CW)[0]))
            row, t = row + 1, t + 0.07
        t += 0.35
    y = TOP + row * LH
    p, pc = mono_line(prompt, X0, y, CW)
    rows.append((t, f'{p}<rect class="blink" x="{X0 + pc * CW:.1f}" y="{y - FS + 1}" width="{CW:.1f}" height="{FS + 3}" fill="{FG}"/>'))
    T = t + 6
    at = lambda sec: f'{100 * sec / T:.2f}%'
    keys = [f'@keyframes s{i} {{ 0%, {at(t0)} {{ opacity: 0; }} {at(t0 + 0.01)}, 98% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}' for i, (t0, _) in enumerate(rows)]
    for i, n, t0, start, dur in typing:
        keys.append(f'@keyframes k{i} {{ 0%, {at(start)} {{ transform: translateX(0); animation-timing-function: steps({n}, end); }} {at(start + dur)}, 100% {{ transform: translateX({n * CW:.1f}px); }} }}')
        keys.append(f'@keyframes v{i} {{ 0%, {at(t0)} {{ opacity: 0; }} {at(t0 + 0.01)}, {at(start + dur + 0.25)} {{ opacity: 1; }} {at(start + dur + 0.26)}, 100% {{ opacity: 0; }} }}')
    rows = [f'<g style="animation-name:s{i}">{markup}</g>' for i, (_, markup) in enumerate(rows)]
    H = TOP + row * LH + 24
    css = f'.mono {{ font-size: {FS}px; }} .ttl {{ font-size: 12px; fill: {COMMENT}; }} g, rect {{ animation-duration: {T:.2f}s; animation-iteration-count: infinite; animation-timing-function: linear; }} {chr(10).join(keys)} .blink {{ animation: blink 1s steps(1) infinite; }} @keyframes blink {{ 50% {{ opacity: 0; }} }}'
    body = f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="{BG}"/><rect x="1" y="1" width="{W - 2}" height="38" rx="12" fill="{BG2}"/><rect x="1" y="26" width="{W - 2}" height="13" fill="{BG2}"/><circle cx="24" cy="20" r="6.5" fill="{RED}"/><circle cx="46" cy="20" r="6.5" fill="{YELLOW}"/><circle cx="68" cy="20" r="6.5" fill="{GREEN}"/><text x="{W / 2}" y="24" text-anchor="middle" class="mono ttl">arihant@silveroak: ~ — zsh</text>{''.join(rows)}<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="none" stroke="{BORDER}" stroke-width="2"/>'
    write('terminal.svg', W, H, 'Terminal: Arihant Jain, B.Tech IT at Silver Oak University, CGPA 8.61, focused on AI/ML and full-stack development', '', css, body)
def stats():
    W, H, GAP, TH = 860, 160, 16, 140
    TW = (W - 3 * GAP) / 4
    tiles = [('8.61', 'CGPA · SILVER OAK', GREEN), ('TOP 7', 'SIH 2025 INTERNAL ROUND', BLUE), ('3', 'FEATURED PROJECTS', PURPLE), ('2027', 'GRADUATION YEAR', YELLOW)]
    body = []
    for i, (value, label, color) in enumerate(tiles):
        x = i * (TW + GAP)
        body.append(f'<rect x="{x + 1:.1f}" y="11" width="{TW - 2:.1f}" height="{TH}" rx="14" fill="{BG}" stroke="{BORDER}" stroke-width="1.5"/><rect x="{x + 24:.1f}" y="11" width="28" height="3" rx="1.5" fill="{color}"/><text x="{x + TW / 2:.1f}" y="82" text-anchor="middle" font-size="36" font-weight="700" fill="{FG}">{escape(value)}</text><text x="{x + TW / 2:.1f}" y="116" text-anchor="middle" font-size="11" font-weight="700" letter-spacing=".7" fill="{COMMENT}">{escape(label)}</text>')
    write('stats.svg', W, H, 'CGPA 8.61 at Silver Oak University · Top 7 teams at SIH 2025 internal round · Three featured projects · B.Tech graduation 2027', '', '', ''.join(body))
def footer():
    W, H = 1200, 170
    body = f'<text x="600" y="68" text-anchor="middle" font-size="34" font-weight="600" fill="{FG}">Thanks for visiting</text><text x="600" y="106" text-anchor="middle" font-size="22" fill="{COMMENT}">Open to conversations about applied AI, full-stack development and building useful products.</text><text x="600" y="142" text-anchor="middle" class="mono" font-size="18" fill="{BLUE}">arihantjain7106@gmail.com · github.com/arihant2207</text>'
    write('footer.svg', W, H, 'Thanks for visiting. Open to conversations about applied AI and full-stack development. arihantjain7106@gmail.com', CARD + BLUR, CARD_CSS, card(W, H, (200, 20), body))
# Project cards use compact, purpose-built vector UI previews instead of another developer's screenshots.
PROJECTS = [
    dict(file='geovision', accent=CYAN, kicker='01 · AI · GEOSPATIAL ANALYTICS', name='GeoVision',
         url='github.com/arihant2207/GeoVision', kind='map',
         desc=['AI-powered geospatial analytics for site selection,', 'location scoring and business recommendations.'],
         points=['Scores sites using density, access and footfall', 'Finds geographic hotspots with DBSCAN', 'Explains results with a Groq-powered LLM'],
         stack=['Python', 'FastAPI', 'Scikit-learn', 'NumPy', 'DBSCAN']),
    dict(file='resumeboost', accent=PURPLE, kicker='02 · GENERATIVE AI · CAREER TECH', name='ResumeBoost',
         url='resumeboost-tau.vercel.app', kind='resume',
         desc=['AI resume optimization platform for job-specific', 'analysis, ATS keywords and tailored resumes.'],
         points=['Parses PDF and DOCX into structured data', 'Finds matched skills and missing ATS keywords', 'Generates tailored resumes with validated output'],
         stack=['Next.js', 'TypeScript', 'FastAPI', 'Gemini API', 'Supabase']),
    dict(file='miniledger', accent=GREEN, kicker='03 · MOBILE · FINTECH', name='MiniLedger',
         url='github.com/arihant2207/miniledger', kind='ledger',
         desc=['Personal lending tracker for loan records,', 'repayments, due dates and financial summaries.'],
         points=['OTP authentication and JWT sessions', 'User-level data isolation and safe SQL queries', '17 integration tests with Jest and Supertest'],
         stack=['React Native', 'Expo', 'Node.js', 'PostgreSQL', 'Jest']),
]


def browser(x, y, w, url, kind):
    h = w * 10 / 16
    shell = (f'<rect x="{x}" y="{y}" width="{w}" height="{h + 34}" rx="12" fill="{BG2}" stroke="{BORDER}" stroke-width="1.5"/>'
             + ''.join(f'<circle cx="{x + 20 + i * 18}" cy="{y + 17}" r="5.5" fill="{c}"/>' for i, c in enumerate((RED, YELLOW, GREEN)))
             + f'<rect x="{x + w / 2 - 150}" y="{y + 7}" width="300" height="20" rx="10" fill="{SURFACE}"/>'
             + f'<text x="{x + w / 2}" y="{y + 21}" text-anchor="middle" class="mono" font-size="13" fill="{COMMENT}">{escape(url)}</text>'
             + f'<rect x="{x + 1}" y="{y + 34}" width="{w - 2}" height="{h - 1}" fill="#101722"/>')
    ix, iy = x + 18, y + 52
    if kind == 'map':
        parts = [f'<text x="{ix}" y="{iy + 12}" font-size="15" fill="{FG}" font-weight="700">SITE READINESS OVERVIEW</text>',
                 f'<rect x="{ix}" y="{iy + 26}" width="330" height="245" rx="8" fill="#172a35"/>']
        for n in range(6):
            parts.append(f'<path d="M{ix + 10} {iy + 55 + n*32} H{ix + 320}" stroke="#31505a"/>')
        parts += [f'<path d="M{ix + 28} {iy + 190} L{ix + 110} {iy + 78} L{ix + 180} {iy + 150} L{ix + 270} {iy + 60} L{ix + 305} {iy + 210}" fill="none" stroke="#42b7a5" stroke-width="5"/>',
                  f'<circle cx="{ix + 110}" cy="{iy + 78}" r="9" fill="#7aa2f7"/><circle cx="{ix + 180}" cy="{iy + 150}" r="9" fill="#e0af68"/><circle cx="{ix + 270}" cy="{iy + 60}" r="9" fill="#9ece6a"/>',
                  f'<rect x="{ix + 344}" y="{iy + 26}" width="174" height="245" rx="8" fill="#18212d"/>',
                  f'<text x="{ix + 360}" y="{iy + 55}" font-size="13" fill="{COMMENT}">LOCATION SCORE</text>',
                  f'<text x="{ix + 360}" y="{iy + 104}" font-size="42" font-weight="700" fill="#9ece6a">SITE</text>',
                  f'<text x="{ix + 360}" y="{iy + 132}" font-size="12" fill="{COMMENT}">SUITABILITY ANALYSIS</text>']
        for n, label in enumerate(['Population density', 'Accessibility', 'Competitor count', 'Estimated footfall']):
            yy = iy + 165 + n*24
            parts += [f'<text x="{ix + 360}" y="{yy}" font-size="10" fill="{COMMENT}">{label}</text>',
                      f'<rect x="{ix + 360}" y="{yy + 6}" width="130" height="5" rx="2" fill="#344252"/>',
                      f'<rect x="{ix + 360}" y="{yy + 6}" width="{[100,88,64,112][n]}" height="5" rx="2" fill="#42b7a5"/>']
    elif kind == 'resume':
        parts = [f'<text x="{ix}" y="{iy + 12}" font-size="15" fill="{FG}" font-weight="700">RESUME ANALYSIS</text>',
                 f'<rect x="{ix}" y="{iy + 26}" width="230" height="245" rx="8" fill="#f3f4f6"/>',
                 f'<rect x="{ix + 18}" y="{iy + 48}" width="95" height="9" rx="3" fill="#29364a"/>',
                 f'<rect x="{ix + 18}" y="{iy + 68}" width="175" height="5" rx="2" fill="#a8b1bf"/>']
        for n in range(5):
            yy = iy + 98 + n*28
            parts += [f'<rect x="{ix + 18}" y="{yy}" width="{150 + (n%2)*25}" height="5" rx="2" fill="#c1c8d2"/>',
                      f'<rect x="{ix + 18}" y="{yy + 9}" width="{120 + (n%3)*20}" height="5" rx="2" fill="#d0d5dd"/>']
        parts += [f'<rect x="{ix + 250}" y="{iy + 26}" width="268" height="245" rx="8" fill="#18212d"/>',
                  f'<text x="{ix + 270}" y="{iy + 56}" font-size="13" fill="{COMMENT}">JOB DESCRIPTION MATCH</text>',
                  f'<text x="{ix + 270}" y="{iy + 112}" font-size="28" font-weight="700" fill="#9ece6a">SKILL MATCH</text>',
                  f'<rect x="{ix + 270}" y="{iy + 132}" width="220" height="9" rx="4" fill="#344252"/>',
                  f'<rect x="{ix + 270}" y="{iy + 132}" width="170" height="9" rx="4" fill="#9ece6a"/>',
                  f'<text x="{ix + 270}" y="{iy + 174}" font-size="12" fill="{FG}">Matched skills</text>',
                  f'<text x="{ix + 270}" y="{iy + 202}" font-size="12" fill="{FG}">Missing ATS keywords</text>',
                  f'<text x="{ix + 270}" y="{iy + 230}" font-size="12" fill="{FG}">Improvement suggestions</text>']
    else:
        parts = [f'<text x="{ix}" y="{iy + 12}" font-size="15" fill="{FG}" font-weight="700">MINILEDGER · OVERVIEW</text>']
        for n, label in enumerate(['LOAN RECORDS', 'REPAYMENTS', 'DUE DATES']):
            xx = ix + n*174
            parts += [f'<rect x="{xx}" y="{iy + 28}" width="160" height="72" rx="8" fill="#18212d" stroke="#2d3b4c"/>',
                      f'<text x="{xx + 14}" y="{iy + 58}" font-size="11" fill="{COMMENT}">{label}</text>',
                      f'<text x="{xx + 14}" y="{iy + 83}" font-size="15" font-weight="700" fill="{FG}">TRACKED</text>']
        parts += [f'<rect x="{ix}" y="{iy + 116}" width="508" height="155" rx="8" fill="#18212d"/>',
                  f'<text x="{ix + 16}" y="{iy + 140}" font-size="12" fill="{COMMENT}">RECENT LENDING ACTIVITY</text>']
        for n, label in enumerate(['Borrower record', 'Repayment update', 'Upcoming due date']):
            yy = iy + 170 + n*31
            parts += [f'<text x="{ix + 16}" y="{yy}" font-size="12" fill="{FG}">{label}</text>',
                      f'<text x="{ix + 390}" y="{yy}" font-size="11" fill="{GREEN if n == 1 else YELLOW}">{["ACTIVE","RECORDED","DUE"][n]}</text>',
                      f'<line x1="{ix + 14}" y1="{yy + 9}" x2="{ix + 490}" y2="{yy + 9}" stroke="#2d3b4c"/>']
    return shell + ''.join(parts)


def project_card(p):
    W, H = 1200, 480
    a = p['accent']
    body = [f'<text x="56" y="92" class="mono" font-size="15" letter-spacing="3" fill="{a}">{escape(p["kicker"])}</text>',
            f'<text x="56" y="146" font-size="44" font-weight="700" fill="{FG}">{escape(p["name"])}</text>']
    body += [f'<text x="56" y="{190 + i * 30}" font-size="21" fill="{COMMENT}">{escape(line)}</text>' for i, line in enumerate(p['desc'])]
    for i, point in enumerate(p['points']):
        yy = 284 + i * 36
        body.append(f'<circle cx="62" cy="{yy - 7}" r="4.5" fill="{a}"/><text x="80" y="{yy}" font-size="19" fill="{FG}">{escape(point)}</text>')
    xx, yy = 56, 392
    for name in p['stack']:
        ww = len(name) * 9.4 + 32
        if xx + ww > 560:
            xx, yy = 56, yy + 42
        body.append(f'<rect x="{xx}" y="{yy}" width="{ww:.0f}" height="34" rx="17" fill="{a}" fill-opacity=".1" stroke="{a}" stroke-opacity=".45"/><text x="{xx + ww / 2:.0f}" y="{yy + 23}" text-anchor="middle" font-size="16" fill="{FG}">{escape(name)}</text>')
        xx += ww + 8
    body.append(browser(588, 44, 572, p['url'], p['kind']))
    label = f'{p["name"]}: {" ".join(p["desc"])} ' + '; '.join(p['points']) + '. Built with ' + ', '.join(p['stack']) + '. Illustrative interface preview.'
    write(f'project-{p["file"]}.svg', W, H, label, CARD + BLUR, CARD_CSS, card(W, H, (990, 240), ''.join(body), tint=a))


def projects():
    for p in PROJECTS:
        project_card(p)

def graphql(token, query, variables):
    req = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': query, 'variables': variables}).encode(),
                                 {'Authorization': f'bearer {token}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if 'errors' in data:
        raise SystemExit(f'GitHub API error: {data["errors"]}')
    return data['data']['user']


def fetch_stats(login, token):
    user = graphql(token, STATS_QUERY, {'login': login})
    now = datetime.now(timezone.utc)
    today, days = now.date().isoformat(), {}
    # The API serves at most one year of calendar per query, so fetch each calendar year since the account was created.
    for year in range(int(user['createdAt'][:4]), now.year + 1):
        to = min(f'{year}-12-31T23:59:59Z', now.strftime('%Y-%m-%dT%H:%M:%SZ'))
        cal = graphql(token, CALENDAR_QUERY, {'login': login, 'from': f'{year}-01-01T00:00:00Z', 'to': to})
        for week in cal['contributionsCollection']['contributionCalendar']['weeks']:
            days.update((d['date'], d['contributionCount']) for d in week['contributionDays'] if d['date'] <= today)
    user['days'] = sorted(days.items())
    return user


def streaks(days):
    """Total contributions, and the current and longest streaks as (days, first date, last date), from [(iso date, count)]
    sorted by date with no gaps. A last day (today) with no contributions yet does not break the current streak.

    >>> streaks([('2026-01-01', 2), ('2026-01-02', 1), ('2026-01-03', 0), ('2026-01-04', 3), ('2026-01-05', 0)])
    (6, (1, '2026-01-04', '2026-01-04'), (2, '2026-01-01', '2026-01-02'))
    >>> streaks([('2026-01-01', 1), ('2026-01-02', 0), ('2026-01-03', 0)])
    (1, (0, None, None), (1, '2026-01-01', '2026-01-01'))
    """
    longest, run = (0, None, None), (0, None, None)
    for date, count in days:
        run = (run[0] + 1, run[1] or date, date) if count else (0, None, None)
        longest = max(longest, run, key=lambda s: s[0])
    end = len(days) - 1 - (bool(days) and days[-1][1] == 0)
    start = end
    while start >= 0 and days[start][1]:
        start -= 1
    current = (end - start, days[start + 1][0], days[end][0]) if end > start else (0, None, None)
    return sum(c for _, c in days), current, longest


def day(iso):
    d = date.fromisoformat(iso)
    return f'{d:%b} {d.day}' + ('' if d.year == datetime.now(timezone.utc).year else f', {d.year}')


def span(streak):
    return day(streak[1]) if streak[1] == streak[2] else f'{day(streak[1])} – {day(streak[2])}'


def github_stats(user):
    W, H = 860, 334
    total_all, current, longest = streaks(user['days'])
    first = next((d for d, c in user['days'] if c), None)
    tiles = [(f'{total_all:,}', 'Total contributions', f'{day(first)} – Present' if first else ''),
             (current[0], 'Current streak', span(current) if current[0] else 'No streak right now'),
             (longest[0], 'Longest streak', span(longest) if longest[0] else '')]
    repos = user['repositories']
    langs = {}
    for repo in repos['nodes']:
        for e in repo['languages']['edges']:
            name, color = e['node']['name'], e['node']['color'] or COMMENT
            size, _ = langs.get(name, (0, color))
            langs[name] = (size + e['size'], color)
    total = sum(size for size, _ in langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1][0])[:6]
    cc = user['contributionsCollection']
    rows = [('Contributions (last year)', cc['contributionCalendar']['totalContributions']),
            ('Commits (last year)', cc['totalCommitContributions']),
            ('Merged pull requests', user['pullRequests']['totalCount']),
            ('Public repositories', repos['totalCount'])]
    body = [f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="{BG}" stroke="{BORDER}" stroke-width="1.5"/>']
    for i, (value, name, dates) in enumerate(tiles):
        cx = W * (2 * i + 1) // 6
        body.append(f'<text x="{cx}" y="64" text-anchor="middle" class="big">{value}</text>'
                    f'<text x="{cx}" y="90" text-anchor="middle" class="t{" cur" if i == 1 else ""}">{name}</text>'
                    f'<text x="{cx}" y="112" text-anchor="middle" class="p">{dates}</text>')
    body += [f'<line x1="{W // 3}" y1="34" x2="{W // 3}" y2="106" stroke="{BORDER}"/><line x1="{2 * W // 3}" y1="34" x2="{2 * W // 3}" y2="106" stroke="{BORDER}"/>',
             f'<line x1="32" y1="138" x2="{W - 32}" y2="138" stroke="{BORDER}"/>',
             # The activity and languages panel keeps its own coordinates, moved down below the streak strip.
             '<g transform="translate(0 124)">',
             f'<text x="32" y="42" class="h">GitHub activity</text><text x="452" y="42" class="h">Top languages</text>',
             f'<line x1="420" y1="28" x2="420" y2="182" stroke="{BORDER}"/>']
    for i, (label, value) in enumerate(rows):
        y = 84 + i * 32
        body.append(f'<text x="32" y="{y}" class="k">{label}</text><text x="388" y="{y}" text-anchor="end" class="v">{value:,}</text>')
    x = 452.0
    body.append(f'<clipPath id="bar"><rect x="452" y="62" width="376" height="10" rx="5"/></clipPath><g clip-path="url(#bar)">')
    for name, (size, color) in top:
        w = 376 * size / total
        body.append(f'<rect x="{x:.1f}" y="62" width="{w + 0.5:.1f}" height="10" fill="{color}"/>')
        x += w
    body.append(f'<rect x="{x:.1f}" y="62" width="{828 - x:.1f}" height="10" fill="{SURFACE}"/></g>')
    for i, (name, (size, color)) in enumerate(top):
        lx, ly = 452 + (i % 2) * 200, 106 + (i // 2) * 30
        body.append(f'<circle cx="{lx + 5}" cy="{ly - 5}" r="5" fill="{color}"/>'
                    f'<text x="{lx + 18}" y="{ly}" class="k">{escape(name)}<tspan class="p" dx="6">{100 * size / total:.1f}%</tspan></text>')
    css = f'''
.h {{ font-size: 18px; font-weight: 600; fill: {FG}; }}
.k {{ font-size: 15px; fill: {COMMENT}; }}
.v {{ font-size: 17px; font-weight: 600; fill: {FG}; font-variant-numeric: tabular-nums; }}
.p {{ font-size: 14px; fill: {MUTED}; font-variant-numeric: tabular-nums; }}
.big {{ font-size: 34px; font-weight: 700; fill: {FG}; font-variant-numeric: tabular-nums; }}
.t {{ font-size: 15px; font-weight: 600; fill: {COMMENT}; }}
.cur {{ fill: {BLUE}; }}
'''
    label = (f'GitHub activity: {total_all:,} total contributions, current streak {current[0]} day{"s" * (current[0] != 1)}, longest streak {longest[0]} days, '
             + ', '.join(f'{k} {v}' for k, v in rows) + '. Top languages: ' + ', '.join(n for n, _ in top))
    write('github-stats.svg', W, H, label, '', css, ''.join(body) + '</g>')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--github-stats']:
        OUT = Path(sys.argv[2])
        OUT.mkdir(parents=True, exist_ok=True)
        github_stats(fetch_stats(os.environ.get('GITHUB_REPOSITORY_OWNER', 'arihant2207'), os.environ['GITHUB_TOKEN']))
    else:
        for build in (hero, terminal, stats, projects, footer):
            build()
    print('wrote', ', '.join(sorted(p.name for p in OUT.glob('*.svg'))))
