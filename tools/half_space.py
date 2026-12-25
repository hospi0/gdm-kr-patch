# -*- coding: utf-8 -*-
"""마무리: 반각 띄어쓰기({03} 20 {04})로 설명 창 넘침·이름표 덮어쓰기를 막는다 (2026-12-26, 본편·뮤지엄 공용, 여러 번 돌려도 같음)
  ① FIELD/WDATA 설명(구역 4·8)이 창 폭 38칸(큰 글자 19)을 넘으면 그 문장의 띄어쓰기를 반각으로
  ② 메뉴 모듈: 번역 뒤 채움 빈칸이 원문보다 넓으면 원문 폭까지만(남는 바이트 = 폭 없는 {04}). 이름표 «찾는다»는 반각 한 칸
  ③ 보관소·입수 화면 설명 줄 지우기 폭 +36 → +37 (19번째 글자 오른쪽 반이 남던 것), 화면 아래 설명 창 +37 → +38
  python half_space.py <디스크 1|2|dm> <빌드 폴더> [--dry]"""
import sys, os, struct, itertools
sys.path.append('C:/claude/project/grandia-kr-patch/tools'); import gdisc
MODS = ('SHOP', 'CMDMN', 'ITGET', 'SVLD', 'CNFIG'); BOX = 38; HALF = b'\x03\x20\x04'; LABEL = bytes.fromhex('102a51102b5d')   # 引き出す
CLR = bytes.fromhex('770b66e3'); LIMIT = 0xF400


def scan(s):
    """[(코드, 바이트, 작은 글자인가)] · 폭(반 칸) · 끝에서 작은 글자인가"""
    i = w = 0; small = False; o = []
    while i < len(s):
        c = s[i]; n = 1
        if c < 16:
            if c == 3: small = True
            elif c == 4: small = False
            elif c >= 10: n = 3
        else:
            if c < 32: n = 2
            w += 1 if small else 2
        o.append((c, s[i:i + n], small)); i += n
    return o, w, small


def split(d, p, n):
    out = []
    for _ in range(n):
        q = p
        while d[p]: p += 2 if 16 <= d[p] < 32 else 3 if 10 <= d[p] < 16 else 1
        out.append(bytes(d[q:p])); p += 1
    return out


def narrow(s):
    if scan(s)[1] <= BOX: return s
    r = b''.join(HALF if c == 0x20 and not sm else b for c, b, sm in scan(s)[0]); assert scan(r)[1] <= BOX, (s.hex(), scan(r)[1]); return r


def wdata(d, org):
    h = list(struct.unpack('>13I', d[:52])); ho = struct.unpack('>13I', org[:52]); L = {}
    def count(k):
        e = min([x for x in ho if x > ho[k]] + [len(org)]); p = ho[k]; n = 0; last = 0
        while p < e:
            q = p
            while p < e and org[p]: p += 2 if k not in (2, 6) and 16 <= org[p] < 32 else 1
            p += 1; n += 1
            if p - 1 > q: last = n
        return n
    hs = sorted(set(h) | {len(d)}); new = {}
    for k in (2, 3, 4, 6, 7, 8): L[k] = bytes(d[h[k]:min(x for x in hs if x > h[k])])
    ch = 0
    for k in (4, 8):
        n = min(count(k), L[k].count(0)); v = split(L[k] + b'\0' * 4, 0, n)
        while v and not v[-1] and len(v) > 1: v.pop()          # 뒤쪽 빈 항목은 아래 채움이 대신한다
        n0 = len(v); u = [narrow(x) for x in v]; ch += sum(a != b for a, b in zip(u, v))
        tail = max(0, count(k) - n0); b = b''.join(x + b'\0' for x in u) + b'\0' * tail; L[k] = b + b'\0' * (-len(b) % 4)
    if not ch: return d, 0, 0
    end = len(org) + (-len(org) % 4); pools = [(ho[2], ho[5] - ho[2]), (ho[6], ho[9] - ho[6]), (end, LIMIT - end)]; best = None
    for pick in itertools.product(range(3), repeat=6):
        use = [0] * 3
        for k, p in zip(L, pick): use[p] += len(L[k])
        if all(a <= c for a, (_, c) in zip(use, pools)) and (best is None or use[2] < best[0]): best = (use[2], pick, use)
    assert best, ('WDATA 글이 안 들어감', sum(map(len, L.values())), [c for _, c in pools])
    _, pick, use = best; out = bytearray(d[:end]).ljust(end, b'\0') + bytes(use[2]); pos = [a for a, _ in pools]
    for a, c in pools[:2]: out[a:a + c] = bytes(c)
    for k, p in zip(L, pick): h[k] = pos[p]; out[pos[p]:pos[p] + len(L[k])] = L[k]; pos[p] += len(L[k])
    struct.pack_into('>13I', out, 0, *h); return bytes(out), ch, sum(c for _, c in pools) - sum(use)


def module(d, g):
    d = bytearray(d); i = 0; ch = []
    while i < len(g):
        if g[i] == 0: i += 1; continue
        e = g.find(0, i); e = len(g) if e < 0 else e; a, b = g[i:e], bytes(d[i:e])
        if a != b and e - i < 60 and 0 not in b and b[-1] in (0x20, 4):
            t = len(b.rstrip(b' ')); k = len(b) - t; body = b[:t]; wa = scan(a)[1]; wb = scan(b)[1]; wt = scan(body)[1]
            if b[-1] == 0x20 and wb > wa and not scan(b)[2]:
                if a == LABEL and k == 3: r = HALF
                else: s = max(0, min(k, (wa - wt) // 2)); r = b' ' * s + b'\x04' * (k - s)
                d[t + i:e] = r; assert scan(bytes(d[i:e]))[1] <= max(wa, wt); ch.append((hex(i), wa, wb, scan(bytes(d[i:e]))[1]))
        i = e + 1
    j = d.find(CLR + b'\x76\x24')
    if j >= 0: assert d.count(CLR + b'\x76\x24') == 1; d[j + 5] = 0x25; ch.append('지우기 폭')
    n = 0                                                  # 화면 아래 설명 창(x+1, y+19)도 37칸만 지움 → 38칸. 다른 설명 줄은 원본부터 38칸
    for j in range(0, len(d) - 24, 2):
        if d[j:j + 2] == b'\x76\x25':
            q = bytes(d[j - 12:j + 26]); W = [q[k:k + 2] for k in range(0, len(q), 2)]
            if b'\x77\x14' in W[:7] and b'\x75\x13' in W[7:] and any(w == b'\x74\x01' or w[0] == 0x34 and w[1] & 15 == 12 for w in W[7:]): d[j + 1] = 0x26; n += 1
    if n: ch.append('아래 설명 창 지우기 %d' % n)
    return bytes(d), ch


def main(disc, bd, dry=False):
    rd = lambda p: open(os.path.join(bd, p), 'rb').read(); G = lambda p: gdisc.read(disc, '/FIELD/' + p); out = {}
    w, n, room = wdata(rd('FIELD_WDATA.DAT'), G('WDATA.DAT')); print(disc, '설명 반각', n, '남은 자리', room, '크기', len(w)); out['FIELD_WDATA.DAT'] = w
    for m in MODS:
        p = 'FIELD_%s.BIN' % m; d, ch = module(rd(p), G(m + '.BIN')); assert len(d) == len(rd(p)); out[p] = d; print('  ', m, len(ch), ch)
    if not dry:
        for p, d in out.items(): open(os.path.join(bd, p), 'wb').write(d)
    return out


if __name__ == '__main__':
    a = sys.argv[1]; main(int(a) if a.isdigit() else a, sys.argv[2], '--dry' in sys.argv)
