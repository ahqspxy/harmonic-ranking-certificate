#!/usr/bin/env python3
"""Verify the exact score-to-capacity input chain for the 240-rank certificate."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


EXPECTED_N = 240
EXPECTED_SCALE = 10**12


def read_integer_tokens(path: Path) -> list[int]:
    try:
        text = path.read_text(encoding="ascii")
    except OSError as error:
        raise SystemExit(f"cannot read {path}: {error}") from error

    tokens = text.split()
    try:
        return [int(token) for token in tokens]
    except ValueError as error:
        raise SystemExit(f"{path} contains a non-integer token") from error


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as input_file:
        for block in iter(lambda: input_file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_scores(path: Path) -> tuple[int, int, list[int]]:
    values = read_integer_tokens(path)
    if len(values) < 2:
        raise SystemExit(f"{path} is missing its n/scale header")

    n, scale = values[:2]
    scores = values[2:]
    if n != EXPECTED_N:
        raise SystemExit(f"{path}: expected n={EXPECTED_N}, found n={n}")
    if scale != EXPECTED_SCALE:
        raise SystemExit(
            f"{path}: expected scale={EXPECTED_SCALE}, found scale={scale}"
        )
    if len(scores) != n:
        raise SystemExit(f"{path}: expected {n} scores, found {len(scores)}")
    if any(score <= 0 for score in scores):
        raise SystemExit(f"{path}: every sampled score must be positive")
    for index in range(n - 1):
        if scores[index] < scores[index + 1]:
            raise SystemExit(
                f"{path}: scores are not nonincreasing at "
                f"indices {index + 1},{index + 2}"
            )
    return n, scale, scores


def parse_capacities(
    path: Path, expected_n: int, expected_scale: int
) -> tuple[list[int], list[int]]:
    values = read_integer_tokens(path)
    if len(values) < 2:
        raise SystemExit(f"{path} is missing its n/scale header")

    n, scale = values[:2]
    if n != expected_n:
        raise SystemExit(
            f"{path}: dimension mismatch; scores use n={expected_n}, "
            f"capacities use n={n}"
        )
    if scale != expected_scale:
        raise SystemExit(
            f"{path}: scale mismatch; scores use {expected_scale}, "
            f"capacities use {scale}"
        )

    body = values[2:]
    expected_count = 2 * n * n
    if len(body) != expected_count:
        raise SystemExit(
            f"{path}: expected {expected_count} capacities, found {len(body)}"
        )
    split = n * n
    return body[:split], body[split:]


def expected_capacities(
    n: int, scale: int, scores: list[int]
) -> tuple[list[int], list[int]]:
    ghost_scores = scores + [0]
    denominator_n2 = n * n
    q_capacities: list[int] = []
    r_capacities: list[int] = []

    for i in range(n):
        for j in range(n):
            h_i = ghost_scores[i]
            h_j = ghost_scores[j]
            h_next = ghost_scores[j + 1]
            denominator = (
                denominator_n2 * (h_i + h_j) * (h_i + h_next)
            )

            q_numerator = scale * h_i * (h_j - h_next)
            if q_numerator < 0:
                raise SystemExit(
                    f"derived q numerator is negative at ({i + 1},{j + 1})"
                )
            q_capacities.append(q_numerator // denominator)

            tail = n - j
            r_numerator = scale * (
                tail * h_j * (h_i + h_next)
                - (tail - 1) * h_next * (h_i + h_j)
            )
            if r_numerator < 0:
                raise SystemExit(
                    f"derived r numerator is negative at ({i + 1},{j + 1})"
                )
            r_capacities.append(r_numerator // denominator)

    return q_capacities, r_capacities


def compare_family(
    name: str, actual: list[int], expected: list[int], n: int
) -> None:
    for flat_index, (actual_value, expected_value) in enumerate(
        zip(actual, expected)
    ):
        if actual_value != expected_value:
            i, j = divmod(flat_index, n)
            raise SystemExit(
                f"{name}[{i + 1},{j + 1}] mismatch: "
                f"file has {actual_value}, expected {expected_value}"
            )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Verify dimensions, score monotonicity, scale, and every exact "
            "rounded q/r capacity used by the finite-rank certificate."
        )
    )
    parser.add_argument("scores", type=Path)
    parser.add_argument("capacities", type=Path)
    args = parser.parse_args()

    n, scale, scores = parse_scores(args.scores)
    actual_q, actual_r = parse_capacities(args.capacities, n, scale)
    expected_q, expected_r = expected_capacities(n, scale, scores)
    compare_family("q", actual_q, expected_q, n)
    compare_family("r", actual_r, expected_r, n)

    print(
        f"verified n={n} scale={scale} scores={len(scores)} "
        f"q_capacities={len(actual_q)} r_capacities={len(actual_r)}"
    )
    print(f"scores_sha256={sha256(args.scores)}")
    print(f"capacities_sha256={sha256(args.capacities)}")


if __name__ == "__main__":
    main()
