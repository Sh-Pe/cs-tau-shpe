import re
from texparse import *
HEB = re.compile(r'babel|polyglossia|fontspec|setmainlanguage|setotherlanguage|newfontfamily|hebenum|bidi|hebrewfont|selectlanguage|PassOptionsToPackage', re.I)
HEB_MACROS = {'\\en', '\\sen', '\\she', '\\del', '\\ttt'}
LANG_SUPPORT = {'\\npage', '\\ndoc', '\\rn', '\\skipitems'}   # live in legacyHebrewBabel.sty
CODE_RE = re.compile(r'lstdefinestyle|lstset|definecolor|mdfsetup|mdframed|BeforeBeginEnvironment|AfterEndEnvironment|listings|pythonstyle|lstinline|lstlisting')

def category(it):
    code = strip_comment(it)
    mn = macroname(it)
    if re.match(r'\s*\\(documentclass|author|title|date)', code): return 'doc'
    if mn and mn[1] in HEB_MACROS: return 'heb'
    if mn and mn[1] in LANG_SUPPORT: return 'heb-support'
    if mn and mn[0] in ('newcommand','renewcommand','providecommand','DeclareMathOperator','DeclareMathOperator*','DeclareRobustCommand'):
        if CODE_RE.search(code): return 'code'
        return 'math'
    if HEB.search(code): return 'heb'
    if re.search(r'lstdefinestyle', code):
        return 'code-java' if 'language=Java' in code.replace(' ','') else ('code-python' if 'language=Python' in code.replace(' ','') else 'code-other')
    if re.search(r'lstset', code): return 'code-style'
    if CODE_RE.search(code): return 'code'
    if re.search(r'hyperref|hypersetup', code): return 'hyper'
    if re.search(r'newtheorem|theoremstyle', code): return 'thm'
    if re.search(r'yfonts|gothstart|frakstart', code): return 'goth'
    if re.search(r'makeat(letter|other)', code): return 'at'
    return 'design'

