# -*- coding: utf-8 -*-
"""build_equip 산출물 검사: 되읽기(WDATA·전투 묶음·능력표) + 이전 함수의 장비 옮기기 흉내"""
import sys, struct; sys.path[:0] = ['tools']; sys.stdout.reconfigure(encoding='utf-8')
import build_equip as E, build_party_title as P, sh2sim as S, bbg_text as T, bintext as B
from build_bbg_half import NT, H, KO
D = 'work/party_title/build/'; R = lambda f: open(D + f, 'rb').read(); K = lambda f: open('work/build/' + f, 'rb').read()
m, same = E.mapping(); back = {b: a for a, b in m.items()}; bad = 0
nm = lambda a: NT[E.NAME[1][a]]
# --- WDATA: 게임이 읽는 방식(구역 시작 &~3 에서 0 을 센다)으로
n, o = R('FIELD_WDATA.DAT'), K('FIELD_WDATA.DAT'); hn, ho = (struct.unpack('>13I', x[:52]) for x in (n, o)); assert len(n) <= E.LIMIT
import half_space, battle_space as BS
g = lambda d, h, k: (d[h[k] & ~3:].split(b'\0') if k in (2, 6) else T.fw_split(d[h[k] & ~3:]))
for k in (2, 3, 4, 6, 7, 8):
    a, b = g(n, hn, k), g(o, ho, k)
    for i in range(1, 512 if k < 5 else 128):
        if k < 5 and i in back: want = [H(nm(back[i])), B.encode(nm(back[i]).replace('+', '十'), KO), B.encode(NT[E.DESC[back[i]]], KO)][k - 2]
        elif k < 5 and E.empty(i): want = b''
        else: want = b[i]
        if k in (4, 8): want = half_space.narrow(want)          # 창을 넘는 설명은 띄어쓰기가 반각
        if a[i] != want: bad += 1; print('WDATA', k, i, a[i][:12], want[:12])
for k in (0, 1, 9, 10, 11, 12):
    e = min([x for x in ho if x > ho[k]] + [len(E.W['dm'])]); assert hn[k] == ho[k] and n[hn[k]:e] == o[ho[k]:e], k
def chk(d, t, ref, rt, f):
    global bad
    for i in range(1, 512):
        w = struct.pack('>H', i) + E.ROW[1][back[i]][2:] if i in back else ref[rt + (i - 1) * 28:rt + i * 28]
        if d[t + (i - 1) * 28:t + i * 28] != w: bad += 1; print('능력표', f, i)
chk(n, hn[5], o, ho[5], 'WDATA'); st = E.gdisc.read('dm', '/BATLE/STAT.BIN'); chk(R('BATLE_STAT.BIN'), 0x1830, st, 0x1830, 'STAT')
base = E.gdisc.read(1, '/BATLE/B001.BBG')
for f in E.BATTLES:
    n, o, orig = R(f), K(f), open('work/dm/' + f, 'rb').read(); off, ln = T.locate(orig); s = struct.unpack_from('>10I', o)[9]; d = E.PACK - ln
    a, b = struct.unpack_from('>8I', n, s), struct.unpack_from('>8I', o, s); assert len(n) == len(o) + d and a[:2] == b[:2] and a[2] - a[1] == E.PACK
    assert n[:s] == o[:s] and n[s + 32:s + a[1]] == o[s + 32:s + b[1]]                                            # 앞쪽 그대로
    ends = lambda x, L: list(x[2:]) + [L - s]; ea, eb = ends(a, len(n)), ends(b, len(o)); t = E.table(n); to = E.table(o)
    for i in range(6):
        x, y = bytearray(n[s + ea[i]:s + ea[i + 1]]), bytearray(o[s + eb[i]:s + eb[i + 1]])
        if i == 0: x[t - s - ea[0]:t - s - ea[0] + 14308] = y[to - s - eb[0]:to - s - eb[0] + 14308]
        assert x == y, (f, i)
    chk(n, t, o, to, f); sa, sb = T.sections(n, off, E.PACK), T.sections(o, off, ln)
    for k in range(9):
        x, y = (sa[k].split(b'\0'), sb[k].split(b'\0')) if k in (0, 1, 5) else (T.fw_split(sa[k]), T.fw_split(sb[k]))
        for i in range(1, 512 if k in (5, 6, 7) else min(len(y), len(x))):
            w = y[i] if i < len(y) else b''
            if k in (5, 6, 7) and i in back:
                q = back[i]; w = {5: H(nm(q)), 6: B.encode(nm(q).replace('+', '十'), KO) if E.ROW[1][q][2] >> 4 == 0xC else b'', 7: B.encode(NT[E.DESC[q]], KO)}[k]
            elif k in (5, 6, 7) and E.empty(i): w = b''
            if k in (4, 7, 8) and BS.width(w) > BS.BOX: w = b''.join(bytes([BS.NB]) if c == 0x20 and not sm else b_ for c, b_, sm in half_space.scan(w)[0])   # 전투 설명 18칸
            if x[i] != w: bad += 1; print(f, '구역', k, i, x[i][:12], w[:12]) if bad < 20 else None
    # 무기 그림(첫 구역 앞 네 소구역)이 본편과 같은지
    assert o[0x4c:0xe854] == base[0x4c:0xe854], f
print('되읽기 불일치', bad); assert not bad
# --- 이전 함수
P.TABLE = E.table_bin(m, same); conv = struct.unpack('>512H', P.TABLE); hk = P.hook(); s = R('FIELD_SVLD.BIN'); assert s == half_space.module(P.svld(K('FIELD_SVLD.BIN'))[0], half_space.gdisc.read('dm', '/FIELD/SVLD.BIN'))[0]
M = 'C:/claude/project/grandia-kr-patch/work/mem/'; STOP = 0x06001000; ST = 0xEDD0
for d in ('dm_savestudy', 'dmsave', 'dm_title'): assert not any(open(M + d + '/WorkRAMH.bin', 'rb').read()[P.HOOK - 0x6000000 - 64:0x2C000]), d
def model(ini, src, c, box):                                              # 파이썬으로 따로 쓴 규칙
    q = lambda b: list(struct.unpack('>18H', b)); i, x = q(ini), q(src); cv = lambda v: conv[v] if v < 512 else 0; out = []
    if c < 3: eq = [cv(a) or b for a, b in zip(x[:6], i[:6])]; bag = i[6:]; out = [b for a, b in zip(x[:6], i[:6]) if cv(a)]
    else: eq = [cv(a) for a in x[:6]]; bag = [0] * 12
    for v in [cv(a) for a in x[6:]] + out:
        if v and 0 in bag: bag[bag.index(0)] = v
        elif v: box[v] = min(99, box[v] + 1)
    return struct.pack('>18H', *eq, *bag)
def run(sav, show):
    m_ = S.Mem(); h = m_.add(0x06000000, 0x100000, open(M + 'dm_savestudy/WorkRAMH.bin', 'rb').read()); l = m_.add(0x200000, 0x100000, open(M + 'dm_savestudy/WorkRAML.bin', 'rb').read())
    h[0xB2000:0xB2000 + len(s)] = s; h[0xCAB5] = 1; S.run(m_, m_.r32(0x060B2000), [0] * 15 + [0x060F0000], stop=STOP); assert not any(h[0xBD974:0xC02BC])
    assert m_.r32(0x06040318) == P.HOOK and bytes(h[P.HOOK - 0x6000000:][:len(hk)]) == hk; h[0xB0000:0xD0000] = b'\x01\xff' * 0x10000
    l[0xFF400:0xFFFE0] = sav; b4 = bytes(h); lb = bytes(l); call = []; r = [0] * 4 + [0x2FF400] + [0] * 3 + [0x111 * i for i in range(8, 15)] + [0x060F0000]
    res, cnt = S.run(m_, P.HOOK, r, stop=STOP, calls={0x06041C48: lambda r, mm: call.append(r[4])}); assert res[8:16] == r[8:16] and call == [0xE800] and bytes(l) == lb
    box = [0] * 512
    for c in range(8):
        a, d, src = h[ST + 0x10C + c * 128:][:128], b4[ST + 0x10C + c * 128:][:128], sav[0x210 + c * 128:][:128]
        if src[2:4] == b'\0\0': assert a == d; continue
        w = model(d[0x4C:0x70], src[0x4C:0x70], c, box); assert bytes(a[0x4C:0x70]) == w, (c, bytes(a[0x4C:0x70]).hex(' ', 2), w.hex(' ', 2)); assert a[0x70:] == d[0x70:] and a[2:10] == src[2:10] and a[14:0x4C] == src[14:0x4C]
        if show:
            N = lambda v: nm(back[v]) if v in back else NT.get(E.NAME['dm'][v], '?') if v else ''
            v = struct.unpack('>18H', w); print(' 동료', c + 1, '장비', [N(x) for x in v[:6]], '소지품', [N(x) for x in v[6:] if x])
    for i in range(1, 512):
        if conv[i] and sav[0x9CF + i]: box[conv[i]] = min(99, box[conv[i]] + sav[0x9CF + i])
    assert bytes(h[0x221C0:0x223C0]) == bytes(box[1:]) + b'\0' and not any(h[0x21DC0:0x221C0])
    if show: print(' 보관함', sum(box))
    assert bytes(h[ST + 0x50C:ST + 0x58C]) == sav[0xB8:0x138]
    assert h[ST + 4:ST + 8] == sav[0xB0:0xB4]
    ok = set(range(ST + 4, ST + 8)) | set(range(0xCAB5, 0xCAB6)) | set(range(0x21DC0, 0x223C0)) | {ST + 0x5B7, ST + 8, ST + 9} | set(range(0xBD218, 0xBD220)) | set(range(0x40318, 0x4031C)) | set(range(ST + 0x10C, ST + 0x58C)) | set(range(0xEFE00, 0xF0000))
    w = [hex(0x6000000 + i) for i in range(len(b4)) if h[i] != b4[i] and i not in ok]; assert not w, w[:10]
    return cnt
sav = open('work/savestudy/b16.state_GRANDIA_001.sav', 'rb').read(); print('명령', run(sav, True))
import random; rnd = random.Random(7); eq = [k for k in range(512) if conv[k]]
for t in range(40):                                                  # 무작위: 꽉 찬 소지품·범위 밖 번호·빈칸·없는 동료 섞기
    x = bytearray(sav)
    for c in range(8):
        o = 0x210 + c * 128; struct.pack_into('>18H', x, o + 0x4C, *[rnd.choice([rnd.choice(eq), rnd.choice(eq), rnd.randrange(512), 0, 0x8123, 511]) for _ in range(18)]); struct.pack_into('>H', x, o + 2, rnd.choice([0, 5, 50, 99]))
    x[0xB8:0x138] = rnd.randbytes(128); struct.pack_into('>I', x, 0xB0, rnd.randrange(10000000)); x[0x9D0:0xBD0] = bytes(rnd.choice([0, 0, 1, 3, 50, 99]) for _ in range(512)); run(bytes(x), False)
print('변환표', len(eq), '✅ 모두 통과')
