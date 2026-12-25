"""build_party_title 산출물을 실제 램 덤프 위에서 흉내 내 검사"""
import sys, struct; sys.path[:0] = ['tools', 'tools']; sys.stdout.reconfigure(encoding='utf-8')
import build_party_title as P, sh2sim as S
from PIL import Image
D = 'C:/claude/project/grandia-kr-patch/work/mem/'
t, s, pic, pal, blob, ad = P.build(); STOP = 0x06001000
def load(name):
    m = S.Mem(); h = m.add(0x06000000, 0x100000, open(D + name + '/WorkRAMH.bin', 'rb').read()); l = m.add(0x200000, 0x100000, open(D + name + '/WorkRAML.bin', 'rb').read()); return m, h, l
# --- 타이틀
m, h, l = load('dm_title'); v = m.add(0x05C00000, 0x80000, open(D + 'dm_title/VDP1_VRAM.bin', 'rb').read()); orig = bytes(h)
assert not any(h[0x80000:0x80000 + len(blob)]); h[0x2C000:0x2C000 + len(t)] = t
R = lambda: [0] * 15 + [0x060F0000]
r, n = S.run(m, m.r32(0x0602C000), R(), stop=STOP); assert bytes(h[0x80000:0x80000 + len(blob)]) == blob; bss = struct.unpack_from('>I', t, 0x6036D10 - P.TB)[0]
assert not any(h[0x376C8:bss - 0x6000000]); print('첫 함수: 블롭 복사 일치, BSS 0, 명령', n)
code = bytes(h[0x2C000:0x376C8]); h[0x376C8:0x3BDDC] = orig[0x376C8:0x3BDDC]        # 화면 떠 있을 때의 변수로
PAD = m.r32(0x06037138); snd = []
def step(pad):
    """상태 5 한 프레임(0x06031108 → 그리기 → 결정까지), 끝 0x0603122A"""
    m.w16(PAD, pad); m.w16(0x060376F0, 0); r = R(); r[8] = 1; r[13] = 0x06037138; r[9] = 0x060371C4
    S.run(m, 0x06031108, r, stop=0x0603122A, calls={0x0602FC4A: lambda r, mm: snd.append(r[4])}); return h[0x371C0]
def cmds(): return [struct.unpack_from('>16H', h, 0x37880 + i * 32) for i in range(m.r16(0x060376F0))]
def shot(): return [(hex(c[4] * 8), c[6], c[7], c[5] >> 8 << 3, c[5] & 255) for c in cmds()]
for saves in (1, 0):
    h[0x38EEB] = saves; h[0x371C0] = saves; path = []
    for pad in (0, 0x1000, 0x1000, 0, 0x2000, 0x2000, 0x2000, 0, 0x2000, 0, 0x2000, 0, 0x1000, 0, 0x1000, 0, 0x1000): path.append(step(pad))
    print('세이브', saves, '커서 흐름', path)
    for cur in (0, 1, 2):
        if cur == 1 and not saves: continue
        h[0x371C0] = cur; h[0xCAB5] = 0x55; 
        for _ in range(30): step(0)
        y = m.r16(0x060371AA); a = shot(); step(0x200); print(' 커서', cur, 'y', y, '결과', m.r32(0x060376C8), '신호', hex(h[0xCAB5]), '상태', h[0x371C4], a if saves or cur == 0 else '')
        assert m.r32(0x060376C8) == ((12 if saves else 16), 13, 13)[cur] and h[0xCAB5] == (255, 255, 1)[cur] and y == 136 + 20 * cur
h[0x38EEB] = 1; h[0x371C0] = 0; [step(0) for _ in range(30)]; h[0x371C0] = 2; mv = []
for _ in range(14): step(0); mv.append((m.r16(0x060371AA), shot()[3][1]))
print('커서 이동(y, 왼쪽 커서 x)', mv)
assert bytes(v[0x79000:0x79800]) == pic
def render(name):
    im = Image.new('RGB', (352, 224), (20, 24, 60))
    for c in cmds():
        a, w, hh, x, y = c[4] * 8, c[5] >> 8 << 3, c[5] & 255, S.s16(c[6]), S.s16(c[7])
        for j in range(hh):
            for i in range(w):
                p = v[a + j * w + i]
                if p and 0 <= x + i < 352 and 0 <= y + j < 224: im.putpixel((x + i, y + j), pal[p] if c[3] >> 8 in (1,) else (120, 120, 120))
    import os; os.makedirs('미리보기', exist_ok=True); im.crop((60, 100, 300, 224)).resize((960, 496), 0).save('미리보기/' + name)
[step(0) for _ in range(30)]; render('타이틀_메뉴_셋째줄.png')
# --- 목록 모듈 + 옮기기
sav = open('work/savestudy/b16.state_GRANDIA_001.sav', 'rb').read()
for sig in (0xFF, 1):
    m, h, l = load('dm_savestudy'); o0 = bytes(h); h[0xB2000:0xB2000 + len(s)] = s; h[0xCAB5] = sig; hk = m.r32(0x06040318); assert hk == 0x06057F9C
    r, n = S.run(m, m.r32(0x060B2000), R(), stop=STOP); print('신호', hex(sig), '앞머리', bytes(h[0xBD218:0xBD221]), '푸는 함수', hex(m.r32(0x06040318)))
    assert not any(h[0xBD974:0xC02BC])
# 게임은 목록을 닫을 때 0x060B0000~0x060D0000 을 01FF 로 채운다(첫 시험판 크래시 원인) → 그 뒤에도 함수가 온전해야 한다
hk = P.asm(P.HK, P.HOOK); assert not any(o0[P.HOOK - 0x6000000 - 32:0x2C000]) and P.HOOK + len(hk) <= 0x0602C000
h[0xB0000:0xD0000] = b'\x01\xff' * 0x10000; assert bytes(h[P.HOOK - 0x6000000:][:len(hk)]) == hk; print('목록 닫은 뒤에도 함수 온전', len(hk))
l[0xFF400:0xFFFE0] = sav; b4 = bytes(h); call = []
r = R(); r[4] = 0x2FF400; r[8:15] = [0x111 * i for i in range(8, 15)]; res, n = S.run(m, m.r32(0x06040318), r, stop=STOP, calls={0x06041C48: lambda r, mm: call.append([hex(x) for x in r[4:8]])})
assert res[8:15] == r[8:15] and res[15] == 0x060F0000 and call == [['0xe800', '0xffff', '0x1', '0x10']] and h[0xCAB5] == 0xFF and m.r32(0x06040318) == 0x06057F9C and bytes(h[0xBD218:0xBD220]) == b'GRAN_DM_'
ST = 0xEDD0
for c in range(8):
    a, d, src = h[ST + 0x10C + c * 128:][:128], b4[ST + 0x10C + c * 128:][:128], sav[0x210 + c * 128:][:128]
    assert a[:2] == d[:2] and a[0x4C:] == d[0x4C:] and a[2:10] == src[2:10] and a[14:0x4C] == src[14:0x4C]; print('동료', c + 1, '레벨', d[3], '→', a[3], 'HP', struct.unpack_from('>2H', a, 10))
assert bytes(h[ST + 0x50C:ST + 0x58C]) == sav[0xB8:0x138]
ok = set(range(0xCAB5, 0xCAB6)) | set(range(0x21DC0, 0x223C0)) | {ST + 0x5B7} | set(range(0xBD218, 0xBD220)) | set(range(0x40318, 0x4031C)) | set(range(ST + 0x10C, ST + 0x58C)) | set(range(0xEFF00, 0xF0000))
assert h[ST + 4:ST + 8] == sav[0xB0:0xB4]; ok |= set(range(ST + 4, ST + 10)); bad = [hex(0x6000000 + i) for i in range(len(b4)) if h[i] != b4[i] and i not in ok]; print('다른 곳이 바뀐 바이트', bad[:10], '명령', n); assert not bad
print('✅ 모두 통과')
