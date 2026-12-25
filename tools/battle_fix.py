"""전투 추가 고침 (본편·뮤지엄 공용): python tools/battle_fix.py <원본 폴더> <빌드 폴더>
 1) 말풍선 キャンセル·カウンター, 봉인 표시 두 개 → 한글 (fx_labels.py) — 모든 BBG 의 넷째 구역 셋째 묶음
 2) «선제공격»·«기습당했다!» 알림의 고정 x 좌표(원문 길이 기준 136·116)를 한글 길이에 맞춤 — BATLE.BIN
 여러 번 돌려도 결과가 같다(BBG 는 원본 스트림 또는 우리 스트림을 찾아 바꾼다)."""
import sys, os, glob, struct
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '..', 'port', 'tools')]
import gsprite as G, gsprite_comp as GC, fx_labels as F
SKIP = ('BATLE_B108.BBG', 'BATLE_BTEST.BBG')                    # 구버전 묶음 — 글자 그림이 없다(눈으로 확인)
SIG = 39888                                                       # 풀린 크기
def section(b):
    """머리 BE32: 첫 구역 → 그 안 여덟째 = 그림 구역(BE32 ×4 묶음 위치) → 셋째 묶음"""
    a = struct.unpack_from('>I', b, 0)[0]; s = a + struct.unpack_from('>I', b, a + 28)[0]
    o = struct.unpack_from('>4I', b, s); assert o[0] == 16, hex(s); return s + o[2], s + o[3]
CACHE = {}
def stream(src):
    if src not in CACHE:
        i = {}; d, mode, lut, rl = G.decompress(src + b'\0' * 8, 0, limit=0x20000, info=i); assert len(d) == SIG, len(d); n = F.draw(d); room = len(src)
        ok = [s for s in (GC.compress(n, lut, mode, q) for q in dict.fromkeys((rl, 6, 5, 4, 7, 3, 8))) if G.decompress(s + b'\0' * 8, 0, limit=0x20000)[0] == n]
        s = min(ok, key=len); print('말풍선 묶음', i['end'], '→', len(s), '자리', room)
        if len(s) > room:
            import importlib.util; q = importlib.util.spec_from_file_location('bg', os.path.join(os.path.dirname(G.__file__), 'build_battle_gfx.py')); m = importlib.util.module_from_spec(q); q.loader.exec_module(m)
            t = m.fit_table(n, lut, mode, rl, room); s = GC.compress(n, t, mode, rl)
        assert len(s) <= room and G.decompress(s + b'\0' * 8, 0, limit=0x20000)[0] == n
        CACHE[src] = s + b'\0' * (room - len(s))
    return CACHE[src]
def xpos(o, b):
    """mov #116,r7(기습) → mov.w @(채움 칸) = 130 · 문자 풀 136(선제) → 145"""
    p = o.find(bytes.fromhex('e344')); hit = []
    while p >= 0:
        if o[p + 8:p + 10] == b'\xe7\x74': hit.append(p + 8)
        p = o.find(bytes.fromhex('e344'), p + 2)
    assert len(hit) == 1, hit; p = hit[0]; w = lambda x: o[x] << 8 | o[x + 1]
    q = p
    while w(q) != 0xE343: q -= 2
    while w(q) >> 8 != 0x97: q += 2
    l1 = q + 4 + (w(q) & 255) * 2; assert q < p and w(l1) == 136, hex(l1)
    l2 = next(x for x in range(l1, l1 + 8, 2) if w(x) == 0xFFFF and w(x - 2) == 0xFF and x % 4 == 2)   # 정렬용 빈 칸
    use = [x for x in range(max(0, l2 - 0x202), l2, 2) if w(x) >> 12 == 9 and x + 4 + (w(x) & 255) * 2 in (l1, l2)]; assert use == [q], [hex(x) for x in use]
    k = (l2 - p - 4) // 2; assert 0 < k < 256
    for x, v in ((p, 0x9700 | k), (l1, 145), (l2, 130)):
        assert b[x:x + 2] in (o[x:x + 2], struct.pack('>H', v)), hex(x); struct.pack_into('>H', b, x, v)
    print('알림 좌표', hex(p), hex(l1), hex(l2))
def run(D, W):
    n = 0; no = []
    for f in sorted(glob.glob(D + '/*.BBG')):
        o = open(f, 'rb').read(); a, z = section(o); t = os.path.join(W, os.path.basename(f)); b = bytearray(open(t if os.path.exists(t) else f, 'rb').read())
        if os.path.basename(f) in SKIP: no.append(os.path.basename(f)); continue
        s = stream(o[a:z]); assert len(b) == len(o) and bytes(b[a:z]) in (o[a:z], s), f
        b[a:z] = s; open(t, 'wb').write(b); n += 1
    f = '/BATLE_BATLE.BIN'; b = bytearray(open(W + f, 'rb').read()); xpos(open(D + f, 'rb').read(), b); open(W + f, 'wb').write(b); print(W, 'BBG', n, '글자 없는 파일', no)
if __name__ == '__main__': run(*sys.argv[1:3])
