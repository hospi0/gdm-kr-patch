# -*- coding: utf-8 -*-
"""본편 장비·장신구를 뮤지엄에 추가 (2026-12-26). work/party_title/build(= build_party_title 결과)를 바탕으로 이름·설명·능력표·이전 함수를 바꾼다.
번호: 뮤지엄 빈 번호(禁·きんし) — 특별 번호(CMDMN 0x060BD640 이 직접 비교) 제외 + 아무도 안 주는 더미 54~62. 본편과 같은 번호가 비어 있으면 그대로.
고치는 파일: FIELD/WDATA(이름 2·3, 설명 4, 능력 5) · BATLE/B001~B032(5·6 제외; 능력표, 글 묶음 17,444 → 최대 본편 크기 22,696) · BATLE/STAT.BIN(능력표)
이전 함수(SVLD 의 HK)는 build_party_title 이 TABLE(변환표 512×u16)을 받아 붙인다."""
import csv, itertools, os, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
sys.path[:0] = ['tools']; sys.path.append('C:/claude/project/grandia-kr-patch/tools')
import gdisc, bbg_text as T, bintext as B
from build_bbg_half import H, KO, NT
W = {n: gdisc.read(n, '/FIELD/WDATA.DAT') for n in (1, 'dm')}
def wsec(d, i): h = list(struct.unpack('>13I', d[:52])) + [len(d)]; e = min([x for x in h if x > h[i]]); return d[h[i]:e]
NAME = {n: [B.decode(x).strip() if x else '' for x in T.fw_split(wsec(W[n], 3))] for n in W}
DESC = [B.decode(x).strip() if x else '' for x in T.fw_split(wsec(W[1], 4))]
ROW = {n: {k + 1: wsec(W[n], 5)[k * 28:k * 28 + 28] for k in range(511)} for n in W}
STORY = {15, 31, 32, 33, 34, 37, 509, 510, 511}                                   # 이야기용 물건·개발용
SPECIAL = set(range(385, 393)) | {460, 461, 462} | set(range(475, 479))
DUMMY = list(range(54, 63))
DROP = {227: '뮤지엄 동료 셋이 못 낌', 265: '뮤지엄 동료 셋이 못 낌', 122: '약함', 134: '약함', 167: '약함', 231: '약함', 251: '약함'}
BATTLES = ['BATLE_B%03d.BBG' % i for i in range(1, 33) if i not in (5, 6)]
LIMIT = 0x2FF400 - 0x2F0000; PACK = 22696
def empty(k): return NAME['dm'][k] in ('禁', 'きんし')
def mapping():
    eq = [k for k in ROW[1] if k < len(NAME[1]) and NAME[1][k] not in ('', '禁', 'きんし') and ROW[1][k][3] & 15 in range(1, 7) and k not in STORY]
    have = {}
    for k in range(1, 512):
        if not empty(k) and NAME['dm'][k]: have.setdefault(NAME['dm'][k], k)
    same = {k: have[NAME[1][k]] for k in eq if NAME[1][k] in have and ROW['dm'][have[NAME[1][k]]][3] & 15 == ROW[1][k][3] & 15}
    new = [k for k in eq if k not in same and k not in DROP]
    free = [k for k in range(1, 512) if empty(k) and k not in SPECIAL] + DUMMY
    m = {k: k for k in new if k in free}; rest = [k for k in free if k not in m.values()]
    rest = [k for k in rest if k > 62] + [k for k in rest if k < 10] + [k for k in rest if 10 <= k <= 62]
    left = [k for k in new if k not in m]; assert len(left) <= len(rest), ('번호 모자람', len(left), len(rest))
    m.update(zip(left, rest)); assert len(set(m.values())) == len(m); return m, same
def pad4(x): return x + b'\0' * (-len(x) % 4)
def wdata(cur, m):
    h = list(struct.unpack('>13I', cur[:52])); L = {}; end = len(W['dm']); end += -end % 4; ho = struct.unpack('>13I', W['dm'][:52])
    cnt = {k: len(T.fw_split(wsec(W['dm'], k))) - 1 for k in (2, 3, 4, 6, 7, 8)}
    for k in (2, 3, 4, 6, 7, 8):
        s = cur[h[k]:]; full = s.split(b'\0') if k in (2, 6) else T.fw_split(s); n = 512 if k in (2, 3, 4) else cnt[k]
        assert len(full) > n; L[k] = [bytes(x) for x in full[:n]]
    before = {k: list(v) for k, v in L.items()}
    for i in range(1, 512):
        if empty(i): L[2][i] = L[3][i] = L[4][i] = b''
    for a, b in m.items():
        L[2][b] = H(NT[NAME[1][a]]); L[3][b] = B.encode(NT[NAME[1][a]].replace('+', '十'), KO); L[4][b] = B.encode(NT[DESC[a]], KO)
    S = {k: pad4(b''.join(x + b'\0' for x in v)) for k, v in L.items()}
    pools = [(ho[2], ho[5] - ho[2]), (ho[6], ho[9] - ho[6]), (end, LIMIT - end)]; best = None
    for pick in itertools.product(range(3), repeat=6):
        use = [0, 0, 0]
        for k, p in zip(S, pick): use[p] += len(S[k])
        if all(u <= c for u, (_, c) in zip(use, pools)) and (best is None or use[2] < best[0]): best = (use[2], pick, use)
    print('WDATA 글', {k: len(v) for k, v in S.items()}, '합', sum(map(len, S.values())), '자리', [c for _, c in pools], sum(c for _, c in pools))
    assert best, 'WDATA 글이 안 들어감'
    _, pick, use = best; out = bytearray(cur[:end]).ljust(end, b'\0') + bytes(use[2]); pos = [a for a, _ in pools]
    for a, c in pools[:2]: out[a:a + c] = bytes(c)
    for k, p in zip(S, pick): h[k] = pos[p]; out[pos[p]:pos[p] + len(S[k])] = S[k]; pos[p] += len(S[k])
    struct.pack_into('>13I', out, 0, *h)
    for a, b in m.items(): rows(out, h[5], a, b)
    return bytes(out), L, before
def rows(out, base, a, b): o = base + (b - 1) * 28; assert out[o:o + 2] == struct.pack('>H', b); out[o:o + 28] = struct.pack('>H', b) + ROW[1][a][2:]
def table(d):
    i = -1
    while True:
        i = d.find(b'\0\1', i + 1); assert i >= 0
        if all(d[i + 28 * k:i + 28 * k + 2] == struct.pack('>H', k + 1) for k in (1, 2, 3, 50, 300, 510)): return i
def pack(cur, off, ln, m):
    Sc = T.sections(cur, off, ln); n5 = Sc[5].split(b'\0'); n6 = T.fw_split(Sc[6]); n7 = T.fw_split(Sc[7])
    n5 = (n5 + [b''] * 512)[:512]; n6 = (n6 + [b''] * 512)[:512]; n7 = (n7 + [b''] * 512)[:512]
    for i in range(1, 512):
        if empty(i): n5[i] = n6[i] = n7[i] = b''
    for a, b in m.items():
        n5[b] = H(NT[NAME[1][a]]); n7[b] = B.encode(NT[DESC[a]], KO)
        n6[b] = B.encode(NT[NAME[1][a]].replace('+', '十'), KO) if BIG or ROW[1][a][2] >> 4 == 0xC else b''
    S = [pad4(x.rstrip(b'\0') + b'\0\0') if i == 8 else x for i, x in enumerate(Sc)]
    S[5], S[6], S[7] = (pad4(b''.join(x + b'\0' for x in v)) for v in (n5, n6, n7))
    tot = 0x24 + sum(map(len, S)); return S, tot, (n5, n6, n7)
BIG = True
def battle(cur, orig, m):
    global BIG
    off, ln = T.locate(orig); top = struct.unpack_from('>10I', cur, 0); s = top[9]; sub = list(struct.unpack_from('>8I', cur, s)); assert (off, ln) == (s + sub[1], sub[2] - sub[1])
    S, tot, N = pack(cur, off, ln, m)
    if tot > PACK: BIG = False; S, tot, N = pack(cur, off, ln, m)
    assert tot <= PACK, ('묶음 넘침', tot, [len(x) for x in S])
    h = []; p = 0x24
    for x in S: h.append(p); p += len(x)
    item = struct.pack('>9I', *h) + b''.join(S) + bytes(PACK - tot); d = PACK - ln
    out = bytearray(cur[:off] + item + cur[off + ln:]); struct.pack_into('>8I', out, s, *([sub[0], sub[1]] + [x + d if x else 0 for x in sub[2:]]))
    t = table(out); [rows(out, t, a, b) for a, b in m.items()]
    return bytes(out), tot, N
def table_bin(m, same):
    v = [0] * 512
    for a, b in {**same, **m}.items(): v[a] = b
    return struct.pack('>512H', *v)
def main():
    import shutil, build_party_title as P
    m, same = mapping(); print('새로 넣는 장비', len(m), '같은 번호', sum(a == b for a, b in m.items()), '이미 있는 것', len(same), '뺀 것', [NT[NAME[1][k]] for k in DROP])
    with open('work/equip/map.tsv', 'w', encoding='utf-8') as f:
        f.write('본편번호\t뮤지엄번호\t이름\t설명\t구분\n')
        for a, b in sorted({**same, **m}.items()): f.write('%d\t%d\t%s\t%s\t%s\n' % (a, b, NT[NAME[1][a]], NT.get(DESC[a], ''), '새로' if a in m else '이미 있음'))
    D = 'work/party_title/build/'; R = lambda f: open('work/build/' + f, 'rb').read(); O = lambda f: open('work/dm/' + f, 'rb').read()
    out = {}; out['FIELD_WDATA.DAT'], *_ = wdata(R('FIELD_WDATA.DAT'), m)
    if os.path.exists('work/build/BATLE_STAT.BIN'): st = R('BATLE_STAT.BIN')
    else: st = gdisc.read('dm', '/BATLE/STAT.BIN')
    st = bytearray(st); t = table(st); [rows(st, t, a, b) for a, b in m.items()]; out['BATLE_STAT.BIN'] = bytes(st); tots = set()
    for f in BATTLES: out[f], tot, _ = battle(R(f), O(f), m); tots.add(tot)
    print('WDATA', len(out['FIELD_WDATA.DAT']), '한계', LIMIT, '전투 글 묶음', tots, '/', PACK, '큰 이름 전부' if BIG else '큰 이름은 전투에서 쓰는 것만')
    if '--dry' in sys.argv: return
    P.TABLE = table_bin(m, same); T1, S1, *_ = P.build()
    if os.path.exists('work/party_title/build'): shutil.rmtree('work/party_title/build')
    shutil.copytree('work/build', 'work/party_title/build'); out['BIN_TITLE.BIN'] = T1; out['FIELD_SVLD.BIN'] = S1
    for f, d in out.items(): open(D + f, 'wb').write(d)
    import half_space; half_space.main('dm', D)          # 반각 띄어쓰기 마무리
    import battle_space; battle_space.main('work/dm', D)          # 전투 설명 창 18칸
    if '--iso' in sys.argv:
        import build_iso as BI
        BI.BUILD = P.B; BI.DSTDIR = P.T + '/out'; BI.XDELTA = 'x'; sys.argv = ['x']; BI.main()
if __name__ == '__main__': main()
