#!/usr/bin/env python3
"""Replace the baked-in preamble of legacy `article` documents with the legacy packages in tex/packages/legacy.
Usage: refactor.py <repo-root> <list-of-files.txt> [--dry]"""
import sys, re, os, collections
sys.path.insert(0, os.path.dirname(__file__))
from texparse import *
from gen_packages_cat import category   # shared classifier

root = os.path.abspath(sys.argv[1]); files = [l.rstrip('\n') for l in open(sys.argv[2]) if l.strip()]
dry = '--dry' in sys.argv
PK = os.path.join(root, 'tex/packages/legacy')

def n2(s): return re.sub(r'^\\let\\[A-Za-z@]+\\relax','',norm(s)).replace('\\RequirePackage', '\\usepackage')
def pkg_items(name):
    t = open(os.path.join(PK, name + '.sty'), encoding='utf8').read()
    t = t.split('\\ProvidesPackage', 1)[1]
    t = t[t.index('\n') + 1:]
    res = []
    for it in items(t):
        n = n2(it)
        if n and not n.startswith(('\\makeat',)): res.append((n, re.sub(r'^\s*\\let\\[A-Za-z@]+\\relax\s*','',it)))
    return res
PKGS = {p: pkg_items(p) for p in ['legacyDesign', 'legacyCode', 'legacyCodeJava', 'legacyCodePython',
                                   'legacyHyperref', 'legacyTheorems', 'legacyGothic', 'legacyMathShortcuts', 'legacyHebrewMacros']}
ms = open(os.path.join(root, 'tex/packages/mathShortcuts.sty'), encoding='utf8').read()
MS_ITEMS = {n2(i) for i in items(ms)}
MS_NAMES = set(re.findall(r'\\(?:newcommand|renewcommand|providecommand|DeclareMathOperator|let|def|DeclareRobustCommand)\*?\s*\{?\s*(\\[A-Za-z@]+)', ms))

ALWAYS_DROP = re.compile(r'^\\usepackage\{ifxetex,ifluatex,[^}]*\}$|^\\usepackage\{amsmath\}$|^\\newlength\\min@xx$|^\\makeat(letter|other)$|^\\usepackage\{unicode-math\}$')
BORING_COMMENT = re.compile(r'Packages Setup|Math packages|Design|Deisgn|Hebrew|Math shortcuts|~~~|shortcuts|combinatorics|^\s*%\s*$|^\s*%+\s*$|tikz|^\s*%\s*code\s*$', re.I)

DESIGN_PKGS = set('amssymb,amsmath,mathrsfs,amsthm,witharrows,mathtools,mathdots,centernot'.split(','))

def cover(items_n, pk):
    names = [n for n, _ in PKGS[pk]]
    return sum(1 for n in names if n in items_n) / max(1, len(names))

def convert(path):
    text = open(path, encoding='utf8').read()
    pre, body = split_doc(text)
    if re.search(r'^[^%\n]*tex/(packages|classes)/', pre, re.M):
        return None   # already uses the shared packages/classes: nothing to refactor
    its = items(pre)
    info = [(it, n2(it), category(it)) for it in its]
    present = {n for _, n, _ in info if n}
    poly = any('polyglossia' in strip_comment(it) for it in its)
    heb_items = [it for it, n, c in info if c == 'heb' and not (macroname(it) and macroname(it)[1] == '\\ttt')]
    hebtext = '\n'.join(strip_comment(h) for h in heb_items)
    has_heb = bool(re.search(r'babelprovide|polyglossia', hebtext))
    used = ['legacyDesign']
    hopts = []
    if has_heb:
        if poly: hebpkg = 'legacyHebrewPolyglossia'
        else:
            hebpkg = 'legacyHebrewBabel'
            if 'Alph=letters' not in hebtext: hopts.append('noalph')
            if re.search(r'\\babelfont\s*\{rm\}', hebtext): hopts.append('globalfont')
            m = re.search(r'Monaspace\s*(Xenon|Neon|Argon)', hebtext)
            if m: hopts.append('tt' + m.group(1).lower())
            if re.search(r'\\newcommand\s*\\en\s*\[1\]\s*\{\s*\\selectlanguage', hebtext): hopts.append('selectlang')
    # optional packages (applied by coverage)
    opt = []
    for p in ['legacyCode', 'legacyHyperref', 'legacyTheorems', 'legacyGothic']:
        if cover(present, p) >= 0.6: opt.append(p)
    if 'legacyCode' in opt:
        for p in ['legacyCodeJava', 'legacyCodePython']:
            names = [n for n, _ in PKGS[p] if n.startswith('\\lstdefinestyle')]
            if all(n in present for n in names): opt.append(p); break
    applied = ['legacyDesign', 'legacyMathShortcuts'] + opt + (['legacyHebrewMacros'] if has_heb else [])
    pkg_norms = set(); pkg_names = set(MS_NAMES) | {'\\en', '\\sen', '\\she', '\\del'}
    for p in applied:
        for n, it in PKGS[p]:
            pkg_norms.add(n)
            mn = macroname(it)
            if mn: pkg_names.add(mn[1])
    keep = []; docclass = None; kept_comments = []; passopts = {}; pre_items = []
    for it, n, c in info:
        if not n:
            if re.search(r'\\', it) or BORING_COMMENT.search(it) or not it.strip(): continue
            kept_comments.append(it); continue
        if c == 'doc' and n.startswith('\\documentclass'):
            if docclass is None: docclass = it
            continue
        me = re.match(r'^\\usepackage\{ifxetex,ifluatex,([^}]*)\}$', n)
        if me:   # old 'math packages' line: keep only packages legacyDesign does not already load
            extra = [x for x in me.group(1).split(',') if x not in DESIGN_PKGS and x != 'unicode-math']
            if extra: keep.append('\\usepackage{' + ','.join(extra) + '}')
            continue
        if n in pkg_norms or n in MS_ITEMS or ALWAYS_DROP.match(n): continue
        if has_heb and n == '\\usepackage[shortlabels]{enumitem}': continue
        if c == 'heb' and has_heb and not (macroname(it) and macroname(it)[1] == '\\ttt'): continue
        if n == '\\usepackage[uames]{color}': continue   # typo in the original, broke compilation
        if re.search(r'typearea', strip_comment(it)): pre_items.append(it.strip('\n')); continue   # must precede geometry
        if re.search(r'tex/packages/mathShortcuts', it): continue   # loaded explicitly below
        mg = re.match(r'\s*\\(?:usepackage|RequirePackage)\[([^\]]*)\]\{(geometry|parskip)\}', it)
        if mg:
            o = re.sub(r'\bA4\b', 'a4paper', mg.group(1)).strip()   # 'A4' was an invalid option
            if re.sub(r'\s+', '', o) not in ('margin=0.6in', 'skip=4pt,indent=0pt'):
                passopts[mg.group(2)] = o
            continue
        mn = macroname(it)
        if mn and mn[0] in ('newcommand', 'DeclareMathOperator', 'DeclareMathOperator*', 'providecommand') and mn[1] in pkg_names:
            it = f'\\let{mn[1]}\\relax ' + it.lstrip()
        if '@' in strip_comment(it): it = '\\makeatletter\n' + it.strip('\n') + '\n\\makeatother'
        keep.append(it.rstrip('\n'))
    rel = os.path.relpath(os.path.join(root, 'tex/packages'), os.path.dirname(os.path.abspath(path)))
    L = []
    L.append(docclass.strip() if docclass else '\\documentclass[]{article}')
    L.append('')
    L.append('% Legacy preamble: shared packages (see tex/packages/legacy)')
    L.extend(pre_items)
    if 'geometry' in passopts: L.append('\\def\\LegacyGeometryOptions{' + passopts['geometry'] + '}')
    if 'parskip' in passopts: L.append('\\def\\LegacyParskipOptions{' + passopts['parskip'] + '}')
    L.append(f'\\usepackage{{{rel}/legacy/legacyDesign}}')
    if has_heb:
        o = ('[' + ','.join(hopts) + ']') if hopts else ''
        L.append(f'\\usepackage{o}{{{rel}/legacy/{hebpkg}}}')
    L.append(f'\\usepackage{{{rel}/mathShortcuts}}')
    L.append(f'\\usepackage{{{rel}/legacy/legacyMathShortcuts}}')
    for p in opt: L.append(f'\\usepackage{{{rel}/legacy/{p}}}')
    L.append('')
    if keep or kept_comments:
        L.append('% File-specific preamble')
        L.extend(c.strip('\n') for c in kept_comments)
        L.extend(keep)
        L.append('')
    new = '\n'.join(L) + '\n' + body
    return new, len(pre.split('\n')), len('\n'.join(L).split('\n'))

tot = [0, 0]
for f in files:
    r = convert(os.path.join(root, f) if not os.path.isabs(f) else f)
    if r is None:
        print('skip (already migrated)', f); continue
    new, a, b = r
    tot[0] += a; tot[1] += b
    print(f'{a:4d} -> {b:4d}  {f}')
    if not dry: open(os.path.join(root, f), 'w', encoding='utf8').write(new)
print('total preamble lines', tot)
