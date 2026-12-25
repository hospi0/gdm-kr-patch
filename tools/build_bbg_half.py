# -*- coding: utf-8 -*-
r"""전투 BBG 9구역 글 묶음 — 반각 이름 한글화(8×8 한글 훅용 2바이트) + 전각 이름 온전히 (2026-10-16).

  구역 0 명령(반각)·1 기술·마법(반각)·5 도구(반각) → half_ko.encode(work/trans/half_names.tsv)
  구역 3 기술·마법(전각, 시전 띠)·6 도구(전각) → bintext.encode(같은 번역) — 예전 바이트 칸 축약(플레아 등)을 풀고 온전한 이름
  짝 맞추기 = «원본» 구역 3·6 의 전각 원문(순번 1:1, 구역 1↔3 128개, 5↔6 512개). 구역 0 은 반각 원문 해독으로.
  묶음 전체 길이는 고정(게임이 LWRAM 고정 자리로 복사) — 구역 경계는 머리표를 다시 쓰고, 남는 자리는 묶음 끝에 0.
  나머지 구역(2·4·7·8)은 지금 빌드(build_batle 등 결과) 그대로. 묶음 밖 바이트 불변.
  build_all: build_battle_gfx(BBG 이름표) **뒤**.
  python tools/build_bbg_half.py [--dry]
"""
import csv
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import bbg_text as T
import bintext as B
import half_ko as K
from runs_build import load_maps

_, KO = load_maps()
_one = os.path.join(ROOT, 'work', 'trans', 'kocodes_one.tsv')      # 묶음 글에서만 쓰는 1바이트 사본 글자(font_apply 가 같은 모양을 그려 둔다)
if os.path.exists(_one): KO = {**KO, **{b: int(a, 16) for a, b in (l.rstrip('\n').split('\t') for l in open(_one, encoding='utf-8'))}}


def names():
    m = {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'work', 'trans', 'half_names.tsv'), encoding='utf-8'), delimiter='\t'):
        m[r['원문']] = r['번역']
    return m


def H(t):
    """반각용: 반각 글꼴에 없는 『』！ 정리(원래 반각도 괄호 없이 `おうえんガンバ` 꼴)"""
    return K.encode(t.replace('『', ' ').replace('』', '').replace('！', '!'))


def half_decode_ko(bs):
    """우리가 넣은 반각(한글 2바이트 + ASCII) → 글 (검산용)"""
    syl = K.syllables(); out = []; i = 0
    while i < len(bs):
        c = bs[i]
        if c in K.LEADS:
            out.append(syl[K.decode_index(c, bs[i + 1])]); i += 2
        else:
            out.append(chr(c) if 0x20 <= c < 0x7F else '{%02X}' % c); i += 1
    return ''.join(out)


def extra():
    m = {}
    for l in open(os.path.join(ROOT, 'work', 'trans', 'batle_extra.tsv'), encoding='utf-8'):
        if '\t' in l: a, b = l.rstrip('\n').split('\t')[:2]; m[B.encode(a)] = B.encode(b, KO)
    return m


EX = extra()                             # 제자리에 안 들어가는 설명 — 묶음을 다시 짤 때 온전히 넣는다


import names_tsv
NT = names_tsv.load()


# 전투 메시지 조각(구역 2) — 앞뒤에 이름·기술명이 붙는 글이라 표 대조로는 못 잡는다(12-26 누락). 원본 바이트 → 온전한 번역
#   이름+의+『무기』+스킬레벨 상승 / 이름+ "기술" 습득 / 부활의 비석으로 +이름+ 부활했다 — 은·는은 이름마다 달라 쓰지 않는다
_P = lambda s: B.encode(s, KO)
MSG = {bytes.fromhex(a): b for a, b in {
    '0397c298a582d004': _P('저스틴'), '72': _P('의'), 'f8f9': _P('공격'),
    '123bd699ae123c': _P('『메이스』'), '123b9fc3123c': _P('『도끼』'), '123bd5b6123c': _P('『채찍』'),
    '73032204': b' \x03\x22\x04', '03220494138b1448032104': b'\x03\x22\x04 ' + _P('습득') + b'\x03\x21\x04',
    '107b113572' + '11a8108e6b': _P('부활의 비석으로') + b' ', '73107b11355b63ed': b' ' + _P('부활했다！')}.items()}


def full(orig_sec, cur_sec):
    """설명 구역: 원문이 통합 표에 있으면 온전한 번역, 없으면 지금 빌드 조각"""
    o, c = T.fw_split(orig_sec), T.fw_split(cur_sec); r = []
    for i, x in enumerate(c):
        j = B.decode(o[i]).strip() if i < len(o) and o[i] else ''
        if i < len(o) and o[i] in MSG: r.append(MSG[o[i]]); continue
        if j == '禁': r.append(b''); continue           # 안 쓰는 번호
        r.append(B.encode(NT[j].replace('+', '十'), KO) if j in NT else EX.get(x, T.fw_rstrip(x)))
    return r


def join(strs):
    return b''.join(s + b'\x00' for s in strs)


LEFTOVER = ('BATLE_B005.BBG', 'BATLE_B006.BBG', 'BATLE_B255.BBG') if os.path.exists(os.path.join(ROOT, 'work', 'trans', 'dm_desc.tsv')) else ()


def rebuild(orig, cur, N, stub6=False, text2=False, name=''):
    off, ln = (0, len(orig)) if text2 else T.locate(orig)
    So = T.sections(orig, off, ln)
    Sc = T.sections(cur, off, ln)
    o0, o1, o5 = (T.strings(So[i]) for i in (0, 1, 5))
    o3, o6 = (T.fw_split(So[i])[:-1] for i in (3, 6))   # 전각 = 글자 단위
    # 지금 빌드 구역을 0 으로 쪼갠 조각 그대로(끝의 0 덧붙임까지) — 바꾼 조각만 갈아 끼우고 b'\x00'.join 으로 되돌린다
    c0, c1, c5 = (Sc[i].split(b'\x00') for i in (0, 1, 5))
    c3, c6 = (T.fw_split(Sc[i]) for i in (3, 6))
    for o, c in ((o0, c0), (o1, c1), (o3, c3), (o5, c5), (o6, c6)):
        assert len(c) > len(o), (len(c), len(o))
    expect = {}
    n0, n1, n3, n5, n6 = list(c0), list(c1), list(c3), list(c5), list(c6)
    miss = set()
    for i, s in enumerate(o0):
        jp = T.decode_half(s)
        if jp in N:
            n0[i] = H(N[jp]); expect[(0, i)] = half_decode_ko(H(N[jp]))
        elif jp.strip('?'):
            miss.add(jp)
    for i, s in enumerate(o3):
        jp = B.decode(s).strip()
        if not jp:
            continue
        if jp in N:
            n3[i] = B.encode(N[jp].replace('+', '十'), KO)
            if i < len(n1):
                n1[i] = H(N[jp]); expect[(1, i)] = half_decode_ko(H(N[jp]))
        else:
            miss.add(jp)
    for i, s in enumerate(o6):
        jp = B.decode(s).strip()
        if not jp:
            continue
        if jp in ('禁', 'きんし'):                    # 안 쓰는 아이템 번호의 채움 칸 — 반각·전각 둘 다 빈 문자열(순번 유지, 자리 확보)
            n6[i] = b''
            if i < len(n5):
                n5[i] = b''
            continue
        if jp in N:
            n6[i] = B.encode(N[jp].replace('+', '十'), KO)      # 전투 프로그램 0x13CC8·0x13DEA 가 구역 6 을 읽는다
            if i < len(n5):
                n5[i] = H(N[jp]); expect[(5, i)] = half_decode_ko(H(N[jp]))
        else:
            miss.add(jp)
    secs = list(Sc)
    # 설명·기타 구역(2·4·7)의 문자열 끝 공백 걷기 — 예전 제자리 빌드가 원문 길이까지 0x20 으로 채운 것(묶음을 다시 짜니 필요 없음)
    for k in (2, 4, 7):
        secs[k] = b'\x00'.join(full(So[k], Sc[k]))
    n6 = [T.fw_rstrip(x) for x in n6]
    # 구역 8 첫 문구 = 개발용 눈금자(「123456789012345678 AIヘルプ」) — 0번 작전은 없다. 비워서 자리 확보
    a8 = T.fw_split(So[8]); assert B.decode(a8[0]).startswith('1234567890'), B.decode(a8[0])
    s8 = [T.fw_rstrip(x) for x in T.fw_split(Sc[8])]; s8[0] = b''; secs[8] = b'\x00'.join(s8)
    secs[0], secs[1], secs[3], secs[5], secs[6] = (b'\x00'.join(x) for x in (n0, n1, n3, n5, n6))
    # ★구역 시작은 4의 배수로(게임이 머리표 오프셋을 &~3 해서 쓴다 — WDATA 실기에서 순번 2칸 밀림 2026-10-16)
    for k in range(8):
        secs[k] = secs[k] + b'\x00' * (-len(secs[k]) % 4)
    body = b''.join(secs)
    total = 0x24 + len(body)
    if total > ln and stub6:
        # 예비책(시험 전투 BTEST 전용): 구역 6(전각 도구 이름) 문자열을 비운다 — 순번(널 개수)은 유지
        secs[6] = b'\x00'.join(b'' for _ in n6)
        secs[6] += b'\x00' * (-len(secs[6]) % 4)
        body = b''.join(secs); total = 0x24 + len(body)
    if total > ln and name in LEFTOVER:
        # 뮤지엄 디스크에 남은 본편용 묶음(아이템 번호가 뮤지엄과 달라 쓰이지 않음) — 도구 큰 글자 이름은 비움(순번 유지)
        secs[6] = b'\x00' * (len(n6) - 1); secs[6] += b'\x00' * (-len(secs[6]) % 4)
        body = b''.join(secs); total = 0x24 + len(body)
    if total > ln:
        raise SystemExit('묶음 넘침 %d > %d' % (total, ln))
    hdr = []; p = 0x24
    for s in secs:
        hdr.append(p); p += len(s)
    item = b''.join(struct.pack('>I', h) for h in hdr) + body + b'\x00' * (ln - total)
    out = bytearray(cur); out[off:off + ln] = item
    return bytes(out), off, ln, expect, miss, ln - total


def verify(data, off, ln, expect, cur, orig):
    S = T.sections(data, off, ln); bad = 0
    for (sec, i), want in expect.items():
        got = half_decode_ko(T.strings(S[sec])[i])
        if got != want:
            bad += 1
            if bad < 5:
                print('    ✗ 구역%d #%d %r != %r' % (sec, i, got, want))
    Sc = T.sections(cur, off, ln); So = T.sections(orig, off, ln)
    for k in (2, 4, 7, 8):
        a_, b_ = T.fw_split(S[k]), (full(So[k], Sc[k]) if k != 8 else [b''] + [T.fw_rstrip(x) for x in T.fw_split(Sc[k])][1:])
        while a_ and a_[-1] == b'': a_.pop()
        while b_ and b_[-1] == b'': b_.pop()
        if a_ != b_:
            bad += 1; print('    ✗ 구역%d 바뀜' % k)
    if data[:off] != cur[:off] or data[off + ln:] != cur[off + ln:]:
        bad += 1; print('    ✗ 묶음 밖 바뀜')
    return bad


def one(f):
    N = names(); dry = '--dry' in sys.argv
    orig = open(os.path.join(ROOT, 'work', 'dm', f), 'rb').read(); bp = os.path.join(ROOT, 'work', 'build', f)
    cur = open(bp, 'rb').read() if os.path.exists(bp) else orig
    try: new, off, ln, expect, miss, left = rebuild(orig, cur, N, stub6=(f in ('BATLE_BTEST.BBG', 'BATLE_B108.BBG')), text2=f.endswith('TEXT2.BIN'), name=f)
    except SystemExit as e: return f, str(e), 0, set(), 0
    bad = verify(new, off, ln, expect, cur, orig)
    if not dry: open(bp, 'wb').write(new)
    return f, bad, len(expect), miss, left


def main():
    from multiprocessing import Pool
    files = sorted(f for f in os.listdir(os.path.join(ROOT, 'work', 'dm')) if f.endswith('.BBG'))
    with Pool(6) as p: R = p.map(one, files, chunksize=4)
    bad = [r for r in R if r[1]]; miss = set().union(*[r[3] for r in R])
    print('BBG %d개  반각 %d  여유 %d‥%d B  문제 %s' % (len(R), max(r[2] for r in R), min(r[4] for r in R), max(r[4] for r in R), [(r[0], r[1]) for r in bad][:10]))
    if miss: print('  번역 없음 %d: %s' % (len(miss), ' / '.join(sorted(miss))[:400]))
    if bad: raise SystemExit(1)


if __name__ == '__main__':
    main()
