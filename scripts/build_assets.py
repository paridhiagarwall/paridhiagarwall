"""Build the profile's SVG graphics (dark and light).

Usage: python build_assets.py <BricolageGrotesque[opsz,wdth,wght].ttf> <InstrumentSans[wdth,wght].ttf>
Needs fonttools and brotli. Fonts are OFL; a subset is embedded in each SVG so it renders the same everywhere.
"""
import base64, io, sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools import subset

OUT = Path(__file__).resolve().parent.parent / 'assets'

THEMES = {
    'dark':  dict(bg='#0f1522', panel='#172033', ink='#eef1f8', soft='#aab4c9', line='#2c3852', accent='#93a8ff', ember='#ffb069', dot='#7c97ff'),
    'light': dict(bg='#f4f6fb', panel='#ffffff', ink='#141c30', soft='#4a5470', line='#d3d9e6', accent='#2a3fbf', ember='#a84a08', dot='#3650c8'),
}

def instance(path, **axes):
    f = TTFont(path)
    return instantiateVariableFont(f, axes)

DISPLAY = instance(sys.argv[1], wght=720, wdth=82, opsz=96)
TEXT = instance(sys.argv[2], wght=440, wdth=100)
TEXT_BOLD = instance(sys.argv[2], wght=620, wdth=100)

def width(font, text, size):
    cmap, hmtx, upm = font.getBestCmap(), font['hmtx'], font['head'].unitsPerEm
    return sum(hmtx[cmap[ord(c)]][0] for c in text if ord(c) in cmap) * size / upm

def embed(font, family, chars):
    buf = io.BytesIO()
    font.save(buf)
    f = TTFont(io.BytesIO(buf.getvalue()))
    opts = subset.Options(); opts.flavor = 'woff2'; opts.layout_features = ['kern', 'liga']
    s = subset.Subsetter(opts); s.populate(text=''.join(sorted(set(chars)))); s.subset(f)
    out = io.BytesIO(); f.flavor = 'woff2'; f.save(out)
    data = base64.b64encode(out.getvalue()).decode()
    return f"@font-face{{font-family:'{family}';src:url(data:font/woff2;base64,{data}) format('woff2')}}"

def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

class Doc:
    """Collects text per font so each SVG embeds only the glyphs it uses."""
    def __init__(self, w, h, title):
        self.w, self.h, self.title, self.parts, self.used = w, h, title, [], {'D': '', 'T': '', 'B': ''}
    def text(self, x, y, s, font='T', size=16, fill='ink', anchor='start', cls='', extra=''):
        self.used[font] += s
        fam = {'D': 'pd', 'T': 'pt', 'B': 'pb'}[font]
        c = f' class="{cls}"' if cls else ''
        self.parts.append(f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" fill="var(--{fill})" text-anchor="{anchor}"{c}{extra}>{esc(s)}</text>')
    def raw(self, s):
        self.parts.append(s)
    def render(self, theme, css=''):
        t = THEMES[theme]
        fonts = ''.join(embed(f, n, self.used[k]) for k, f, n in [('D', DISPLAY, 'pd'), ('T', TEXT, 'pt'), ('B', TEXT_BOLD, 'pb')] if self.used[k])
        vars_ = ';'.join(f'--{k}:{v}' for k, v in t.items())
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="t">'
                f'<title id="t">{esc(self.title)}</title><style>{fonts}svg{{{vars_}}}{css}'
                '@media (prefers-reduced-motion: reduce){*{animation:none!important}.cycle{opacity:0}.cycle.c0{opacity:1}}</style>'
                + ''.join(self.parts) + '</svg>')

def save(name, doc, css=''):
    for theme in THEMES:
        (OUT / f'{name}-{theme}.svg').write_text(doc.render(theme, css))

# ---------- Header ----------
def header():
    W, H = 1200, 340
    d = Doc(W, H, 'Paridhi Agarwal, AI product manager who builds products end to end')
    d.raw(f'<rect width="{W}" height="{H}" rx="24" fill="var(--bg)"/>')
    # Orbiting product ecosystem: a dotted core with three tilted orbits.
    cx, cy = 930, 170
    dots = []
    import math
    n = 220
    for i in range(n):
        k = (i + .5) / n; phi = math.acos(1 - 2 * k); th = i * 2.39996
        x, y, z = math.sin(phi) * math.cos(th), math.cos(phi), math.sin(phi) * math.sin(th)
        if z < -0.15: continue
        r = 1.1 + 1.4 * (z + 1) / 2
        op = .25 + .75 * (z + 1) / 2
        dots.append(f'<circle cx="{cx + x * 92:.1f}" cy="{cy + y * 92:.1f}" r="{r:.2f}" fill="var(--dot)" opacity="{op:.2f}"/>')
    d.raw('<g class="core">' + ''.join(dots) + '</g>')
    for i, (rx, ry, rot, dur, col) in enumerate([(200, 62, -18, 14, 'accent'), (160, 44, 24, 10, 'ember'), (232, 88, 6, 20, 'accent')]):
        path = f'M {cx - rx} {cy} a {rx} {ry} 0 1 0 {2 * rx} 0 a {rx} {ry} 0 1 0 {-2 * rx} 0'
        d.raw(f'<g transform="rotate({rot} {cx} {cy})">'
              f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="var(--soft)" stroke-opacity=".45" stroke-width="1.2" stroke-dasharray="2 6"/>'
              f'<circle r="5" fill="var(--{col})"><animateMotion dur="{dur}s" repeatCount="indefinite" path="{path}"/></circle>'
              f'<circle r="3" fill="var(--{col})" opacity=".5"><animateMotion dur="{dur}s" begin="-{dur / 2}s" repeatCount="indefinite" path="{path}"/></circle></g>')
    d.text(64, 82, 'Product Manager at Geta AI Labs, Pune', 'T', 22, 'soft', cls='in d1')
    d.text(60, 176, 'Paridhi Agarwal', 'D', 92, 'ink', cls='in d2')
    lines = ['I take AI products from problem to production.', 'I built and shipped SignalPrompt on my own.', 'Agentic AI, voice AI and B2B SaaS.']
    for i, l in enumerate(lines):
        d.text(64, 246, l, 'B', 30, 'accent', cls=f'cycle c{i}')
    d.raw(f'<rect x="64" y="282" width="56" height="4" rx="2" fill="var(--ember)" class="in d3"/>')
    d.text(136, 290, 'MBA, Decision Science and Operations, University of Delhi', 'T', 18, 'soft', cls='in d3')
    css = ('.core{transform-origin:930px 170px;animation:spin 60s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}'
           '.in{opacity:0;animation:in .9s cubic-bezier(.2,.7,.2,1) forwards}.d1{animation-delay:.1s}.d2{animation-delay:.25s}.d3{animation-delay:.6s}'
           '@keyframes in{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}'
           '.cycle{opacity:0;animation:cyc 12s infinite}.c1{animation-delay:4s}.c2{animation-delay:8s}'
           '@keyframes cyc{0%{opacity:0;transform:translateY(12px)}4%,29%{opacity:1;transform:none}33%,100%{opacity:0;transform:translateY(-12px)}}')
    save('header', d, css)

# ---------- Impact strip ----------
def impact():
    W, H = 1200, 170
    items = [('4.5+', 'years in product', 'BFSI lending, voice AI, agentic AI'),
             ('36 to 62', 'NPS in 45 days', 'LiaPlus AI'),
             ('+18%', 'feature adoption', 'Geta AI Labs'),
             ('-45%', 'development rework', 'Synoriq')]
    d = Doc(W, H, 'Track record: ' + '; '.join(f'{a} {b} ({c})' for a, b, c in items))
    d.raw(f'<rect width="{W}" height="{H}" rx="24" fill="var(--panel)" stroke="var(--line)"/>')
    col = W / 4
    for i, (num, label, where) in enumerate(items):
        x = 40 + i * col
        if i: d.raw(f'<line x1="{i * col}" y1="34" x2="{i * col}" y2="{H - 34}" stroke="var(--line)"/>')
        d.raw(f'<g class="in" style="animation-delay:{.15 + i * .15:.2f}s">')
        d.text(x, 82, num.replace('-', '\u2212'), 'D', 50, 'ink')
        d.text(x, 114, label, 'B', 18, 'accent')
        d.text(x, 140, where, 'T', 15, 'soft')
        d.raw('</g>')
    save('impact', d, '.in{opacity:0;animation:in .8s cubic-bezier(.2,.7,.2,1) forwards}@keyframes in{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}')

# ---------- Project cards ----------
def motif(kind, x, y):
    s = []
    if kind == 'signal':  # scattered inputs folding into one line
        for i in range(5):
            s.append(f'<path d="M{x} {y + i * 14} C{x + 40} {y + i * 14} {x + 50} {y + 28} {x + 90} {y + 28}" fill="none" stroke="var(--tone)" stroke-width="2" opacity="{.35 + i * .13:.2f}"/>')
        s.append(f'<circle cx="{x + 94}" cy="{y + 28}" r="6" fill="var(--tone)"><animate attributeName="r" values="5;8;5" dur="2.4s" repeatCount="indefinite"/></circle>')
    elif kind == 'flow':  # order flow nodes
        pts = [(0, 0), (44, 0), (88, 0), (0, 44), (44, 44), (88, 44)]
        s.append(f'<path d="M{x + 10} {y + 8}H{x + 98}M{x + 10} {y + 52}H{x + 54}M{x + 98} {y + 8}V{y + 52}" stroke="var(--tone)" stroke-width="2" stroke-dasharray="4 4" fill="none"><animate attributeName="stroke-dashoffset" values="16;0" dur="1.2s" repeatCount="indefinite"/></path>')
        for px, py in pts:
            s.append(f'<rect x="{x + px}" y="{y + py}" width="20" height="16" rx="4" fill="var(--panel)" stroke="var(--tone)" stroke-width="2"/>')
    elif kind == 'page':  # a one-page resume
        s.append(f'<rect x="{x + 30}" y="{y - 6}" width="54" height="72" rx="5" fill="var(--panel)" stroke="var(--tone)" stroke-width="2"/>')
        for i, w in enumerate([34, 26, 38, 30, 36, 22]):
            s.append(f'<rect x="{x + 39}" y="{y + 4 + i * 9}" width="{w}" height="3" rx="1.5" fill="var(--tone)" opacity=".7"/>')
        s.append(f'<path d="M{x + 70} {y + 54}l6 6 12-14" fill="none" stroke="var(--tone)" stroke-width="3" stroke-linecap="round"/>')
    else:  # orbit
        s.append(f'<ellipse cx="{x + 60}" cy="{y + 28}" rx="48" ry="18" fill="none" stroke="var(--tone)" stroke-width="2" opacity=".6"/>')
        s.append(f'<circle cx="{x + 60}" cy="{y + 28}" r="12" fill="var(--tone)"/>')
        s.append(f'<circle r="4" fill="var(--tone)"><animateMotion dur="5s" repeatCount="indefinite" path="M{x + 12} {y + 28}a48 18 0 1 0 96 0a48 18 0 1 0 -96 0"/></circle>')
    return ''.join(s)

PROJECTS = [
    ('signalprompt', 'SignalPrompt', 'Live, with recurring billing', '#7c6cf0', 'signal',
     ['Turns voice notes, transcripts, screenshots and', 'rough ideas into a structured prompt for the', 'AI model you choose.'],
     ['Next.js', 'Supabase', 'Razorpay', 'Bring your own key']),
    ('circumuniverse', 'CircumUniverse', 'Being rebuilt for industrial sourcing', '#1aa39d', 'flow',
     ['B2B bulk ordering with GST checkout, a', 'quotation flow for custom needs, and an', 'in-app AI assistant.'],
     ['React', 'Express', 'PostgreSQL', 'AI assistant']),
    ('resume', 'ATS Resume Builder', 'Released Claude skill and plugin', '#d27a22', 'page',
     ['Answer one batch of questions and get a', 'checked, one-page, ATS-friendly resume PDF', 'for any role.'],
     ['Claude skill', 'Python', 'PDF']),
    ('portfolio', 'Portfolio', 'Live', '#c4527a', 'orbit',
     ['My work and story, with case studies, an', 'interactive globe and custom canvas', 'interactions.'],
     ['Next.js', 'TypeScript', 'GSAP']),
]

def card(pid, name, status, tone, kind, desc, chips):
    W, H = 580, 300
    d = Doc(W, H, f'{name}. {status}. ' + ' '.join(desc))
    d.raw(f'<g style="--tone:{tone}"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="20" fill="var(--panel)" stroke="var(--line)" stroke-width="1.5"/>')
    d.raw(f'<rect x="1" y="40" width="5" height="64" rx="2.5" fill="var(--tone)"/>')
    d.raw(motif(kind, W - 150, 42))
    d.text(36, 82, name, 'D', 40, 'ink')
    sw = width(TEXT_BOLD, status, 14) + 30
    d.raw(f'<rect x="36" y="102" width="{sw:.0f}" height="28" rx="14" fill="var(--tone)" fill-opacity=".16"/>'
          f'<circle cx="50" cy="116" r="4" fill="var(--tone)"/>')
    d.text(62, 121, status, 'B', 14, 'ink')
    for i, l in enumerate(desc):
        d.text(36, 172 + i * 27, l, 'T', 18, 'soft')
    x = 36
    for c in chips:
        cw = width(TEXT_BOLD, c, 14) + 24
        d.raw(f'<rect x="{x}" y="{H - 58}" width="{cw:.0f}" height="30" rx="8" fill="none" stroke="var(--line)" stroke-width="1.5"/>')
        d.text(x + cw / 2, H - 38, c, 'B', 14, 'ink', 'middle')
        x += cw + 8
    d.raw('</g>')
    save(f'project-{pid}', d)

header(); impact()
for p in PROJECTS: card(*p)
for f in sorted(OUT.glob('*.svg')): print(f.name, f.stat().st_size)
