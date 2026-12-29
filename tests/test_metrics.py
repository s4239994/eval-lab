import pytest

from evallab.metrics import (Confusion, agreement, bootstrap_corrected, cohen_kappa, confusion,
                             corrected_pass_rate, tnr, tpr)

P, F = True, False


def test_confusion_hand_checked():
    # human:  P P P P F F F F F F
    # judge:  P P P F P F F F F P
    human = [P, P, P, P, F, F, F, F, F, F]
    judge = [P, P, P, F, P, F, F, F, F, P]
    c = confusion(human, judge)
    assert (c.tp, c.fn, c.fp, c.tn) == (3, 1, 2, 4)
    assert tpr(c) == pytest.approx(3 / 4)
    assert tnr(c) == pytest.approx(4 / 6)
    assert agreement(c) == pytest.approx(7 / 10)
    # po = .7, pe = .4*.5 + .6*.5 = .5  -> kappa = .2/.5 = .4
    assert cohen_kappa(c) == pytest.approx(0.4)


def test_always_pass_judge_looks_good_on_agreement_but_tnr_is_zero():
    human = [P] * 8 + [F] * 2
    judge = [P] * 10
    c = confusion(human, judge)
    assert agreement(c) == pytest.approx(0.8)
    assert tpr(c) == 1.0
    assert tnr(c) == 0.0
    assert cohen_kappa(c) == pytest.approx(0.0)


def test_rates_undefined_without_class():
    c = confusion([P, P], [P, F])
    assert tnr(c) is None
    assert tpr(c) == 0.5
    assert Confusion().as_dict()["agreement"] is None


def test_length_mismatch():
    with pytest.raises(ValueError):
        confusion([P], [P, F])


def test_corrected_pass_rate():
    # true rate 0.5, TPR .9, TNR .8 -> observed = .5*.9 + .5*.2 = .55
    assert corrected_pass_rate(0.55, 0.9, 0.8) == pytest.approx(0.5)
    assert corrected_pass_rate(0.5, 0.5, 0.5) is None  # coin-flip judge
    assert corrected_pass_rate(0.99, 0.9, 0.8) == 1.0  # clipped


def test_bootstrap_ci_contains_point():
    human = [P] * 10 + [F] * 10
    judge = [P] * 9 + [F] + [F] * 8 + [P] * 2
    unl = [P] * 11 + [F] * 9
    lo, hi = bootstrap_corrected(human, judge, unl, iters=500)
    point = corrected_pass_rate(0.55, 0.9, 0.8)
    assert lo <= point <= hi
