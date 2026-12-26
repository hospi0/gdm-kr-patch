# -*- coding: utf-8 -*-
"""전투 설명 창(18칸 = 반 칸 36) 넘침 막기 (2026-12-26, 본편·뮤지엄 공용, 여러 번 돌려도 같음)
  원본 전투 글 묶음 구역 8 첫 줄이 눈금자 «123456789012345678» = 18칸. 넘치는 설명(구역 4 기술·7 도구·8 작전)의 띄어쓰기 0x20 을
  부호 05 로 바꾸고(길이 그대로, 묶음에 03 20 04 를 넣을 자리가 없음), BATLE.BIN 의 큰 글자 찍기가 05 를 «8점 빈칸»으로 읽게 한다.
   ① 글자 넣기 루프(원본 1장 0x0603F950~F9B5)를 같은 크기로 다시 짬  ② 폭 세기(0x0603FB52~FB8F)도 05 = 반 칸
  python battle_space.py <원본 BBG 폴더> <빌드 폴더>"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.append(HERE)
import bbg_text as T
from half_space import scan
BOX = 36; NB = 5; HALF = set()


def asm(src, base):
    """[라벨: | 'hex' | ('bf'|'bt'|'bfs'|'bra', 라벨 또는 주소)] → 바이트"""
    pos = {}; p = base
    for x in src:
        if isinstance(x, str) and x.endswith(':'): pos[x[:-1]] = p
        else: p += 2
    out = b''; p = base
    for x in src:
        if isinstance(x, str):
            if x.endswith(':'): continue
            out += bytes.fromhex(x)
        else:
            op, t = x; d = ((pos[t] if isinstance(t, str) else t) - p - 4) >> 1
            if op == 'bra': assert -2048 <= d < 2048; w = 0xA000 | d & 0xFFF
            else: assert -128 <= d < 128, (op, t, d); w = {'bf': 0x8B00, 'bt': 0x8900, 'bfs': 0x8F00}[op] | d & 0xFF
            out += w.to_bytes(2, 'big')
        p += 2
    return out


def code(a):
    """a = 원본 1장의 0x0603F954 에 해당하는 주소"""
    top = a - 8; full = a + 0x6C; half = a + 0xB0; end = a + 0xF8
    A = asm([('bfs', 'h'), '649c', '65a0', 'e210', '655c', '3523', ('bf', 'one'), 'e11f', '3517', ('bt', 'one'),
             '6ea4', '6eec', '60a4', '4e18', '9325', '600c', '3e0c', ('bra', 'chk'), '3e38',
             'one:', '6ea4', '6eec', 'chk:', '2ee8', ('bt', 'term'), '60e3', '8803', ('bf', 'n3'), ('bra', top), '6b83',
             'n3:', '8804', ('bf', 'n4'), ('bra', top), 'eb02',
             'n4:', '8805', ('bf', full), 'ee20', '63d3', '730f', '343c', ('bra', half), '2480',      # 05 = 빈칸 글자를 반각(1)으로
             'h:', '6ea4', '6eec', '2ee8', ('bfs', full), '6b83', 'term:', '63d3', '730f', '343c', ('bra', end), '24c0', '0009'], a - 4)
    b = a + 0x1FE
    s = ['t:', '6144', '611c', '6013', '8803', ('bf', 'n3'), ('bra', 't'), '65d3', 'n3:', '8804', ('bf', 'n4'), ('bra', 't'), '65c3',
         'n4:', '2118', ('bt', b + 0x3E), '8805', ('bts', 't'), '7601', '605c', '8802', ('bf', 't'), '31b3', ('bfs', 't'), '7601',
         'e31f', '3137', ('bt', 't'), ('bra', 't'), '7401', '0009', '0009', '0009', '0009']
    i = s.index(('bts', 't')); n = sum(1 for x in s[:i] if not (isinstance(x, str) and x.endswith(':')))
    s[i] = (0x8D00 | (-(n * 2) - 4 >> 1) & 0xFF).to_bytes(2, 'big').hex()
    B = asm(s, b)
    return A, B


OLD_A = bytes.fromhex('8f24649c65a0e210655c35238b0ce11f351789096ea46eec60a44e189325600cc9ff3e0ca0043e3860a4600c9e1c2e0961ed2118891265ed605388038b01afdd6b83605388048b13afd8eb0260a4600c9e0a2e0961ed21188f0a6b8363d3730f343ca04b24c0')
OLD_B = bytes.fromhex('60409723600c2709617d601388038f027401aff565d3601388048b01aff065c3677d2778890b605c88028fe9760131b38fe67601e31f313789e2afe17401')


def program(d):
    A, B = code(0x0603F954)                          # 전부 상대 분기라 자리와 무관(0F00 상수도 같은 거리)
    assert len(A) == len(OLD_A) and len(B) == len(OLD_B), (len(A), len(OLD_A), len(B), len(OLD_B))
    if d.count(A) == 1 and d.count(B) == 1: return d, False
    assert d.count(OLD_A) == 1 and d.count(OLD_B) == 1, '전투 글 찍기 코드가 다름'
    i = d.index(OLD_A); assert d.index(OLD_B) == i + 0x202
    return d.replace(OLD_A, A).replace(OLD_B, B), True


def width(s): return sum(1 if sm or c == NB else 2 for c, b, sm in [(c, b, sm) for c, b, sm in scan(s)[0] if c >= 16 or c == NB])


def texts(orig, cur):
    """전투 묶음의 넘치는 설명 → 띄어쓰기를 05 로. (새 바이트, 고친 수, 최대 폭)"""
    off, ln = T.locate(orig); out = bytearray(cur); n = mx = 0
    hdr = [int.from_bytes(cur[off + i * 4:off + i * 4 + 4], 'big') for i in range(9)]; assert hdr[0] == 0x24
    for k in (4, 7, 8):
        z = hdr[k + 1] if k < 8 else ln; p = off + hdr[k]
        for x in T.fw_split(bytes(cur[off + hdr[k]:off + z])):
            if width(x) > BOX:
                y = b''.join(bytes([NB]) if c == 0x20 and not sm else b for c, b, sm in scan(x)[0]); assert len(x) == len(y)
                assert width(y) <= BOX + 1, (x.hex(), width(y)); HALF.update([y] if width(y) > BOX else [])     # 반 칸 넘는 둘(끝이 」 / 짐)은 획이 틀 안에서 끝남
                out[p:p + len(x)] = y; n += 1; x = y
            mx = max(mx, width(x)); p += len(x) + 1
    return bytes(out), n, mx


def main(od, bd):
    p = os.path.join(bd, 'BATLE_BATLE.BIN'); d, ch = program(open(p, 'rb').read()); open(p, 'wb').write(d); N = []
    for f in sorted(os.listdir(bd)):
        if not f.endswith('.BBG') or not os.path.exists(os.path.join(od, f)): continue
        o = open(os.path.join(od, f), 'rb').read()
        if T.LEADER_SIG not in o: continue
        q = os.path.join(bd, f); b, n, mx = texts(o, open(q, 'rb').read()); open(q, 'wb').write(b); N.append((n, mx))
    print('전투 설명 반각 띄어쓰기: 코드', '고침' if ch else '이미', '묶음', len(N), '고친 설명', sum(n for n, _ in N), '최대 폭', max(m for _, m in N), '/', BOX, '반 칸 넘는 문장', len(HALF)); assert len(HALF) <= 2, HALF


if __name__ == '__main__': main(*sys.argv[1:3])
