#!/usr/bin/env python3
"""Build a static copy of the Sarvavijnanakosam web edition.

Usage:  python3 build.py PAGES_DIR INDEX_CSV OUT_DIR

PAGES_DIR  folder of <title>.txt files (MediaWiki wikitext backup)
INDEX_CSV  Sarvavijnanakosam.csv (volume,link,title,transliteration,english,wikidata)
OUT_DIR    output folder (deployable as-is, e.g. to /sarvavijnanakosam/)

All text (titles, article bodies, index) is normalised to Unicode NFC and
legacy ZWJ chillus are converted to atomic chillus using the same rules as
the NScience Online Chillu Converter (see static/assets/chillu.js).
"""
import csv, html, json, os, re, shutil, sys, unicodedata
from collections import defaultdict, OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- chillu
_CHILLU = [
    ('ണ്‍', 'ൺ'),  # ൺ
    ('ന്‍', 'ൻ'),  # ൻ
    ('ര്‍', 'ർ'),  # ർ
    ('ല്‍', 'ൽ'),  # ൽ
    ('ള്‍', 'ൾ'),  # ൾ
    ('ക്‍', 'ൿ'),  # ൿ
]


def atomic(text):
    """NFC + legacy nta fix + the six converter replacements."""
    text = unicodedata.normalize('NFC', text)
    text = text.replace('ന്‍റ', 'ന്റ')  # ന്‍റ -> ന്റ
    for old, new in _CHILLU:
        text = text.replace(old, new)
    return text


def key(text):
    """Loose matching key for titles."""
    t = atomic(text).replace('_', ' ')
    t = re.sub(r'[‌‍]', '', t)
    return re.sub(r'\s+', ' ', t).strip().lower()


MAL = re.compile(r'[ഀ-ൿ]')

# ---------------------------------------------------------------- slugs
_used = set()


def make_slug(translit, fallback):
    s = re.sub(r'[^a-z0-9]+', '-', (translit or '').lower()).strip('-')[:60] or fallback
    base, n = s, 2
    while s in _used:
        s = '%s-%d' % (base, n)
        n += 1
    _used.add(s)
    return s


# ---------------------------------------------------------------- wikitext
IMG_NS = re.compile(r'^\s*(image|file|ചിത്രം|പ്രമാണം)\s*:', re.I)
CAT_RE = re.compile(r'\[\[\s*category\s*:\s*([^\]|]+)(?:\|[^\]]*)?\]\]', re.I)
IMG_OPT = re.compile(r'^\s*(thumb|thumbnail|frame|frameless|border|left|right|center|centre|none|upright(=[\d.]+)?|'
                     r'\d*x?\d+\s*px|alt=.*|link=.*)\s*$', re.I)


def split_top(s, sep='|'):
    """Split on sep at bracket depth 0."""
    parts, depth, cur, i = [], 0, [], 0
    while i < len(s):
        if s.startswith('[[', i):
            depth += 1; cur.append('[['); i += 2; continue
        if s.startswith(']]', i) and depth:
            depth -= 1; cur.append(']]'); i += 2; continue
        if s[i] == sep and depth == 0:
            parts.append(''.join(cur)); cur = []; i += 1; continue
        cur.append(s[i]); i += 1
    parts.append(''.join(cur))
    return parts


def find_links(s):
    """Yield (start, end, inner) for each top-level [[...]]."""
    i, out = 0, []
    while True:
        a = s.find('[[', i)
        if a < 0:
            return out
        depth, j = 0, a
        while j < len(s):
            if s.startswith('[[', j):
                depth += 1; j += 2; continue
            if s.startswith(']]', j):
                depth -= 1; j += 2
                if depth == 0:
                    break
                continue
            j += 1
        if depth != 0:
            return out
        out.append((a, j, s[a + 2:j - 2]))
        i = j


class Renderer:
    def __init__(self, titles):
        self.titles = titles  # key -> slug (articles with content)

    def link_for(self, target):
        t = target.split('#')[0].strip()
        return self.titles.get(key(t)) if t else None

    # -- images -------------------------------------------------------
    def image_caption(self, inner):
        parts = split_top(inner)
        caps = [p for p in parts[1:] if p.strip() and not IMG_OPT.match(p)]
        return caps[-1].strip() if caps else ''

    def figure(self, caption):
        cap = self.inline(caption) if caption else 'ചിത്രം'
        return '<figure class="noimg">%s</figure>' % cap

    # -- inline -------------------------------------------------------
    def inline(self, s):
        # links first (on raw text, so captions can be rendered recursively)
        out, last = [], 0
        for a, b, inner in find_links(s):
            out.append(self._fmt(s[last:a]))
            last = b
            if IMG_NS.match(inner):
                cap = self.image_caption(inner)
                if cap:
                    out.append('<span class="noimg-inline">[ചിത്രം: %s]</span>' % self.inline(cap))
                continue
            parts = split_top(inner)
            target = parts[0]
            label = parts[-1] if len(parts) > 1 and parts[-1].strip() else target.lstrip(':')
            slug = self.link_for(target.lstrip(':'))
            lab = self._fmt(label)
            out.append('<a href="%s.html">%s</a>' % (slug, lab) if slug else lab)
        out.append(self._fmt(s[last:]))
        return ''.join(out)

    def _fmt(self, s):
        # remnants of broken source markup ("[[Image:" without a close, stray "]]")
        s = re.sub(r'\[\[\s*(image|file|ചിത്രം)\s*:', '', s, flags=re.I)
        s = s.replace('[[', '').replace(']]', '')
        s = html.escape(s, quote=False)
        s = re.sub(r'&lt;math&gt;(.*?)&lt;/math&gt;', lambda m: '<code class="math">%s</code>' % m.group(1), s, flags=re.S)
        s = re.sub(r'&lt;(/?)(sub|sup|u|b|i|s|small|big|table|tr|td|th|caption)\s*&gt;', r'<\1\2>', s, flags=re.I)
        s = re.sub(r'&lt;br\s*/?&gt;', '<br>', s, flags=re.I)
        s = re.sub(r'&lt;/?(nowiki|font[^&]*|span[^&]*|center|div[^&]*)&gt;', '', s, flags=re.I)
        s = re.sub(r'\[(https?://[^\s\]]+)\s+([^\]]+)\]', r'<a href="\1" rel="nofollow noopener">\2</a>', s)
        s = re.sub(r'\[(https?://[^\s\]]+)\]', r'<a href="\1" rel="nofollow noopener">\1</a>', s)
        s = re.sub(r"'''''(.+?)'''''", r'<b><i>\1</i></b>', s)
        s = re.sub(r"'''(.+?)'''", r'<b>\1</b>', s)
        s = re.sub(r"''(.+?)''", r'<i>\1</i>', s)
        return s

    # -- see-also ("നോ: X; Y") ----------------------------------------
    SEE = re.compile(r"^((?:'')?നോ(?:'')?\s*[.:]\s*(?:'')?\s*)(.+)$")

    def autolink_see(self, line):
        m = self.SEE.match(line)
        if not m or '[[' in line:
            return line
        parts = re.split(r'(\s*;\s*)', m.group(2))
        out = []
        for p in parts:
            if p.strip() and not p.strip().startswith(';') and self.link_for(p.strip().rstrip('.')):
                out.append('[[%s]]' % p.strip().rstrip('.'))
            else:
                out.append(p)
        return m.group(1) + ''.join(out)

    # -- blocks -------------------------------------------------------
    def render(self, text, title):
        text = atomic(text).replace('\r', '')
        cats = []
        for c in CAT_RE.findall(text):
            c = c.strip()
            if c and c not in cats:
                cats.append(c)
        text = CAT_RE.sub('', text)
        # <nowiki> blocks hold quoted verse: keep line breaks, no wiki parsing
        verses = []

        def verse(m):
            ls = [l.strip() for l in m.group(1).split('\n')]
            while ls and not ls[0]:
                ls.pop(0)
            while ls and not ls[-1]:
                ls.pop()
            if not ls:
                return '\n'
            body = '<br>\n'.join(html.escape(l, quote=False) for l in ls)
            body = body.replace('""', '“').replace("''", '”')
            verses.append('<blockquote class="verse">%s</blockquote>' % body)
            return '\n\n\x00V%d\x00\n\n' % (len(verses) - 1)
        text = re.sub(r'<nowiki>(.*?)</nowiki>', verse, text, flags=re.S | re.I)
        text = re.sub(r'</?nowiki>', '', text, flags=re.I)

        # galleries -> one figure line per image
        def gal(m):
            lines = []
            for ln in m.group(1).split('\n'):
                ln = ln.strip()
                if not ln:
                    continue
                if not IMG_NS.match(ln):
                    ln = 'Image:' + ln
                lines.append('[[%s]]' % ln)
            return '\n' + '\n'.join(lines) + '\n'
        text = re.sub(r'<gallery[^>]*>(.*?)</gallery>', gal, text, flags=re.S | re.I)

        lines = [ln.strip() for ln in text.split('\n')]
        tkey = key(title)
        html_out, para, subtitle = [], [], None
        started = False  # body text seen
        list_tag = None

        def flush():
            nonlocal para
            if para:
                html_out.append('<p>%s</p>' % self.inline(' '.join(para)).replace("''", ''))
                para = []

        def close_list():
            nonlocal list_tag
            if list_tag:
                html_out.append('</%s>' % list_tag)
                list_tag = None

        for ln in lines:
            vm = re.match(r'^\x00V(\d+)\x00$', ln)
            if vm:
                flush(); close_list()
                html_out.append(verses[int(vm.group(1))])
                started = True
                continue
            if re.match(r'^#\s*(redirect|തിരിച്ചുവിടുക)', ln, re.I):
                links = find_links(ln)
                if links:
                    flush(); close_list()
                    html_out.append('<p>ഈ ലേഖനം ഇവിടെയാണ്: %s</p>' % self.inline('[[%s]]' % links[0][2]))
                continue
            m = re.match(r'^(=+)\s*(.*?)\s*\1$', ln)
            if m:
                flush(); close_list()
                h = m.group(2).strip()
                if not started and key(re.sub(r"'''?", '', h)) == tkey:
                    continue
                if not started and subtitle is None and h and not MAL.search(h):
                    subtitle = h
                    continue
                if not h:
                    continue
                lvl = 'h2' if len(m.group(1)) <= 2 else 'h3'
                html_out.append('<%s>%s</%s>' % (lvl, self.inline(h), lvl))
                started = True
                continue
            if not ln:
                flush(); close_list()
                continue
            # a line holding only images -> figures
            links = find_links(ln)
            rest = ln
            for a, b, _ in reversed(links):
                rest = rest[:a] + rest[b:]
            if links and all(IMG_NS.match(x[2]) for x in links) and not rest.strip(' ‍‌'):
                flush(); close_list()
                for a, b, inner in links:
                    html_out.append(self.figure(self.image_caption(inner)))
                continue
            lm = re.match(r'^([*#]+)\s*(.*)$', ln)
            if lm and lm.group(2):
                flush()
                tag = 'ul' if lm.group(1)[0] == '*' else 'ol'
                if list_tag != tag:
                    close_list()
                    html_out.append('<%s>' % tag)
                    list_tag = tag
                html_out.append('<li>%s</li>' % self.inline(lm.group(2)))
                started = True
                continue
            close_list()
            if ln.startswith(';'):
                flush()
                term, _, rest = ln[1:].partition(':')
                html_out.append('<p><b>%s</b>%s</p>' % (self.inline(term.strip()),
                                                        (' — ' + self.inline(rest.strip())) if rest.strip() else ''))
                started = True
                continue
            if ln.startswith(':') and not ln.startswith('::'):
                flush()
                html_out.append('<p class="indent">%s</p>' % self.inline(self.autolink_see(ln.lstrip(':').strip())))
                started = True
                continue
            para.append(self.autolink_see(ln))
            started = True
        flush(); close_list()
        body = '\n'.join(html_out)
        has_text = bool(re.sub(r'<[^>]+>', '', body).strip())
        return body, subtitle, cats, has_text


# ---------------------------------------------------------------- templates
SEARCH_SVG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
              'stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.8-3.8"/></svg>')

FOOT = '''<footer><div class="wrap">
<p>കേരള സർക്കാർ സാംസ്കാരികവകുപ്പിനു കീഴിലെ <b>സ്റ്റേറ്റ് ഇൻസ്റ്റിറ്റ്യൂട്ട് ഓഫ് എൻസൈക്ലോപീഡിക് പബ്ലിക്കേഷൻസ്</b> പ്രസിദ്ധീകരിക്കുന്ന സർവ്വവിജ്ഞാനകോശത്തിന്റെ വെബ് പതിപ്പിൽ (web-edition.sarvavijnanakosam.gov.in) നിന്ന് 2024 ഏപ്രിൽ 9-ന് ശേഖരിച്ച ഉള്ളടക്കം. ഉള്ളടക്കം <a href="https://www.gnu.org/licenses/fdl-1.3.html">GNU FDL</a> അനുമതിപത്രപ്രകാരം. ചിത്രങ്ങൾ ബാക്കപ്പിൽ ഉൾപ്പെട്ടിട്ടില്ല.</p>
<p>An <a href="https://opendatakerala.org">OpenDataKerala</a> Initiative<br>
Idea Concept – Manoj Karingamadathil<br>
Code and Design – Akshay S Dinesh<br>
Data Source – <a href="https://gitlab.com/smc/corpus/-/tree/master/text/sarvavijnanakosam?ref_type=heads">SMC Corpus</a><br>
Font – <a href="https://smc.org.in/fonts/manjari">Manjari</a> by Swathanthra Malayalam Computing</p>
<p><a href="%(root)sindex.html">തിരയുക</a> · <a href="%(root)sv/index.html">വാല്യങ്ങൾ</a> · <a href="%(root)sc/index.html">വിഭാഗങ്ങൾ</a></p>
</div></footer>'''


def head(title, root, desc=''):
    return '''<!DOCTYPE html>
<html lang="ml">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
<meta name="theme-color" content="#7d1d1d">
<link rel="preload" href="%sassets/fonts/Manjari-Regular.woff" as="font" type="font/woff" crossorigin>
<link rel="stylesheet" href="%sassets/style.css">
<link rel="icon" href="%sassets/favicon.png">
</head>
<body>''' % (html.escape(title), html.escape(desc), root, root, root)


def topbar(root, with_search=True):
    s = '''<header class="top"><div class="wrap">
<a class="brand" href="%sindex.html" aria-label="സർവ്വവിജ്ഞാനകോശം – ആമുഖം"><img src="%sassets/logo.png" alt="സർവ്വവിജ്ഞാനകോശം" width="150" height="34"></a>''' % (root, root)
    if with_search:
        s += '''
<form action="%sindex.html" method="get" role="search"><div class="sbox">
<input type="search" name="q" placeholder="തിരയുക…" aria-label="തിരയുക" enterkeyhint="search" autocomplete="off">
<button type="submit" aria-label="തിരയുക">%s</button></div></form>''' % (root, SEARCH_SVG)
    return s + '\n</div></header>'


def page(title, root, main, desc='', with_search=True):
    return (head(title, root, desc) + topbar(root, with_search) +
            '\n<main class="wrap">\n' + main + '\n</main>\n' + FOOT % {'root': root} + '\n</body>\n</html>\n')


# ---------------------------------------------------------------- build
def main(pages_dir, csv_path, out):
    rows = list(csv.DictReader(open(csv_path, encoding='utf-8')))
    for r in rows:
        r['title'] = atomic(r['title']).strip()
        r['english'] = (r.get('english') or '').strip()
    vols = sorted({r['volume'] for r in rows})

    # article files
    files = {}
    for f in os.listdir(pages_dir):
        if f.endswith('.txt'):
            files[key(f[:-4].strip('_'))] = os.path.join(pages_dir, f)

    # first CSV row per key decides slug / canonical title
    by_key = OrderedDict()
    for r in rows:
        by_key.setdefault(key(r['title']), []).append(r)
    for k in files:
        if k not in by_key:
            t = atomic(os.path.basename(files[k])[:-4].strip('_'))
            by_key[k] = [{'volume': '', 'title': t, 'transliteration': '', 'english': ''}]

    # pass 1: which keys have real text
    raw = {}
    for k, path in files.items():
        txt = open(path, encoding='utf-8', errors='replace').read()
        body = re.sub(r'^\s*=+.*?=+\s*$', '', txt, flags=re.M)
        body = CAT_RE.sub('', body)
        if body.strip():
            raw[k] = txt
    slugs = {}
    for i, (k, rs) in enumerate(by_key.items()):
        if k in raw:
            slugs[k] = make_slug(rs[0]['transliteration'], 'p%d' % i)

    if os.path.exists(out):
        shutil.rmtree(out)
    shutil.copytree(os.path.join(HERE, 'static'), out)
    os.makedirs(os.path.join(out, 'a'))
    os.makedirs(os.path.join(out, 'v'))
    os.makedirs(os.path.join(out, 'c'))
    os.makedirs(os.path.join(out, 'data'))

    R = Renderer(slugs)
    meta = {}  # key -> dict(title, subtitle, cats)
    rendered = {}
    for k in slugs:
        body, sub, cats, has_text = R.render(raw[k], by_key[k][0]['title'])
        rendered[k] = body
        meta[k] = {'sub': sub, 'cats': cats}

    # categories
    cat_members = defaultdict(list)
    for k, m in meta.items():
        for c in m['cats']:
            cat_members[c].append(k)
    cat_slug = {}
    for i, c in enumerate(sorted(cat_members, key=lambda c: (-len(cat_members[c]), c))):
        cat_slug[c] = 'k%d' % (i + 1)

    # volume ordering for prev/next
    vol_members = defaultdict(list)
    for r in rows:
        vol_members[r['volume']].append(r)

    def vol_label(v):
        return v.replace('വാല്യം - ', 'വാല്യം ')

    def vol_slug(v):
        return re.sub(r'\D', '', v) or 'x'

    # article pages
    for k, slug in slugs.items():
        rs = by_key[k]
        title = rs[0]['title']
        sub = rs[0]['english'] or meta[k]['sub']
        vol_html = ' '.join('<a class="chip" href="../v/%s.html">%s</a>' % (vol_slug(r['volume']), html.escape(vol_label(r['volume'])))
                            for r in rs if r['volume'])
        cats_html = ''
        if meta[k]['cats']:
            cats_html = '<nav class="cats" aria-label="വിഭാഗങ്ങൾ">' + ' '.join(
                '<a class="chip" href="../c/%s.html">%s</a>' % (cat_slug[c], html.escape(c)) for c in meta[k]['cats']) + '</nav>'
        # prev / next articles (with text) in the same volume
        pager = ''
        v = rs[0]['volume']
        if v:
            seq = [key(r['title']) for r in vol_members[v] if key(r['title']) in slugs]
            if k in seq:
                i = seq.index(k)
                prev = '<a href="%s.html">← %s</a>' % (slugs[seq[i - 1]], html.escape(by_key[seq[i - 1]][0]['title'])) if i > 0 else '<span></span>'
                nxt = '<a href="%s.html">%s →</a>' % (slugs[seq[i + 1]], html.escape(by_key[seq[i + 1]][0]['title'])) if i + 1 < len(seq) else '<span></span>'
                pager = '<nav class="pager">%s%s</nav>' % (prev, nxt)
        plain = re.sub(r'<[^>]+>', ' ', rendered[k])
        desc = re.sub(r'\s+', ' ', html.unescape(plain)).strip()[:160]
        main_html = '''<p class="crumbs"><a href="../index.html">സർവ്വവിജ്ഞാനകോശം</a> › %s</p>
<article>
<h1>%s</h1>%s
<div class="meta">%s</div>
<div class="body">
%s
</div>
%s
</article>
%s''' % (('<a href="../v/%s.html">%s</a>' % (vol_slug(rs[0]['volume']), html.escape(vol_label(rs[0]['volume'])))) if rs[0]['volume'] else 'ലേഖനം', html.escape(title),
         '\n<p class="subtitle" lang="en">%s</p>' % html.escape(sub) if sub else '',
         vol_html, rendered[k], cats_html, pager)
        with open(os.path.join(out, 'a', slug + '.html'), 'w', encoding='utf-8') as fh:
            fh.write(page('%s – സർവ്വവിജ്ഞാനകോശം' % title, '../', main_html, desc))

    # search index (every CSV row, plus backup-only titles)
    vidx = {v: i for i, v in enumerate(vols + [''])}
    recs = []
    for k, rs in by_key.items():
        for r in rs:
            en = r['english'] or (meta.get(k) or {}).get('sub') or ''
            recs.append([r['title'], r['transliteration'], vidx[r['volume']], slugs.get(k, ''), en])
    with open(os.path.join(out, 'data', 'index.json'), 'w', encoding='utf-8') as fh:
        json.dump({'v': vols + [''], 'r': recs}, fh, ensure_ascii=False, separators=(',', ':'))

    # volume pages
    vol_cards = []
    for v in vols:
        items = []
        n_ok = 0
        for r in vol_members[v]:
            k = key(r['title'])
            if k in slugs:
                n_ok += 1
                items.append('<li><a href="../a/%s.html">%s</a></li>' % (slugs[k], html.escape(r['title'])))
            else:
                items.append('<li class="na">%s</li>' % html.escape(r['title']))
        main_html = '''<p class="crumbs"><a href="../index.html">സർവ്വവിജ്ഞാനകോശം</a> › <a href="index.html">വാല്യങ്ങൾ</a></p>
<h1>%s</h1>
<p class="subtitle">%d ശീർഷകങ്ങൾ · %d ലേഖനങ്ങൾ ലഭ്യം</p>
<ol class="list">%s</ol>''' % (vol_label(v), len(vol_members[v]), n_ok, '\n'.join(items))
        with open(os.path.join(out, 'v', vol_slug(v) + '.html'), 'w', encoding='utf-8') as fh:
            fh.write(page('%s – സർവ്വവിജ്ഞാനകോശം' % vol_label(v), '../', main_html))
        vol_cards.append('<li><a href="%%(p)s%s.html">%s<small>%d ലേഖനങ്ങൾ</small></a></li>' %
                         (vol_slug(v), html.escape(vol_label(v)), n_ok))
    vgrid = '<ul class="grid">%s</ul>' % ''.join(vol_cards)
    with open(os.path.join(out, 'v', 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(page('വാല്യങ്ങൾ – സർവ്വവിജ്ഞാനകോശം', '../',
                      '<p class="crumbs"><a href="../index.html">സർവ്വവിജ്ഞാനകോശം</a></p><h1>വാല്യങ്ങൾ</h1>' + vgrid % {'p': ''}))

    # category pages
    cl = []
    for c, cs in cat_slug.items():
        members = sorted(cat_members[c], key=lambda k: by_key[k][0]['title'])
        items = ''.join('<li><a href="../a/%s.html">%s</a></li>' % (slugs[k], html.escape(by_key[k][0]['title'])) for k in members)
        with open(os.path.join(out, 'c', cs + '.html'), 'w', encoding='utf-8') as fh:
            fh.write(page('%s – വിഭാഗം – സർവ്വവിജ്ഞാനകോശം' % c, '../',
                          '<p class="crumbs"><a href="../index.html">സർവ്വവിജ്ഞാനകോശം</a> › <a href="index.html">വിഭാഗങ്ങൾ</a></p>'
                          '<h1>%s</h1><p class="subtitle">%d ലേഖനങ്ങൾ</p><ul class="list">%s</ul>' % (html.escape(c), len(members), items)))
        cl.append('<li><a href="%s.html">%s</a> (%d)</li>' % (cs, html.escape(c), len(members)))
    with open(os.path.join(out, 'c', 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(page('വിഭാഗങ്ങൾ – സർവ്വവിജ്ഞാനകോശം', '../',
                      '<p class="crumbs"><a href="../index.html">സർവ്വവിജ്ഞാനകോശം</a></p><h1>വിഭാഗങ്ങൾ</h1><ul class="list">%s</ul>' % ''.join(cl)))

    # home
    stats = (len(rows), len(slugs))
    home = '''<section class="hero">
<img class="banner" src="assets/banner.jpg" alt="കേരള സംസ്ഥാന സർവ്വവിജ്ഞാനകോശം ഇൻസ്റ്റിറ്റ്യൂട്ട് – The State Institute of Encyclopaedic Publications" width="574" height="80">
<h1>സർവ്വവിജ്ഞാനകോശം</h1>
<p>മലയാളത്തിലെ വിജ്ഞാനകോശം · %d ശീർഷകങ്ങൾ · %d ലേഖനങ്ങൾ<br>മലയാളത്തിലോ മംഗ്ലീഷിലോ ഇംഗ്ലീഷിലോ തിരയാം</p>
<form id="search-form" role="search"><div class="sbox">
<input type="search" id="q" name="q" placeholder="ലേഖനം തിരയുക…" aria-label="തിരയുക" enterkeyhint="search" autocomplete="off" autofocus>
<button type="submit" aria-label="തിരയുക">%s</button></div></form>
</section>
<p id="status" role="status" aria-live="polite"></p>
<div id="results"></div>
<div id="home-extra">
<div class="actions"><a class="btn" id="random" href="#">ഏതെങ്കിലും ഒരു ലേഖനം</a><a class="btn" href="c/index.html">വിഭാഗങ്ങൾ</a></div>
<h2 class="sec">വാല്യങ്ങൾ</h2>
%s
</div>
<script src="assets/chillu.js"></script>
<script src="assets/search.js"></script>''' % (stats[0], stats[1], SEARCH_SVG, vgrid % {'p': 'v/'})
    with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(page('സർവ്വവിജ്ഞാനകോശം Sarvavijnanakosam', '', home,
                      'കേരള സർക്കാർ സ്റ്റേറ്റ് ഇൻസ്റ്റിറ്റ്യൂട്ട് ഓഫ് എൻസൈക്ലോപീഡിക് പബ്ലിക്കേഷൻസ് പ്രസിദ്ധീകരിക്കുന്ന മലയാളത്തിലെ വിജ്ഞാനകോശം',
                      with_search=False))

    with open(os.path.join(out, '404.html'), 'w', encoding='utf-8') as fh:
        fh.write(page('കണ്ടെത്താനായില്ല – സർവ്വവിജ്ഞാനകോശം', '/sarvavijnanakosam/',
                      '<h1>താൾ കണ്ടെത്താനായില്ല</h1><p><a href="/sarvavijnanakosam/index.html">തിരയൽ താളിലേക്ക്</a></p>'))
    print('rows', len(rows), 'titles', len(by_key), 'articles', len(slugs), 'categories', len(cat_slug))


if __name__ == '__main__':
    main(*sys.argv[1:4])
