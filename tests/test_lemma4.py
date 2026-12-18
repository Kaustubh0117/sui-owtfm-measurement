#!/usr/bin/env python3
"""Reproduction test: sui_owtfm.shill_breakeven() recovers the paper's Lemma 4 threshold.

Setting: steady synthetic demand exactly at target, eps = 0, no price floor (floor 0: the
price stays at 1 and never touches it), no binding cap (demand + shill = 1.1 U* < the 2 U*
cap; asserted below), no backlog expiry (max_defer = 10^9).

The paper's one-block break-even alpha is pi * eta * gamma / (1 - gamma), from the linear
EIP-1559 update p' = p (1 + eta (u - U*) / U*). sui_owtfm uses the exponential form
p' = p exp(eta (u - U*) / U*), so for a shill of s * U* its one-block value is exactly
pi * gamma / (1 - gamma) * (exp(eta s) - 1) / s, which tends to the paper's formula as s -> 0.
Checked: (1) exact match to the exponential closed form at the default shill size s = 0.1;
(2) match to the paper's formula with s = 1e-6; (3) the same at gamma = 0.3 and 0.7.

usage: python tests/test_lemma4.py   (also runs under pytest)
"""
import os
import sys
from math import exp

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sui_owtfm as m  # noqa: E402

PIS = (1.0, 1.2, 5.0, 16.0, 100.0)  # 1.2 / 5 / 16: the paper's Ethereum median / mean / p95
TARGET = 1000.0
BLOCKS = 200
NO_EXPIRY = 10 ** 9
OTHER_GAMMAS = (0.3, 0.7)  # besides sui_owtfm.GAMMA = 1/2


def lemma4(pi, size):
    u = [TARGET] * BLOCKS
    pis = [pi] * BLOCKS
    base_p, base_u, _, dropped = m.prices(u, TARGET, 0.0, floor=None, max_defer=NO_EXPIRY)
    assert all(p == 1.0 for p in base_p), "steady demand at target must keep the price at 1"
    assert base_u == u and not any(dropped), "cap or expiry would bind: not the Lemma 4 setting"
    shocked_p, shocked_u, _, _ = m.prices(u, TARGET, 0.0, floor=None, max_defer=NO_EXPIRY,
                                          bump_at=50, bump=size * TARGET)
    assert shocked_u == u, "the shill must not displace honest demand (cap not binding)"
    res = m.shill_breakeven(pis, u, TARGET, 0.0, horizon=10, trials=5, seed="lemma4-test",
                            max_defer=NO_EXPIRY, floor=0.0, size=size)
    est, lo, hi = res["stats"]["lemma4"]["median"]
    assert lo == est == hi, "steady demand: every injection block must give the same value"
    return est


def paper(pi):
    return pi * m.ETA * m.GAMMA / (1 - m.GAMMA)


def exponential(pi, size):
    return pi * m.GAMMA / (1 - m.GAMMA) * (exp(m.ETA * size) - 1) / size


def test_exponential_closed_form_default_size():
    for pi in PIS:
        got = lemma4(pi, 0.1)
        assert abs(got / exponential(pi, 0.1) - 1) < 1e-12, (pi, got, exponential(pi, 0.1))


def test_paper_formula_small_shill():
    for pi in PIS:
        got = lemma4(pi, 1e-6)
        assert abs(got / paper(pi) - 1) < 1e-6, (pi, got, paper(pi))


def with_gamma(gamma, fn):
    """Runs fn with sui_owtfm.GAMMA (a module constant, read at call time) set to gamma, then restores it."""
    saved, m.GAMMA = m.GAMMA, gamma
    try:
        return fn()
    finally:
        m.GAMMA = saved


def test_paper_formula_other_gammas():
    for gamma in OTHER_GAMMAS:
        for pi in PIS:
            got, want = with_gamma(gamma, lambda: (lemma4(pi, 1e-6), paper(pi)))
            assert abs(got / want - 1) < 1e-6, (gamma, pi, got, want)


def main():
    print(f"eta = {m.ETA}, gamma = {m.GAMMA}; paper formula pi * eta * gamma / (1 - gamma)")
    print(f"{'pi':>6} {'formula':>12} {'computed s=1e-6':>16} {'rel. err':>10} "
          f"{'computed s=0.1':>15} {'exp. form s=0.1':>16} {'rel. err':>10} {'vs formula':>11}")
    for pi in PIS:
        small, big = lemma4(pi, 1e-6), lemma4(pi, 0.1)
        f, e = paper(pi), exponential(pi, 0.1)
        print(f"{pi:6g} {f:12.6f} {small:16.6f} {small / f - 1:10.1e} {big:15.6f} {e:16.6f} "
              f"{big / e - 1:10.1e} {big / f - 1:+11.2%}")
    print(f"\nother gamma values (s = 1e-6): paper formula pi * eta * gamma / (1 - gamma)")
    print(f"{'gamma':>6} {'pi':>6} {'formula':>12} {'computed':>12} {'rel. err':>10}")
    for gamma in OTHER_GAMMAS:
        for pi in PIS:
            got, want = with_gamma(gamma, lambda: (lemma4(pi, 1e-6), paper(pi)))
            print(f"{gamma:6g} {pi:6g} {want:12.6f} {got:12.6f} {got / want - 1:10.1e}")
    test_exponential_closed_form_default_size()
    test_paper_formula_small_shill()
    test_paper_formula_other_gammas()
    print("PASS: Lemma 4 reproduced (exact for the exponential update; paper's linear formula as s -> 0)")


if __name__ == "__main__":
    main()
