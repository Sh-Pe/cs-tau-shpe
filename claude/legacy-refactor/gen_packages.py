#!/usr/bin/env python3
"""Generate the data-driven legacy packages (design / code / theorems / hyperref / gothic / math)
from the most common preamble items of the legacy `article` files.
Usage: gen_packages.py <repo-root> <list-of-legacy-files.txt>"""
import sys, re, collections, os
sys.path.insert(0, os.path.dirname(__file__))
from texparse import *

root, listfile = sys.argv[1], sys.argv[2]
files = [l.rstrip('\n') for l in open(listfile)]
TH = 15  # an item must appear in >= TH files to be packaged

from gen_packages_cat import *
cnt = collections.Counter(); ex = {}; order = {}
per_file = {}
for f in files:
    pre, _ = split_doc(open(f, encoding='utf8').read())
    its = [(norm(i), i) for i in items(pre) if norm(i)]
    per_file[f] = its
    seen = set()
    for n, i in its:
        seen.add(n); ex.setdefault(n, i)
    cnt.update(seen)

# canonical order: the file containing the most frequent items
freq_items = {n for n, c in cnt.items() if c >= TH}
rep = max(files, key=lambda f: len({n for n, _ in per_file[f]} & freq_items))
pos = {}
for k, (n, _) in enumerate(per_file[rep]): pos.setdefault(n, k)

# for each macro name keep only the dominant variant
dom = {}
for n, c in cnt.items():
    mn = macroname(ex[n])
    if mn and (mn[1] not in dom or c > cnt[dom[mn[1]]]): dom[mn[1]] = n
chosen = collections.defaultdict(list)
for n, c in cnt.items():
    if c < TH: continue
    it = ex[n]; cat = category(it); mn = macroname(it)
    if mn and cat in ('math','heb-support','code') and dom[mn[1]] != n: continue  # keep only dominant def
    chosen[cat].append(n)
for cat in chosen: chosen[cat].sort(key=lambda n: (pos.get(n, 10**6), -cnt[n]))

def clean(it):
    # keep the item text, drop trailing blank lines, normalise leading whitespace of first line
    t = it.rstrip()
    t = re.sub(r'^\s+', '', t)
    t = t.replace('\\usepackage', '\\RequirePackage')
    return t

def emit(cat_list, header, name, desc, extra_pre='', extra_post=''):
    ns = []
    for c in cat_list: ns += chosen.get(c, [])
    body = '\n'.join(clean(ex[n]) for n in ns)
    path = os.path.join(root, 'tex/packages/legacy', name + '.sty')
    open(path, 'w', encoding='utf8').write(
        f'\\NeedsTeXFormat{{LaTeX2e}}\n\\ProvidesPackage{{legacy/{name}}}[{desc}]\n% {header}\n{extra_pre}{body}\n{extra_post}')
    return len(ns)

# math: group by sub-topic is not needed; keep canonical order. Override-safe: redefine names that exist in mathShortcuts.
ms = open(os.path.join(root, 'tex/packages/mathShortcuts.sty'), encoding='utf8').read()
ms_names = set()
for it in items(ms):
    mn = macroname(it)
    if mn: ms_names.add(mn[1])
ms_norm = {norm(i).replace('renewcommand','newcommand').replace('providecommand','newcommand') for i in items(ms)}

def math_body():
    out = []
    for n in chosen['math']:
        it = clean(ex[n]); mn = macroname(it)
        if norm(it).replace('renewcommand','newcommand') in ms_norm: continue   # identical in mathShortcuts
        out.append(it)
    return out

# ---------------------------------------------------------------- emit
def write(name, desc, lines, header=''):
    path = os.path.join(root, 'tex/packages/legacy', name + '.sty')
    txt = (f'\\NeedsTeXFormat{{LaTeX2e}}\n\\ProvidesPackage{{{name}}}[2026/11/28 v1.0 {desc}]\n{header}\n' +
           '\n'.join(lines) + '\n')
    open(path, 'w', encoding='utf8').write(txt)
    print(f'{name}.sty: {len(lines)} items')

def lines_of(*cats):
    out = []
    for c in cats:
        out += [clean(ex[n]) for n in chosen.get(c, [])]
    return out

DESIGN = r'''% Math packages
\RequirePackage[usenames]{color}
\RequirePackage{forest}
\RequirePackage{ifxetex,ifluatex,amssymb,amsmath,mathrsfs,amsthm,witharrows,mathtools,mathdots,centernot}
\WithArrowsOptions{displaystyle}
\renewcommand{\qedsymbol}{$\blacksquare$} % end proofs with \blacksquare. Overwrites the defaults.
\RequirePackage{cancel,bm}
\RequirePackage[thinc]{esdiff}
\RequirePackage{tikz}
\usetikzlibrary{graphs}
\RequirePackage{xcolor}
\RequirePackage{lipsum}
\RequirePackage{rotating}
\RequirePackage{algorithm2e}

% Page design
\RequirePackage[labelfont=bf]{caption}
\RequirePackage[margin=0.6in]{geometry}
\RequirePackage{multicol}
\RequirePackage[skip=4pt, indent=0pt]{parskip}
\RequirePackage[normalem]{ulem}
\forestset{default}
\renewcommand\labelitemi{$\bullet$}
\RequirePackage{titlesec}
\RequirePackage{graphicx}
\graphicspath{ {./} }
'''
write('legacyDesign', 'Legacy page design and math/graphics packages (from the old baked-in preambles)', [DESIGN])
write('legacyCode', 'Legacy listings/mdframed code-block setup', lines_of('code'))
write('legacyCodeJava', 'Legacy listings style (Java)', lines_of('code-java', 'code-style'))
write('legacyCodePython', 'Legacy listings style (Python)', lines_of('code-python', 'code-style'))
write('legacyHyperref', 'Legacy hyperref setup', lines_of('hyper'))
write('legacyTheorems', 'Legacy Hebrew theorem environments', lines_of('thm'))
write('legacyGothic', 'Legacy gothic/fraktur drop caps', lines_of('goth'))
write('legacyHebrewMacros', 'Legacy Hebrew document helper macros', lines_of('heb-support'),
      '% Loaded by legacyHebrewBabel / legacyHebrewPolyglossia. Needs \\sen/\\she/\\en to be defined first.')

mlines = []
for n in chosen['math']:
    it = clean(ex[n]); mn = macroname(it)
    if norm(it).replace('renewcommand','newcommand') in ms_norm: continue
    if mn and mn[1] in ('\\qedsymbol','\\labelitemi'): continue
    if mn and mn[0] != 'renewcommand' and mn[0] != 'def':
        it = f'\\let{mn[1]}\\relax ' + it     # override the definition made by mathShortcuts
    mlines.append(it)
write('legacyMathShortcuts', 'Legacy math shortcuts that differ from, or are missing in, mathShortcuts (load AFTER mathShortcuts)',
      mlines, '\\makeatletter')
open(os.path.join(root, 'tex/packages/legacy/legacyMathShortcuts.sty'), 'a').write('\\makeatother\n')
