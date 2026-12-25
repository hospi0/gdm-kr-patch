# -*- coding: utf-8 -*-
"""kocodes.tsv 의 전 슬롯에 실제 글리프를 그려 FDATA.BIN을 재빌드한다.

폰트 = 네오둥근모(NeoDunggeunmo, 16px 비트맵 글꼴) — 2026-12-26 사용자 선택(갈무리11 12px 은 원본보다 작고 가늚).
  게임이 가로로 한 점 더 굵게(G|G>>1) 찍으므로, 그때 메워질 1점 틈은 왼쪽 획을 한 점 줄여 남긴다(gap).
"""
import os
import sys

sys.path.insert(0, 'tools')
import font_build
import font_codec as C
from hangul_glyph import render

NEODGM = r'C:\claude\utils\font\neodgm\neodgm.ttf'
SIZE, THR = 16, 128
PUNCT_DY = {',': 2, '.': 2}          # 쉼표·마침표는 기준선 쪽으로 내림


def gap(rows):
    """오른끝이 찼으면 한 칸 왼쪽으로 옮기고, 게임의 가로 굵게로 메워질 1점 틈을 남긴다"""
    if any(v & 1 for v in rows) and not any(v & 0x8000 for v in rows):
        rows = [v << 1 for v in rows]
    out = []
    for v in rows:
        for x in range(1, 14):
            if v >> (15 - x) & 1 and v >> (16 - x) & 1 and not v >> (14 - x) & 1 and v >> (13 - x) & 1:
                v &= ~(1 << (15 - x))
        out.append(v)
    return out


def glyph_rows(ch):
    """글자 → 16행(글꼴 데이터 그대로). 그림에 글자를 박는 빌더(build_mtout_gfx)도 이것을 쓴다"""
    if not ch.strip():
        return [0] * 16
    rows = gap(render(ch, NEODGM, SIZE, THR, dy=PUNCT_DY.get(ch, 0)))
    assert any(rows), ('글꼴에 없는 글자', ch)
    return rows


def load_kocodes():
    out = {}
    for line in open('work/trans/kocodes.tsv', encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        a, b = line.split('\t')[:2]
        out[int(a, 16)] = b
    return out


# ★1바이트 대역(코드 < 0xE0)에 **복제**해 둘 음절.
#   메뉴 슬롯은 원본 바이트 길이로 고정이라 2바이트 음절이 하나만 끼어도 안 들어간다
#   (`관두기` = 관1B+두2B+기1B = 4B > 3B 슬롯). 안 쓰는 1바이트 글리프 자리에 같은
#   글자를 하나 더 구워 두면 그 자리를 1바이트로 참조할 수 있다.
#   0xCE = `々`(한자 반복 기호) — 이 게임 텍스트에서 안 쓰인다.
ALT_1BYTE = {0xCE: '두'}


def main():
    kc = load_kocodes()
    print('글리프 %d개 렌더 중 (네오둥근모 %d/%d)…' % (len(kc), SIZE, THR))
    fd = open('work/dm/BIN_FDATA.BIN', 'rb').read()
    repl = {}
    for code, ch in list(kc.items()) + list(ALT_1BYTE.items()):
        rows = glyph_rows(ch)
        repl[code] = C.rows_to_raw(rows)
    # 전투·메뉴 글 묶음 전용 1바이트 사본(へ ホ ム Q N U ○ 자리 — 번역문에서 안 쓰는 글자)
    import codemap
    from codemap_kanji_src import kanji_map
    src = {}
    for c, ch in sorted(list(codemap.base_map().items()) + list(kanji_map().items())): src.setdefault(ch, c)
    for l in list(open('work/trans/kocodes_one.tsv', encoding='utf-8')) + list(open('work/trans/kocodes_scene.tsv', encoding='utf-8')):
        a, ch = l.rstrip('\n').split('\t'); repl[int(a, 16)] = C.rows_to_raw(glyph_rows(ch)) if '가' <= ch <= '힣' else C.glyph_full(fd, src[ch])

    # ★2026-10-16 한자 칸 전부 비우기(사용자: 한자는 게임에서 다 없앤다) — 한글 아닌 한자 칸을 빈 글리프로.
    #   전각 폰트 구간에 자리가 생겨 반각 8×8 한글 훅 블롭(build_half_hook, FDATA 0x7800‥)이 들어간다.
    import codemap
    from codemap_kanji_src import kanji_map
    base = codemap.base_map()
    km = kanji_map()
    # 기호(※／『』「」 등)와 十(번역문에서 + 로 씀)은 남긴다 — CJK 통합 한자만 비운다
    blank = [c for c in km if c not in repl and c not in base
             and '一' <= km[c] <= '鿿' and km[c] != '十']
    for c in blank:
        repl[c] = bytes(32)
    print('한자 칸 비움 %d개' % len(blank))

    new_font = font_build.rebuild(fd, full=repl, share=True)
    if not font_build.verify(new_font, fd, full=repl):
        raise SystemExit('폰트 재빌드 검증 실패')
    os.makedirs('work/build', exist_ok=True)
    open('work/build/BIN_FDATA.BIN', 'wb').write(new_font)
    print('work/build/BIN_FDATA.BIN  %d B (원본과 크기 동일: %s)'
          % (len(new_font), len(new_font) == len(fd)))


if __name__ == '__main__':
    main()
