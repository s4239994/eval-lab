"""Judge-vs-human agreement metrics.

Convention (as in Hamel Husain's judge-alignment write-ups): the *positive*
class is PASS.

* TPR = judge says PASS when the human said PASS   (tp / (tp + fn))
* TNR = judge says FAIL when the human said FAIL   (tn / (tn + fp))

Raw agreement hides a lazy judge: if 80% of traces pass, a judge that always
says PASS scores 80% agreement and 0% TNR. So we always report both rates.
"""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass


@dataclass
class Confusion:
    tp: int = 0  # human PASS, judge PASS
    fn: int = 0  # human PASS, judge FAIL
    fp: int = 0  # human FAIL, judge PASS
    tn: int = 0  # human FAIL, judge FAIL

    @property
    def n(self) -> int:
        return self.tp + self.fn + self.fp + self.tn

    def as_dict(self) -> dict:
        return {**asdict(self), "n": self.n, "tpr": tpr(self), "tnr": tnr(self),
                "agreement": agreement(self), "kappa": cohen_kappa(self)}


def confusion(human: list[bool], judge: list[bool]) -> Confusion:
    if len(human) != len(judge):
        raise ValueError("human and judge label lists differ in length")
    c = Confusion()
    for h, j in zip(human, judge):
        if h and j:
            c.tp += 1
        elif h and not j:
            c.fn += 1
        elif not h and j:
            c.fp += 1
        else:
            c.tn += 1
    return c


def _div(a: float, b: float) -> float | None:
    return None if b == 0 else a / b


def tpr(c: Confusion) -> float | None:
    return _div(c.tp, c.tp + c.fn)


def tnr(c: Confusion) -> float | None:
    return _div(c.tn, c.tn + c.fp)


def agreement(c: Confusion) -> float | None:
    return _div(c.tp + c.tn, c.n)


def cohen_kappa(c: Confusion) -> float | None:
    n = c.n
    if n == 0:
        return None
    po = (c.tp + c.tn) / n
    p_h_pass = (c.tp + c.fn) / n
    p_j_pass = (c.tp + c.fp) / n
    pe = p_h_pass * p_j_pass + (1 - p_h_pass) * (1 - p_j_pass)
    if pe == 1:
        return None
    return (po - pe) / (1 - pe)


def corrected_pass_rate(observed: float, tpr_: float, tnr_: float) -> float | None:
    """Rogan-Gladen correction: estimate the *true* pass rate from a judge's raw
    pass rate, given its TPR/TNR on held-out human labels. Clipped to [0, 1]."""
    denom = tpr_ + tnr_ - 1
    if denom <= 0:
        return None  # judge no better than chance - correction is meaningless
    return min(1.0, max(0.0, (observed + tnr_ - 1) / denom))


def bootstrap_corrected(human: list[bool], judge_test: list[bool], judge_unlabeled: list[bool],
                        iters: int = 2000, seed: int = 0) -> tuple[float, float] | None:
    """95% CI for the corrected pass rate, resampling both the test set and the
    unlabelled judge verdicts."""
    rng = random.Random(seed)
    n, m = len(human), len(judge_unlabeled)
    if n == 0 or m == 0:
        return None
    vals = []
    for _ in range(iters):
        idx = [rng.randrange(n) for _ in range(n)]
        c = confusion([human[i] for i in idx], [judge_test[i] for i in idx])
        t1, t0 = tpr(c), tnr(c)
        if t1 is None or t0 is None:
            continue
        obs = sum(judge_unlabeled[rng.randrange(m)] for _ in range(m)) / m
        v = corrected_pass_rate(obs, t1, t0)
        if v is not None:
            vals.append(v)
    if len(vals) < iters * 0.5:
        return None
    vals.sort()
    return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]
