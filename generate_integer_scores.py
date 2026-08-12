#!/usr/bin/env python3
import argparse
from decimal import Decimal, getcontext
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("n", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("capacities", type=Path)
    parser.add_argument("--scale", type=int, default=10**12)
    parser.add_argument("--score-denominator", type=int, default=10**30)
    parser.add_argument("--delta", type=str, default="0.30")
    parser.add_argument("--p", type=str, default="0.9938")
    parser.add_argument("--c1", type=str, default="-0.74112772")
    parser.add_argument("--c2", type=str, default="0.58515414")
    args = parser.parse_args()

    if args.n <= 0 or args.scale <= 0 or args.score_denominator <= 0:
        raise ValueError("n and both scales must be positive")

    getcontext().prec = 100
    delta = Decimal(args.delta)
    p = Decimal(args.p)
    c1 = Decimal(args.c1)
    c2 = Decimal(args.c2)

    values = []
    for zero_based_i in range(args.n):
        s = (Decimal(args.n - zero_based_i) - delta) / Decimal(args.n)
        log_h = (
            p * s.ln()
            + c1 * (s - Decimal(1))
            + c2 * (s * s - Decimal(1))
        )
        values.append(log_h.exp())
    normalization = values[0]
    scores = [
        int(
            Decimal(args.score_denominator)
            * value
            / normalization
        )
        for value in values
    ]
    if scores[-1] <= 0:
        raise ValueError("score denominator is too small")
    if any(scores[i] < scores[i + 1] for i in range(args.n - 1)):
        raise ValueError("rounded scores are not nonincreasing")

    score_lines = [f"{args.n} {args.scale}", *(str(score) for score in scores)]
    args.output.write_text("\n".join(score_lines) + "\n", encoding="ascii")

    ghost_scores = scores + [0]
    denominator_n2 = args.n * args.n
    q_capacities = []
    r_capacities = []
    for i in range(args.n):
        for j in range(args.n):
            q_numerator = (
                args.scale
                * ghost_scores[i]
                * (ghost_scores[j] - ghost_scores[j + 1])
            )
            denominator = (
                denominator_n2
                * (ghost_scores[i] + ghost_scores[j])
                * (ghost_scores[i] + ghost_scores[j + 1])
            )
            q_capacities.append(q_numerator // denominator)

            tail = args.n - j
            r_numerator = args.scale * (
                tail
                * ghost_scores[j]
                * (ghost_scores[i] + ghost_scores[j + 1])
                - (tail - 1)
                * ghost_scores[j + 1]
                * (ghost_scores[i] + ghost_scores[j])
            )
            if r_numerator < 0:
                raise ValueError("negative exact r capacity")
            r_capacities.append(r_numerator // denominator)

    capacity_lines = [
        f"{args.n} {args.scale}",
        *(str(capacity) for capacity in q_capacities),
        *(str(capacity) for capacity in r_capacities),
    ]
    args.capacities.write_text(
        "\n".join(capacity_lines) + "\n", encoding="ascii"
    )


if __name__ == "__main__":
    main()
