import pytest
import math
import ranking_check as r

def test_idf_rare_term():
    assert abs(r.idf_bm25(1, 1000) - math.log(1000/1.5)) < 1e-12

def test_bm25_ranking():
    docs = [['rare','filler'], ['common','common']]
    docs += [['common','filler'] for _ in range(14)]
    docs += [['filler','filler'] for _ in range(984)]
    query = ['rare','common']
    corpus = [[r.term_freq(doc) for doc in docs], [len(doc) for doc in docs],
              1.5, [query, [1, 15]], 1000]
    scores = [r.bm25_score(corpus, i, query) for i in (0, 1)]
    assert scores[0] > scores[1]