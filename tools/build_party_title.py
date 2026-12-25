# -*- coding: utf-8 -*-
"""타이틀 메뉴 «본편 데이터로 시작» 시험판 (2026-12-26). work/build(완성 빌드) 바탕으로 TITLE.BIN·SVLD.BIN 두 파일만 바꿔
work/party_title 에 만든다. F:·work/build 는 건드리지 않는다.   python tools/build_party_title.py [--iso]
  타이틀: 셋째 줄을 고르면 신호(SIG=1)를 남기고 «이어서 하기»(결과 13)로 간다. 첫 줄·둘째 줄을 고르면 신호를 지운다(0xFF).
  목록(SVLD): 시작할 때 신호가 1 이면 세이브 이름 앞머리를 GRANDIA_ 로, FIELD 의 «세이브 풀기» 주소를 우리 함수로 바꾼다.
  우리 함수: 동료 8명의 레벨·경험치·능력치·숙련을 옮기고 지도 E800(새 시작 방)으로 보낸다.
  돈(세이브 0xB0 → 상태 +4)도 옮긴다.
  기술 습득 표(기술마다 동료 비트 128B, 세이브 0xB8 → 상태 +0x50C)도 옮긴다(기술 번호·이름은 두 게임이 같다).
  TABLE 이 있으면 장비 6칸(대응이 있는 것만 갈아 끼움)과 소지품·보관함 가운데 장비·장신구도 옮긴다(소지품이 꽉 차면 보관함으로). 갈아 끼워 빠진 뮤지엄 시작 장비는 소지품 빈칸으로."""
import os, shutil, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); sys.path[:0] = ['tools']
from sh2asm_txt import assemble
T = 'work/party_title'; B = T + '/build'; TB = 0x0602C000; SB = 0x060B2000
SIG = 0x0600CAB5          # 상주 프로그램 이름표 «LOGO.BIN\0» 뒤 채움 바이트(아무도 안 읽음, 평소 0xFF)
TBLOB = 0x06080000        # 타이틀 때 비어 있는 고속 램
HOOK = 0x0602B800         # 상주 파일 목록표(0x06029A00~0x0602A990) 뒤, 모듈 적재 자리(0x0602C000) 앞. ⛔0x060B0000~0x060D0000 은 목록을 닫을 때 01FF 로 채워진다(첫 시험판 크래시)
VPIC = 0x25C79000         # VDP1 에서 타이틀이 안 쓰는 자리(켤 때 무늬 그대로)
TEXT = '본편 데이터로 시작'
TABLE = b''               # 장비 번호 변환표(본편 → 뮤지엄, 512×u16, 0 = 옮기지 않음). build_equip 이 채운다. 비면 장비는 그대로 둠
def asm(t, base): b = assemble(t, base); return b + b'\0' * (-len(b) % 4)
def jump(at, to):         # 4 의 배수 주소에 둘 12바이트짜리 뛰기
    assert at % 4 == 0; return bytes.fromhex('d001402b00090009') + struct.pack('>I', to)
def picture():
    sys.path.insert(0, 'tools'); import build_title_gfx as G, aatext
    dat = open('work/build/BIN_TTL.DAT', 'rb').read(); s4 = struct.unpack_from('>I', dat, 16)[0]; pal = []
    for i in range(256): v = struct.unpack_from('>H', dat, s4 + i * 2)[0]; pal.append(((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3))
    R = [0x01, 0x1a, 0x12, 0x13, 0x11, 0x18, 0x15, 0x14, 0x1d, 0x19, 0x17, 0x16, 0x1b, 0x1c, 0x10]; white = G.nearest(pal, (248,) * 3, R)
    for size in range(16, 8, -1):
        cov, (tw, th) = aatext.coverage(TEXT, G.FONT_B, size, 128, 16, [0], fit=(0, 0, 127, 15))
        if tw <= 118 and th <= 13: break
    b = bytes(aatext.compose_over([(aatext.shift(cov[0], 1, 1), pal[0x12]), (cov[0], pal[white])], 128, 16, pal, R, bg=lambda x, y: (140,) * 3, base=bytes(2048), thr=0.3))
    print('그림', TEXT, '크기', size, tw, th); return b, pal
MENU = '''
input:
 mov.l @r13,r2
 mov.w @r2,r0
 extu.w r0,r0
 mov.l #prev,r1
 mov.w @r1,r2
 mov.w r0,@r1
 not r2,r2
 and r2,r0
 mov r0,r4
 mov.b @r14,r3
 mov.l #0x1000,r2
 tst r2,r4
 bt noup
 tst r3,r3
 bt noup
 add #-1,r3
 bra checkskip
 mov #-1,r5
noup:
 mov.l #0x2000,r2
 tst r2,r4
 bt indone
 mov r3,r0
 cmp/eq #2,r0
 bt indone
 add #1,r3
 mov #1,r5
checkskip:
 mov r3,r0
 cmp/eq #1,r0
 bf set
 mov.l #0x06038EEB,r2
 mov.b @r2,r0
 cmp/eq #1,r0
 bt set
 add r5,r3
set:
 mov.b r3,@r14
 mov.l #0x0602FC4A,r1
 mov.l #0xFF,r5
 jsr @r1
 mov #4,r4
indone:
 mov.l #0x06031150,r0
 jmp @r0
 nop
decide:
 mov.b @r14,r0
 mov #-1,r3
 mov #13,r2
 cmp/eq #2,r0
 bf d1
 bra dset
 mov #1,r3
d1:
 cmp/eq #1,r0
 bt dset
 mov #12,r2
 mov.l #0x06038EEB,r1
 mov.b @r1,r1
 tst r1,r1
 bf dset
 mov #16,r2
dset:
 mov.l #0x0600CAB5,r1
 mov.b r3,@r1
 mov.l #0x060376C8,r1
 mov.l r2,@r1
 mov.l #0x0603118C,r0
 jmp @r0
 nop
draw:
 mov.l #pic,r1
 mov.l #0x25C79000,r2
 mov.l #512,r3
cp:
 mov.l @r1+,r0
 mov.l r0,@r2
 add #4,r2
 dt r3
 bf cp
 mov #16,r3
 mov #96,r2
 mov.l r3,@-r15
 mov.l r2,@-r15
 mov.l #0x25C06580,r4
 mov #1,r5
 mov.l #128,r6
 mov.l #140,r7
 jsr @r11
 nop
 add #8,r15
 mov.l #0x25C06B80,r4
 mov.l #0x06038EEB,r1
 mov.b @r1,r0
 cmp/eq #1,r0
 bt d2
 mov.l #0x25C07180,r4
d2:
 mov #16,r3
 mov #96,r2
 mov.l r3,@-r15
 mov.l r2,@-r15
 mov #1,r5
 mov.l #128,r6
 mov.l #160,r7
 jsr @r11
 nop
 add #8,r15
 mov #16,r3
 mov.l #128,r2
 mov.l r3,@-r15
 mov.l r2,@-r15
 mov.l #0x25C79000,r4
 mov #1,r5
 mov.l #112,r6
 mov.l #180,r7
 jsr @r11
 nop
 mov.l #0x060313DC,r0
 jmp @r0
 nop
swing:
 mov.w @r14,r0
 mov.l #136,r1
 sub r1,r0
 mov #20,r1
sw1:
 cmp/ge r1,r0
 bf sw2
 sub r1,r0
 bra sw1
 nop
sw2:
 cmp/pz r0
 bt sw3
 mov #0,r0
sw3:
 mov #10,r2
 mov r0,r10
 cmp/gt r2,r10
 bf sw4
 sub r10,r1
 mov r1,r10
sw4:
 mov.w @r14,r0
 mov.l #156,r1
 sub r1,r0
 cmp/pl r0
 bf sw5
 shlr r0
 add r0,r10
 shlr r0
 add r0,r10
sw5:
 mov.b @r4,r2
 mov.l #0x0603147E,r0
 jmp @r0
 nop
'''
def labels(t, base, names):
    """라벨 주소: 앞에 라벨 값을 .long 으로 붙여 뽑는다(코드 길이는 그대로)"""
    b = assemble(t + '\n nop\n' * (len([l for l in t.split('\n') if l.strip() and not l.strip().endswith(':')]) % 2) + '\n'.join(' .long ' + n for n in names), base)
    return b
def title(s, pic):
    assert TB + len(s) == 0x060376C8 == struct.unpack_from('>I', s, 0x6036D0C - TB)[0]
    names = ['input', 'decide', 'draw', 'swing']
    # 블롭 = [라벨 표 4개][코드][변수 prev][그림]
    head = '\n'.join(' .long ' + n for n in names) + MENU
    n = len(assemble(head.replace('#prev', '#1').replace('#pic', '#2'), TBLOB)); n += -n % 4
    code = asm(head.replace('#prev', '#%d' % (TBLOB + n)).replace('#pic', '#%d' % (TBLOB + n + 4)), TBLOB); assert len(code) == n
    blob = code + b'\xff\xff\0\0' + pic; ad = dict(zip(names, struct.unpack('>4I', code[:16])))
    A = 0x060376C8; W = lambda src: asm('''
 mov.l #%d,r1
 mov.l #%d,r2
 mov.l #%d,r3
l:
 mov.l @r1+,r0
 mov.l r0,@r2
 add #4,r2
 dt r3
 bf l
 mov.l #0x0602C018,r0
 jmp @r0
 nop
''' % (src, TBLOB, len(blob) // 4), A)
    w = W(A + len(W(0))); a = bytearray(s)
    def put(at, new, old): o = at - TB; assert a[o:o + len(old)] == old, hex(at); a[o:o + len(new)] = new
    put(TB, struct.pack('>I', A), struct.pack('>I', 0x0602C018))
    put(0x0603110C, jump(0x0603110C, ad['input']), bytes.fromhex('6231622d'))
    put(0x06031168, jump(0x06031168, ad['decide']), bytes.fromhex('63e02338'))
    put(0x060313A0, jump(0x060313A0, ad['draw']), bytes.fromhex('973dee10'))
    put(0x06031464, jump(0x06031464, ad['swing']), bytes.fromhex('63e1633d'))
    put(0x0603134A, bytes.fromhex('a013'), bytes.fromhex('8b13'))                      # 메뉴 줄이 날아드는 연출 건너뜀(자리가 달라짐)
    put(0x060313EE, bytes.fromhex('4608'), bytes.fromhex('4600')); put(0x060313F4, bytes.fromhex('0009'), bytes.fromhex('4600'))   # 줄 간격 24 → 20
    put(0x06031422, bytes.fromhex('0088'), bytes.fromhex('0094'))                      # 커서 첫 줄 148 → 136
    return bytes(a) + w + blob, ad, blob
EQUIP = '''
 mov.l r7,@-r15
 mov.l r10,@-r15
 mov.l r11,@-r15
 mov.l r12,@-r15
 mov.l r13,@-r15
 mov.l r14,@-r15
 add #-12,r15
 mov.l #%d,r10
 mov r5,r12
 add #0x58,r12
 mov r12,r11
 add #24,r11
 mov #5,r1
 mov #0,r14
 cmp/gt r1,r7
 bt own
 mov #1,r14
 mov r12,r1
 mov #0,r0
 mov #12,r3
q0:
 mov.w r0,@r1
 add #2,r1
 dt r3
 bf q0
own:
 mov r6,r1
 add #0x4C,r1
 mov r5,r2
 add #0x4C,r2
 mov r15,r9
 mov #6,r3
q1:
 bsr conv
 nop
 mov.w @r2,r4
 mov #0,r7
 tst r14,r14
 bf q3
 tst r0,r0
 bt q4
 mov r4,r7
q3:
 mov.w r0,@r2
q4:
 mov.w r7,@r9
 add #2,r9
 add #2,r2
 dt r3
 bf q1
 mov r6,r1
 add #0x58,r1
 mov #12,r3
q5:
 bsr conv
 nop
 bsr put
 nop
 dt r3
 bf q5
 mov r15,r1
 mov #6,r3
q6:
 mov.w @r1+,r0
 bsr put
 nop
 dt r3
 bf q6
 bra q9
 nop
conv:
 mov.w @r1+,r0
 extu.w r0,r0
 mov.l #0x1FF,r4
 cmp/hi r4,r0
 bf c1
 mov #0,r0
c1:
 shll r0
 mov.w @(r0,r10),r0
 rts
 nop
put:
 tst r0,r0
 bt p9
p1:
 cmp/hs r11,r12
 bt p5
 mov.w @r12+,r4
 tst r4,r4
 bf p1
 mov r12,r4
 add #-2,r4
 mov.w r0,@r4
p9:
 rts
 nop
p5:
 mov.l #0x060221BF,r4
 mov.b @(r0,r4),r2
 extu.b r2,r2
 mov #99,r7
 cmp/ge r7,r2
 bt p9
 add #1,r2
 mov.b r2,@(r0,r4)
 rts
 nop
q9:
 add #12,r15
 mov.l @r15+,r14
 mov.l @r15+,r13
 mov.l @r15+,r12
 mov.l @r15+,r11
 mov.l @r15+,r10
 mov.l @r15+,r7
'''
# 보관함(상점 «맡기기»): 0x060221C0 + (번호-1) 에 개수 1바이트(최대 99) = 세이브 0x9D0. 앞 단계 뒤 r6 = 세이브+0x138
STORE = '''
 mov.l #0x898,r0
 add r0,r6
 mov.l #%d,r1
 add #2,r1
 mov.l #0x060221BF,r5
 mov.l #511,r7
s1:
 mov.b @r6+,r3
 mov.w @r1+,r0
 extu.b r3,r3
 tst r3,r3
 bt s9
 tst r0,r0
 bt s9
 mov.b @(r0,r5),r2
 extu.b r2,r2
 add r2,r3
 mov #99,r2
 cmp/gt r2,r3
 bf s8
 mov r2,r3
s8:
 mov.b r3,@(r0,r5)
s9:
 dt r7
 bf s1
'''
def hook():
    if not TABLE: return asm(HK.replace(';EQUIP', '').replace(';STORE', ''), HOOK)
    f = lambda at: asm(HK.replace(';EQUIP\n', EQUIP % at).replace(';STORE\n', STORE % at), HOOK); at = HOOK + len(f(HOOK)); b = f(at) + TABLE; assert HOOK + len(b) <= 0x0602C000, hex(HOOK + len(b)); return b
HK = '''
 mov.l r8,@-r15
 mov.l r9,@-r15
 sts.l pr,@-r15
 mov.l #0x0600CAB5,r1
 mov #-1,r2
 mov.b r2,@r1
 mov.l #0x06040318,r1
 mov.l #0x06057F9C,r2
 mov.l r2,@r1
 mov.l #0x060BD218,r1
 mov.l #0x4752414E,r2
 mov.l r2,@r1
 mov.l #0x5F444D5F,r2
 mov.l r2,@(4,r1)
 mov.l #0x06021DC0,r1
 mov #0,r0
 mov.l #0x180,r2
z:
 mov.l r0,@r1
 add #4,r1
 dt r2
 bf z
 mov.l #0x06071EB8,r8
 mov.l @r8,r8
 mov.l #0x5B7,r0
 mov.l #0xFF,r1
 mov.b r1,@(r0,r8)
 mov.l #0xB0,r0
 mov.l @(r0,r4),r1
 mov.l r1,@(4,r8)
 mov.l #0x10C,r5
 add r8,r5
 mov.l #0x210,r6
 add r4,r6
 mov #8,r7
c:
 mov.w @(2,r6),r0
 tst r0,r0
 bf n0
 bra n
 nop
n0:
 mov r5,r1
 mov r6,r2
 add #2,r1
 add #2,r2
 mov #37,r3
w:
 mov.w @r2+,r0
 mov.w r0,@r1
 add #2,r1
 dt r3
 bf w
 mov.w @(10,r6),r0
 extu.w r0,r1
 mov.w @(12,r6),r0
 extu.w r0,r0
 cmp/hs r1,r0
 bt m
 mov r1,r0
m:
 mov.w r0,@(10,r5)
 mov.w r0,@(12,r5)
;EQUIP
n:
 mov.l #0x80,r0
 add r0,r5
 add r0,r6
 dt r7
 bt n1
 bra c
 nop
n1:
 mov.l #0xFFFFFAA8,r0
 add r0,r6
 mov #32,r3
k:
 mov.l @r6+,r0
 mov.l r0,@r5
 add #4,r5
 dt r3
 bf k
;STORE
 mov.l #0x0603F16C,r0
 jsr @r0
 nop
 mov.l #0xE800,r4
 mov.l #0xFFFF,r5
 mov #1,r6
 mov #16,r7
 mov.l #0x06041C48,r0
 jsr @r0
 nop
 lds.l @r15+,pr
 mov.l @r15+,r9
 rts
 mov.l @r15+,r8
'''
def svld(s):
    A = SB + len(s); assert A == 0x060BD974 and struct.unpack_from('>I', s, 0)[0] == 0x060B877C and s[0xB218:0xB220] == b'GRAN_DM_'
    hk = hook(); W = lambda src: asm('''
 mov.l #0x06040318,r1
 mov.l #0x06057F9C,r2
 mov.l r2,@r1
 mov.l #0x0600CAB5,r1
 mov.b @r1,r0
 cmp/eq #1,r0
 bf o
 mov.l #0x0602B800,r2
 mov.l r2,@r1
 mov.l #%d,r3
 mov.l #%d,r5
l:
 mov.l @r3+,r0
 mov.l r0,@r2
 add #4,r2
 dt r5
 bf l
 mov.l #0x060BD218,r1
 mov.l #0x4752414E,r2
 mov.l r2,@r1
 mov.l #0x4449415F,r2
 mov.l r2,@(4,r1)
o:
 mov.l #0x060B877C,r0
 jmp @r0
 nop
'''.replace(' mov.l #0x0602B800,r2\n mov.l r2,@r1\n', ' mov.l #0x0602B800,r2\n mov.l #0x06040318,r1\n mov.l r2,@r1\n') % (src, len(hk) // 4), A)
    w = W(A + len(W(0))); return struct.pack('>I', A) + s[4:] + w + hk, hk
def build():
    pic, pal = picture(); t0 = open('work/savestudy/dm_TITLE.BIN', 'rb').read(); s0 = open('work/build/FIELD_SVLD.BIN', 'rb').read()
    t, ad, blob = title(t0, pic); s, hk = svld(s0); print('타이틀', len(t0), '→', len(t), {k: hex(v) for k, v in ad.items()}, '블롭', len(blob), '목록', len(s0), '→', len(s), '함수', len(hk)); return t, s, pic, pal, blob, ad
if __name__ == '__main__':
    t, s, *_ = build()
    if os.path.exists(B): shutil.rmtree('work/party_title/build')
    shutil.copytree('work/build', B); open(B + '/BIN_TITLE.BIN', 'wb').write(t); open(B + '/FIELD_SVLD.BIN', 'wb').write(s)
    if '--iso' in sys.argv:
        import build_iso as BI
        BI.BUILD = B; BI.DSTDIR = T + '/out'; BI.XDELTA = 'x'; sys.argv = ['x']; BI.main()
