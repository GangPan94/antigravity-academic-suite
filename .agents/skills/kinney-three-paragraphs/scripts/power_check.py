#!/usr/bin/env python3
"""Ballpark power check for Kinney's Step III ("is this proposal a good bet?").

Kinney (2019): for an assumed true effect delta*, the Type II risk is
beta = f(delta*, sigma, n, alpha). This script gives a normal-approximation
estimate of beta, the n needed for a target power, and the minimum detectable
effect (MDE) at the planned n. It is a planning heuristic, not a substitute
for a design-specific power analysis.

Designs:
  diff   Difference in means between two groups (experiment, treated vs. control).
         Give either a standardized effect --d (Cohen's d = delta/sigma), or
         --delta and --sigma. --n is the number per group.
  corr   Correlation between x and y. Give --r and total --n.
  slope  Regression coefficient on x. Give --delta (effect of a one-unit change
         in x), --sigma (residual s.d. of y after controls), total --n, and either
         --sd-x (s.d. of x after controls) or --share-treated for a binary x.
         For clustered panels, pass the number of independent clusters as --n
         (or a design-effect-adjusted n), not raw firm-years.

Examples:
  python3 power_check.py diff --d 0.25 --n 100
  python3 power_check.py corr --r 0.05 --n 30000
  python3 power_check.py slope --delta 1.5 --sigma 6 --n 400 --share-treated 0.4
"""

import argparse
import math
from statistics import NormalDist

N01 = NormalDist()
HUGE_N = 25_000  # Kinney's example threshold for "significant but trivial" risk


def z_crit(alpha, two_sided):
    return N01.inv_cdf(1 - (alpha / 2 if two_sided else alpha))


def power_from_ncp(ncp, alpha, two_sided):
    """Power given the noncentrality (expected z statistic) of the test."""
    zc = z_crit(alpha, two_sided)
    power = 1 - N01.cdf(zc - ncp)
    if two_sided:
        power += N01.cdf(-zc - ncp)
    return power


def required_ncp(alpha, power, two_sided):
    """Expected z statistic needed for the target power (ignores the far tail)."""
    return z_crit(alpha, two_sided) + N01.inv_cdf(power)


def verdict(beta):
    beta = round(beta, 2)  # match the printed value so 80% power reads as comfortable
    if beta <= 0.20:
        return "comfortable (beta <= 0.20)"
    if beta <= 0.60:
        return "risky (0.20 < beta <= 0.60) - look for larger n, lower sigma, or a stronger X"
    return "NOT a good bet (beta > 0.60, Kinney's warning zone) - Stop Sign 3"


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("design", choices=["diff", "corr", "slope"])
    p.add_argument("--n", type=float, required=True,
                   help="per-group n for diff; total (or effective) n otherwise")
    p.add_argument("--d", type=float, help="standardized effect (diff)")
    p.add_argument("--delta", type=float, help="raw effect size delta (diff, slope)")
    p.add_argument("--sigma", type=float, help="noise s.d. sigma (diff, slope)")
    p.add_argument("--r", type=float, help="correlation (corr)")
    p.add_argument("--sd-x", type=float, help="s.d. of x after controls (slope)")
    p.add_argument("--share-treated", type=float, help="share with x = 1 for binary x (slope)")
    p.add_argument("--alpha", type=float, default=0.05)
    p.add_argument("--two-sided", action="store_true",
                   help="two-sided test (default one-sided, for a directional prediction)")
    p.add_argument("--target-power", type=float, default=0.80)
    a = p.parse_args()

    if a.design == "diff":
        if a.d is None:
            if a.delta is None or a.sigma is None:
                p.error("diff needs --d, or --delta and --sigma")
            a.d = a.delta / a.sigma
        # z = d * sqrt(n/2) for equal groups of size n
        ncp = abs(a.d) * math.sqrt(a.n / 2)
        req = required_ncp(a.alpha, a.target_power, a.two_sided)
        n_needed = 2 * (req / abs(a.d)) ** 2 if a.d else float("inf")
        mde = req / math.sqrt(a.n / 2)
        effect_desc = f"standardized d = {a.d:.3f}"
        n_desc = f"n per group = {a.n:,.0f} (total {2 * a.n:,.0f})"
        n_needed_desc = f"n per group for {a.target_power:.0%} power: {math.ceil(n_needed):,}"
        mde_desc = f"minimum detectable d at this n: {mde:.3f}"
        if a.sigma:
            mde_desc += f" (delta = {mde * a.sigma:.4g})"
        total_n = 2 * a.n

    elif a.design == "corr":
        if a.r is None:
            p.error("corr needs --r")
        if a.n <= 3:
            p.error("corr needs n > 3")
        # Fisher z approximation
        ncp = abs(math.atanh(a.r)) * math.sqrt(a.n - 3)
        req = required_ncp(a.alpha, a.target_power, a.two_sided)
        n_needed = (req / abs(math.atanh(a.r))) ** 2 + 3 if a.r else float("inf")
        mde = math.tanh(req / math.sqrt(a.n - 3))
        effect_desc = f"r = {a.r:.3f}"
        n_desc = f"n = {a.n:,.0f}"
        n_needed_desc = f"n for {a.target_power:.0%} power: {math.ceil(n_needed):,}"
        mde_desc = f"minimum detectable r at this n: {mde:.3f}"
        total_n = a.n

    else:  # slope
        if a.delta is None or a.sigma is None:
            p.error("slope needs --delta and --sigma")
        if a.sd_x is None:
            if a.share_treated is None:
                p.error("slope needs --sd-x or --share-treated")
            if not 0 < a.share_treated < 1:
                p.error("--share-treated must be between 0 and 1")
            a.sd_x = math.sqrt(a.share_treated * (1 - a.share_treated))
        se = a.sigma / (a.sd_x * math.sqrt(a.n))
        ncp = abs(a.delta) / se
        req = required_ncp(a.alpha, a.target_power, a.two_sided)
        n_needed = (req * a.sigma / (abs(a.delta) * a.sd_x)) ** 2 if a.delta else float("inf")
        mde = req * se
        effect_desc = (f"delta = {a.delta:.4g}, sigma = {a.sigma:.4g}, sd(x) = {a.sd_x:.3f} "
                       f"(standardized delta*sd(x)/sigma = {a.delta * a.sd_x / a.sigma:.3f})")
        n_desc = f"n = {a.n:,.0f}  (approx. SE of slope = {se:.4g})"
        n_needed_desc = f"n for {a.target_power:.0%} power: {math.ceil(n_needed):,}"
        mde_desc = f"minimum detectable delta at this n: {mde:.4g}"
        total_n = a.n

    power = power_from_ncp(ncp, a.alpha, a.two_sided)
    beta = 1 - power
    sides = "two-sided" if a.two_sided else "one-sided"

    print(f"Design: {a.design}   alpha = {a.alpha} ({sides})")
    print(f"Effect: {effect_desc}")
    print(f"Sample: {n_desc}")
    print(f"Expected z: {ncp:.2f}")
    print(f"Power = {power:.2f}   beta (Type II risk) = {beta:.2f}")
    print(f"Verdict: {verdict(beta)}")
    print(n_needed_desc)
    print(mde_desc)
    if total_n > HUGE_N:
        print(f"Note: n > {HUGE_N:,}. Tiny effects will be 'significant'. Compare the confidence "
              "interval with the smallest delta that would matter in practice, and report "
              "economic magnitude, not just significance.")


if __name__ == "__main__":
    main()
