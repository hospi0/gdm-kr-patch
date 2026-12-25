"""정식판 표기로 이름 바꾸기 — 받침이 달라지면 뒤 조사까지. 표 = trans/rename.tsv (옛 표기 \t 새 표기 \t 원문 정규식)
  rename(글, 원문=None): 원문을 주면 그 원문에 있는 이름만 바꾼다"""
import re, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
RT = [l.rstrip('\n').split('\t') for l in open(os.path.join(HERE, '..', 'work', 'trans', 'rename.tsv'), encoding='utf-8') if '\t' in l and l[0] != '#']
def jong(c): return (ord(c) - 0xAC00) % 28 if '가' <= c <= '힣' else 0
# (받침 있을 때, 없을 때) — 긴 것부터
PT = [('이라면', '라면'), ('이라는', '라는'), ('이라고', '라고'), ('이라도', '라도'), ('이라서', '라서'), ('이랑', '랑'), ('이야말로', '야말로'), ('이었', '였'), ('이라', '라'), ('이야', '야'), ('이여', '여'), ('이네', '네'), ('이지', '지'), ('이다', '다'), ('이면', '면'), ('이나', '나'), ('이든', '든'), ('인데', 'ㄴ데'), ('이군', '군'), ('이냐', '냐'), ('이니', '니'), ('이구나', '구나'), ('이로군', '로군'), ('이고', '고'), ('이며', '며'),
      ('이래', '래'), ('을', '를'), ('은', '는'), ('과', '와'), ('아', '야'), ('이', '가')]
END = r'(?=[^가-힣]|$|도|만|서|요|다|만|까|부|한|같)'
def rename(t, jp=None, log=None):
    for a, b, j in RT:
        if jp is not None and not re.search(j, jp): continue
        ja, jb = jong(a[-1]), jong(b[-1])
        def f(m):
            r = m.group(0); tail = t[m.end():m.end() + 6]
            return b
        i = 0; o = ''
        for m in re.finditer(r'(?<![가-힣])' + re.escape(a) if len(a) == 1 else re.escape(a), t):
            if m.start() < i: continue
            o += t[i:m.start()] + b; i = m.end(); q = re.match(r'[』」"]?', t[i:]).group(0); o += q; i += len(q); rest = t[i:]
            if (ja > 0) != (jb > 0) or (ja == 8) != (jb == 8):
                sw = None
                if (ja > 0) != (jb > 0):
                    if ja and not jb:
                        for x, y in PT:
                            if rest.startswith(x) and y[0] != 'ㄴ' and (len(x) > 1 or re.match(x + END, rest) or x in '은을' and True):
                                sw = (x, y); break
                        if not sw and rest.startswith('이는'): sw = ('이는', '는')
                        if not sw and rest.startswith('이가'): sw = ('이가', '가')
                    else:
                        for x, y in PT:
                            if rest.startswith(y) and y[0] != 'ㄴ' and re.match(y + END, rest): sw = (y, x); break
                if not sw and rest.startswith('으로') and jb in (0, 8): sw = ('으로', '로')
                if not sw and rest.startswith('로') and jb not in (0, 8) and not rest.startswith('로군'): sw = ('로', '으로')
                if sw: o += sw[1]; i += len(sw[0])
                if log is not None: log.append((a, t[max(0, m.start() - 6):i + 6], (o[-(len(b) + 8):] + t[i:i + 6])))
        t = o + t[i:]
    return t
if __name__ == '__main__':
    sys.path[:0] = [HERE]; import merge, glob
    dry = '--write' not in sys.argv; V = {k: v for k, e, w, s, v in merge.units()}; log = []; n = 0
    for f in sorted(glob.glob('trans/ko/*.txt')):
        out = []
        for l in open(f, encoding='utf-8'):
            k, sp, t = l.rstrip('\n').partition(' ')
            if k.isdigit():
                r = rename(t, V[int(k)], log); n += r != t; l = k + sp + r + '\n'
            out.append(l)
        if not dry: open(f, 'w', encoding='utf-8', newline='\n').write(''.join(out))
    print('바뀐 줄', n); [print(*x, sep=' | ') for x in log]
