# -*- coding: utf-8 -*-
r"""필드 메뉴 `FIELD/WDATA.DAT`(LWRAM 0x002F0000) — 작은 글자·큰 글자 이름과 설명을 통합 표(names.tsv)로 온전히.

WDATA = 머리 BE32×13(구역 시작) + 구역들. 글 구역 2 반각 도구 · 3 전각 도구 · 4 도구 설명 · 6 반각 기술 · 7 전각 기술 · 8 기술 설명
(2↔3, 6↔7 순번 1:1). 나머지(0·1·5·9~12)는 이진 — 제자리.
글 구역 여섯은 머리표로만 찾으므로 빈 땅 세 곳에 나눠 담는다: [2,3,4] 자리 · [6,7,8] 자리 · 파일 뒤.
파일 뒤 = 필드 프로그램이 이 파일 몫으로 잡은 범위의 끝 0x2FF400(FIELD.BIN 상수, 원본 파일 끝은 그 앞)까지.
build_all: build_wdata(전각 제자리) **뒤**.   python tools/build_wdata_half.py [--dry]
"""
import itertools
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import bbg_text as T
import bintext as B
from build_bbg_half import EX, H, KO, NT, half_decode_ko

FN = 'FIELD_WDATA.DAT'
BASE, LIMIT = 0x2F0000, 0x2FF400
GROUPS = [(2, 3, 4), (6, 7, 8)]          # (반각, 전각, 설명)


def secs_of(d):
    hdr = [struct.unpack_from('>I', d, i * 4)[0] for i in range(13)]
    ends = hdr[1:] + [len(d)]
    return hdr, [d[hdr[i]:ends[i]] for i in range(13)]


def main():
    dry = '--dry' in sys.argv
    orig = open(os.path.join(ROOT, 'work', 'dm', FN), 'rb').read()
    fld = open(os.path.join(ROOT, 'work', 'dm', 'FIELD_FIELD.BIN'), 'rb').read()
    grow = struct.pack('>I', BASE) in fld and struct.pack('>I', LIMIT) in fld
    bp = os.path.join(ROOT, 'work', 'build', FN)
    cur = open(bp, 'rb').read() if os.path.exists(bp) else orig
    assert len(cur) == len(orig)
    ho, So = secs_of(orig); hc, Sc = secs_of(cur)
    assert ho == hc, '머리표가 원본과 다름(이미 다시 짠 파일?) — build_wdata 결과 위에서만 돌린다'
    L = {}; want = {}; miss = set()
    for hw, fw, ds in GROUPS:
        o_fw, c_fw = T.fw_split(So[fw])[:-1], T.fw_split(Sc[fw])
        o_ds, c_ds = T.fw_split(So[ds])[:-1], T.fw_split(Sc[ds])
        c_hw = Sc[hw].split(b'\x00')
        n = len(o_fw); a, b, c = [], [], []
        nh = max(i for i, x in enumerate(So[hw].split(b'\x00')) if x) + 1
        for i in range(max(n, nh)):
            jp = B.decode(o_fw[i]).strip() if i < n else ''
            if jp == '禁': a.append(b''); b.append(b''); continue
            if jp in NT: a.append(H(NT[jp])); b.append(B.encode(NT[jp].replace('+', '十'), KO)); want[i, hw] = NT[jp]
            else:
                if jp: miss.add(jp)
                a.append(c_hw[i] if i < len(c_hw) else b''); b.append(T.fw_rstrip(c_fw[i]) if i < n else b'')
        for i, x in enumerate(o_ds):
            jp = B.decode(x).strip()
            if jp == '禁': c.append(b'')
            elif jp in NT: c.append(B.encode(NT[jp], KO))
            else:
                if jp: miss.add(jp)
                c.append(EX.get(c_ds[i], T.fw_rstrip(c_ds[i])))
        for k, v in ((hw, a[:max(nh, n)]), (fw, b[:n]), (ds, c)):
            x = b''.join(s + b'\x00' for s in v); L[k] = x + b'\x00' * (-len(x) % 4)      # ★구역 시작 4의 배수(게임이 &~3)
    end = len(orig) + (-len(orig) % 4)
    pools = [(ho[2], ho[5] - ho[2]), (ho[6], ho[9] - ho[6]), (end, LIMIT - BASE - end if grow else 0)]
    best = None
    for pick in itertools.product(range(3), repeat=6):
        use = [0, 0, 0]
        for k, p in zip((2, 3, 4, 6, 7, 8), pick): use[p] += len(L[k])
        if all(u <= c for u, (_, c) in zip(use, pools)):
            key = (use[2], sum(p != i // 3 for i, p in enumerate(pick)))
            if best is None or key < best[0]: best = (key, pick, use)
    if best is None:
        raise SystemExit('글 구역이 안 들어감: 필요 %s / 자리 %s' % ({k: len(v) for k, v in L.items()}, pools))
    _, pick, use = best
    out = bytearray(cur) + bytes(end - len(orig)) + bytes(use[2]); newh = list(hc); pos = [a for a, _ in pools]
    for a, c in pools[:2]: out[a:a + c] = bytes(c)
    for k, p in zip((2, 3, 4, 6, 7, 8), pick):
        newh[k] = pos[p]; out[pos[p]:pos[p] + len(L[k])] = L[k]; pos[p] += len(L[k])
    for i, h in enumerate(newh): struct.pack_into('>I', out, i * 4, h)
    # 검산: 이진 구역 그대로 · 모든 이름을 머리표로 다시 읽기
    bad = 0
    for k in (0, 1, 5, 9, 10, 11, 12):
        e = ho[k + 1] if k < 12 else len(orig)
        if newh[k] != ho[k] or out[ho[k]:e] != cur[ho[k]:e]: bad += 1; print('  ✗ 이진 구역 %d 바뀜' % k)
    for (i, hw), t in want.items():
        g = half_decode_ko(bytes(out[newh[hw]:]).split(b'\x00', i + 1)[i]); w = half_decode_ko(H(t))
        if g != w: bad += 1; print('  ✗', hw, i, g, w)
    print('%s %d→%d B  구역 %s  자리 %s/%s  이름 %d  검산 불일치 %d' % (FN, len(orig), len(out), {k: len(v) for k, v in L.items()}, use, [c for _, c in pools], len(want), bad))
    if miss: print('  표에 없음(지금 빌드 유지) %d: %s' % (len(miss), ' / '.join(sorted(miss))[:400]))
    if bad: raise SystemExit(1)
    if not dry: open(bp, 'wb').write(bytes(out))


if __name__ == '__main__':
    main()
