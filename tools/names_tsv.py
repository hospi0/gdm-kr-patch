"""원문 하나 = 번역 하나 — 이름·설명 통합 표(work/trans/names.tsv + 뮤지엄 전용 설명 dm_desc.tsv). 큰 글자·작은 글자·전투·메뉴가 모두 이 표만 쓴다"""
import os
W = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work', 'trans')


def load():
    m = {}
    L = [l.split('\t')[1:] for l in open(os.path.join(W, 'names.tsv'), encoding='utf-8').read().split('\n')[1:] if l]
    x = os.path.join(W, 'dm_desc.tsv')
    if os.path.exists(x): L += [l.split('\t') for l in open(x, encoding='utf-8').read().split('\n') if l]
    for a, b in L:
        assert m.get(a, b) == b, (a, m[a], b); m[a] = b
    return m
