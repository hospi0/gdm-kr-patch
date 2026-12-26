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
