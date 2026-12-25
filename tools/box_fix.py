"""대사 상자 단위 교정(work/trans/box_fix.txt) + 상자 밖 바이트 원본 복구. runs_build·patch_missed·strip_he 뒤, build_drama 앞.
상자 길이(2NNN)는 그대로 두고 상자 안에서 줄끼리 바이트를 나눠 쓴다. 제어 코드 순서·값 불변. 남는 자리는 줄 끝 공백(한 줄 19칸까지).
  python -P tools/box_fix.py [--dry]"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
sys.path.append('C:/claude/project/grandia-kr-patch/tools'); import mdt as M
import runs_build as R, rename_terms as RT
JM = dict(M.CM)
def jdec(b): return ''.join(JM.get(v, '') for k, v, _ in M.toks(b)[0] if k == 'c')
DRY = '--dry' in sys.argv; MAXW = 19
rev, ko = R.load_maps(); KM = dict(M.CM); KM.update({c: ch for ch, c in ko.items()})
FIX, WHOLE, ALL = {}, {}, []
for l in open('work/trans/box_fix.txt', encoding='utf-8'):
    l = l.rstrip('\n')
    if not l or l[0] == '#': continue
    c = l.split('|')
    if c[0][0] == '=': WHOLE[c[0][1:]] = c[1:]
    else:
        v = [tuple(x.split('→', 1)) for x in c[1:]]
        if c[0] == '@': ALL = v
        else: FIX[c[0]] = v
def dec(b): return ''.join(KM.get(v, '〓') for _, v, _ in M.toks(b)[0])
def segs(b):
    """[('x', 제어 바이트) | ('c', 글 바이트)]"""
    o = []
    for k, v, r in M.toks(b)[0]:
        if o and k == 'c' and o[-1][0] == 'c': o[-1][1] += r
        else: o.append([k, bytearray(r)])
    return o
def n(b): return len(M.toks(bytes(b))[0])
def lines(S):
    """글 조각 번호 → 화면 줄 번호(01·02·03·05·07 에서 줄이 끝남. 박자·얼굴·색 코드는 같은 줄)"""
    r = {}; ln = 0
    for i, (k, b) in enumerate(S):
        if k == 'c': r[i] = ln
        elif b[0] in (1, 2, 3, 5, 7): ln += 1
    return r
def widths(S, W):
    r = lines(S); w = {}
    for i, l in r.items(): w[l] = w.get(l, 0) + W[i]
    return r, w
def boxes(a):
    ent, base, s = M.script(a); E = sorted({o for _, o in ent if o < len(s)}) + [len(s)]
    for x, z in zip(E, E[1:]):
        for q, w, L in M.walk(s, x, z)[0]:
            if L: yield base, q + 2, L, s[q + 2:q + 2 + L]
def main():
    files = {f: open('work/dm/' + f, 'rb').read() for f in sorted(os.listdir('work/dm')) if f.endswith('.MDT')}
    new = {f: bytearray(open('work/build/' + f, 'rb').read()) for f in files}
    todo = {}; order = []; restored = 0
    for f, a in files.items():
        base, s = M.script(a)[1:]
        if not s: continue
        cov = bytearray(len(s))
        for b0, p, L, J in boxes(a):
            cov[p:p + L] = b'\1' * L; loc = '%s:%X' % (f[6:-4], p); order.append((f, b0, p, L, J, loc)); todo.setdefault(J, []).append(loc)
        for i in range(len(s)):
            if not cov[i] and new[f][base + i] != s[i]: new[f][base + i] = s[i]; restored += 1
    done = {}; used = set(); err = []; cnt = 0; over = 0
    for f, b0, p, L, J, loc in order:
        if J in done:
            B = done[J]
            if B is not None: new[f][b0 + p:b0 + p + L] = B
            continue
        cur = bytes(new[f][b0 + p:b0 + p + L]); locs = todo[J]; src = segs(J); W = next((WHOLE[x] for x in locs if x in WHOLE), None)
        if W is not None:
            used.update(x for x in locs if x in WHOLE); S = [[k, bytearray(b)] for k, b in src]; ci = [i for i, (k, b) in enumerate(S) if k == 'c']
            if len(ci) != len(W): err.append((loc, '조각 수', len(ci), len(W))); done[J] = None; continue
            jp = jdec(J); T = {i: RT.rename(t, jp) for i, t in zip(ci, W)}; chg = True
        else:
            S = segs(cur); T = {i: dec(bytes(b)).rstrip(' \u3000') for i, (k, b) in enumerate(S) if k == 'c'}; old = dict(T); fx = []
            for x in locs:
                if x in FIX: used.add(x); fx += FIX[x]
            for a_, b_ in ALL: T = {i: t.replace(a_, b_) for i, t in T.items()}
            for a_, b_ in dict.fromkeys(fx):
                h = [i for i, t in T.items() if a_ in t]
                if not h: err.append((loc, '못 찾음', a_, ' / '.join(T.values())[:160])); continue
                for i in h: T[i] = T[i].replace(a_, b_)
            jp = jdec(J); T = {i: RT.rename(t, jp) for i, t in T.items()}      # 정식판 표기(rename.tsv) — 상자 안에서 자리를 나눠 쓴다
            ln = lines(S); last = {l: i for i, l in ln.items()}      # 줄 가운데(박자 코드 앞) 띄어쓰기는 한 칸 살린다
            keep = {i for i, (k, b) in enumerate(S) if k == 'c' and last[ln[i]] != i and dec(bytes(b)).endswith(' ')}
            T = {i: t if last[ln[i]] == i else t.rstrip(' ') + (' ' if i in keep or t.endswith(' ') else '') for i, t in T.items()}
            chg = {i: t.rstrip(' ') for i, t in T.items()} != old or any(T[i].endswith(' ') and i not in keep for i in T)
            if not chg:
                for l_, w_ in widths(S, {i: len(t) for i, t in T.items()})[1].items():
                    if w_ > MAXW: err.append((loc, '한 줄 %d칸(교정 안 됨)' % w_, ' / '.join(T.values())))
        if [bytes(b) for k, b in S if k == 'x'] != [bytes(b) for k, b in src if k == 'x']: err.append((loc, '제어 코드가 원문과 다름'))
        if not chg: done[J] = cur if len(locs) > 1 else None; continue
        enc = {}
        for i, t in T.items():
            try: enc[i] = bytearray(R.encode(t, rev, ko))
            except R.BuildError as e: err.append((loc, str(e), t)); enc[i] = bytearray()
        for l_, w_ in widths(S, {i: n(b) for i, b in enc.items()})[1].items():
            if w_ > MAXW: err.append((loc, '한 줄 %d칸' % w_, ''.join(T[i] for i, q in lines(S).items() if q == l_)))
        spare = L - sum(len(b) for k, b in S if k == 'x') - sum(map(len, enc.values()))
        if spare < 0: err.append((loc, '%d바이트 넘침' % -spare, ' / '.join(T.values()))); done[J] = None; continue
        ln = lines(S); last = {l: i for i, l in ln.items()}; w = widths(S, {i: n(b) for i, b in enc.items()})[1]
        while spare:                                   # 짧은 줄부터 한 칸씩, 그 줄의 마지막 조각 뒤에
            l = min(w, key=lambda k: (w[k], -k))
            if w[l] >= MAXW: l = max(w); over += 1       # 자리가 다 차면 마지막 줄 뒤(원래도 그랬음)
            enc[last[l]] += b' '; w[l] += 1; spare -= 1
        B = b''.join(bytes(enc[i]) if k == 'c' else bytes(b) for i, (k, b) in enumerate(S))
        if len(B) != L: continue
        done[J] = B; new[f][b0 + p:b0 + p + L] = B; cnt += 1
    for x in list(FIX) + list(WHOLE):
        if x not in used: err.append((x, '상자 없음'))
    print('상자 교정', cnt, '· 상자 밖 원본 복구', restored, '바이트 · 19칸 넘는 채움', over, '· 문제', len(err))
    for e in err: print('  ', *e)
    if not DRY and not err:
        for f in files: open('work/build/' + f, 'wb').write(new[f])
    return 1 if err else 0
if __name__ == '__main__': sys.exit(main())
