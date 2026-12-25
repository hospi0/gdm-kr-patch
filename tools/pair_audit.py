"""MDT 대사 전수: 원본(work/dm)을 명령 단위로 걸어 글 상자를 모두 찾고, 빌드본(work/build)의 같은 자리 글과 짝짓는다.
  python -P tools/pair_audit.py  → work/pairs.tsv (파일, 위치, 원문, 번역) + 원문 글자가 남은 상자 work/pairs_left.tsv"""
import os, re, sys
sys.path.append('C:/claude/project/grandia-kr-patch/tools'); import mdt as M
KO = {}
for l in open('work/trans/kocodes.tsv', encoding='utf-8'):
    a = l.rstrip('\n').split('\t')
    if len(a) >= 2: KO[int(a[0], 16)] = a[1]
KM = dict(M.CM); KM.update(KO)
def show(t, m): return ''.join(m.get(v, '〓') if k == 'c' else '{%s}' % r.hex().upper() for k, v, r in t)
out = []; left = []; bad = []
for f in sorted(x for x in os.listdir('work/dm') if x.endswith('.MDT')):
    a = open('work/dm/' + f, 'rb').read(); p = 'work/build/' + f; b = open(p, 'rb').read() if os.path.exists(p) else a
    ent, base, s = M.script(a)
    if not s: continue
    s2 = b[base:base + len(s)]; e = sorted({o for _, o in ent if o < len(s)}) + [len(s)]
    for x, z in zip(e, e[1:]):
        try: r, why = M.walk(s, x, z)
        except IndexError: bad.append((f, "idx@%X" % x)); continue
        if why: bad.append((f, why))
        for q, w, L in r:
            if L is None or not L: continue
            j, k = s[q + 2:q + 2 + L], s2[q + 2:q + 2 + L]; tj, tk = M.toks(j)[0], M.toks(k)[0]
            J, K = show(tj, M.CM), show(tk, KM)
            if s2[q:q + 2] != s[q:q + 2]: bad.append((f, 'head@%X' % q))
            if not any(c == 'c' for c, _, _ in tj): continue
            out.append((f, q + 2, J, K))
            if re.search('[ぁ-ゖァ-ヺ一-鿿]', re.sub(r'\{[0-9A-F]+\}', '', K)): left.append((f, q + 2, J, K))
            cj = [r for c, _, r in tj if c == 'x']; ck = [r for c, _, r in tk if c == 'x']
            if cj != ck: bad.append((f, 'ctl@%X' % (q + 2)))
for n, L in (('pairs', out), ('pairs_left', left)):
    open('work/%s.tsv' % n, 'w', encoding='utf-8').write(''.join('%s\t%X\t%s\t%s\n' % x for x in L))
print('상자', len(out), '원문 남음', len(left), '이상', len(bad), bad[:12])
for x in left[:60]: print('%s %X\n  %s\n  %s' % x)
