import re,sys,collections
def split_doc(text):
    m=re.search(r'^[^%\n]*\\begin\{document\}',text,re.M)
    return text[:m.start()],text[m.start():]
def strip_comment(l):
    return re.sub(r'(?<!\\)%.*','',l)
def items(pre):
    out=[];cur=[];depth=0
    for line in pre.split('\n'):
        code=strip_comment(line)
        st=line.strip()
        if depth==0 and cur and not (code.strip().startswith(('{','[')) ) :
            out.append('\n'.join(cur));cur=[]
        cur.append(line)
        depth+=code.count('{')-code.count('}')+0
        # \{ \} escapes
        depth-=len(re.findall(r'\\\{',code))-len(re.findall(r'\\\}',code))
    if cur: out.append('\n'.join(cur))
    return out
def norm(s):
    s='\n'.join(strip_comment(l) for l in s.split('\n'))
    return re.sub(r'\s+','',s)
DEF=re.compile(r'^\s*\\(newcommand|renewcommand|providecommand|DeclareMathOperator\*?|def|newenvironment|renewenvironment|DeclareRobustCommand)\s*\*?\s*\{?\s*(\\[A-Za-z@]+|\\.)\s*\}?')
def macroname(it):
    code='\n'.join(strip_comment(l) for l in it.split('\n'))
    m=DEF.match(code)
    return (m.group(1),m.group(2)) if m else None
