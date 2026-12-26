"""M_DAT 의 3바이트 이하 짧은 이름(オーク·ナナ·目 …). 길이가 짧아 바이트 검색만으로는 소리·그림 자료와 겹치므로
칸 구조 [작은 글자 10B][큰 글자 20B, 남는 자리 0] 가 맞는 자리만 돌려준다: {큰 글자 위치: 원문 바이트}"""
import re, bintext as B
OK = lambda h: 0x20 <= h <= 0x7E or 0x86 <= h <= 0xFD
def short(orig, table):
    out = {}
    for m in re.finditer(rb'(?<=\0)[\x10-\xff]{1,3}(?=\0{17})', orig):
        x, z = m.span()
        if x < 12 or any(orig[z:x + 20]): continue
        h = orig[x - 10:x].rstrip(b'\0')
        if not h or len(h) > 9 or not all(map(OK, h)): continue
        try: s = B.decode(orig[x:z])
        except Exception: continue
        if s in table: out[x] = orig[x:z]
    return out


def low(orig, table):
    """둘째 바이트가 00 인 글자(左=10 00 · 敷 · 幅 · 偶 · 宅)가 든 이름 — 0 으로 쪼개면 이름이 잘려 빠진다(12-26 «左ゲソ»). 표의 이름을 바이트로 만들어 같은 칸 구조에서 찾는다"""
    from runs_build import load_maps
    rev, _ = load_maps(); out = {}
    for s in table:
        c = [rev.get(ch) for ch in s]
        if None in c or not any(v >= 0xE0 and (v - 0xE0) % 256 == 0 for v in c): continue
        raw = b''.join(bytes([v + 0x20]) if v < 0xE0 else bytes(((v - 0xE0) // 256 + 0x10, (v - 0xE0) % 256)) for v in c); i = orig.find(raw)
        while i >= 0:
            h = orig[i - 10:i].rstrip(b'\0')
            if i >= 12 and not any(orig[i + len(raw):i + 20]) and h and len(h) <= 9 and all(map(OK, h)): out[i] = raw
            i = orig.find(raw, i + 1)
    return out


def all_short(orig, table): return {**short(orig, table), **low(orig, table)}
