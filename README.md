# Reproducible exact-integer verification of the 240-step score

This bundle supports a reproducible exact-integer computation for
Harmonic Ranking with the 240-level
piecewise-constant score function \(h^\star\) defined in the main
manuscript `../edge_weighted_oblivious_matching.tex`.

The bundle stores the score and rounded capacities, then recomputes a
maximum flow and its source-reachable residual cut. It does **not**
store a flow vector/decomposition or a cut set, so the manuscript
describes this artifact as a reproducible computation rather than as
an explicit flow certificate.

The 240 positive integers in `finite_rank_scores_n240.txt` are the step
heights of \(h^\star\). The additional value \(h_{241}=0\) is an
unsampled bookkeeping value used only to close the last cellwise
difference.

`generate_integer_scores.py` generates both the step heights and all
rounded network capacities. Python's `Decimal` is used only to select
the explicit integer heights. Once the heights have been selected, every
capacity is computed with Python integers by exact numerator/denominator
division:

```bash
python3 generate_integer_scores.py \
  240 finite_rank_scores_n240.txt finite_rank_capacities_n240.txt \
  --p 0.9938
```

The checked-in files need not be regenerated. Before running max flow,
verify the complete score-to-capacity input chain:

```bash
python3 verify_finite_rank_inputs.py \
  finite_rank_scores_n240.txt finite_rank_capacities_n240.txt
```

This verifier checks that both files use \(n=240\) and scale \(10^{12}\),
that exactly 240 step heights are present and are positive and
nonincreasing, and that every one of the \(240^2\) rounded \(q\)
capacities and \(240^2\) rounded \(r\) capacities is exactly the floor
of the rational formula in the manuscript. It also prints the SHA-256
hash of each input.

The max-flow/min-cut check itself uses only signed 64-bit integers. From
this directory, build and run it as follows:

```bash
c++ -O3 -std=c++17 -DNDEBUG \
  finite_rank_exact_certificate.cpp \
  -o finite_rank_exact_certificate

./finite_rank_exact_certificate finite_rank_capacities_n240.txt
```

The checker:

1. computes an integer maximum flow;
2. finds the source-reachable set in the terminal residual graph;
3. recomputes the capacity of the corresponding cut; and
4. aborts unless the two integers agree.

The expected output is:

```text
n=240 scale=1000000000000 flow_integer=698015475248 cut_integer=698015475248 value=0.698015475248 target_integer=698000000000 certified=YES residual_edges=55986240
```

Every finite capacity is
\(\lfloor 10^{12}c_e\rfloor\), so the reported value divided by
\(10^{12}\) is below the exact finite-network value. The accompanying
note proves that this exact cell-network value is a universal
approximation guarantee for Harmonic Ranking with \(h^\star\).

For the competitive lower bound, the feasible flow value is the
logically necessary part. The equal-valued residual cut proves
optimality in the rounded integer network and provides a consistency
check.

The \(n=240\) network has 115,202 vertices and 27,993,120 forward arc
slots (55,986,240 directed residual arcs). On a typical 64-bit build,
the residual-edge array alone occupies about 0.84 GiB; allow roughly
1.0--1.2 GiB of free memory. Runtime is hardware-dependent and can be
tens of minutes; on a constrained desktop it may exceed 15 minutes.
The verifier above is lightweight; the full max-flow run is the
memory- and time-intensive step.

## Manifest

| artifact | SHA-256 |
|---|---|
| `finite_rank_scores_n240.txt` | `74484a06d7419855f65b5998d86706e50fd61d4180c95b75a66bdebb8ac2b805` |
| `finite_rank_capacities_n240.txt` | `14a8abfa2d82996c3da54257f5e93455f2c4f8c54ec9e42d3b711957a402ae08` |
| `finite_rank_exact_certificate.cpp` | `c9f7923a9ebe1dd418c21a5785da2f3b28a5094e966f035b8769df783e376722` |
| `verify_finite_rank_inputs.py` | `d1b7a5f3bed5a973b080dae8f86ce8ed92ab00c2f032fa82697144d228c3e0b8` |
| `generate_integer_scores.py` | `5f7a657f8fc664e3838fe699e34b541d53938e9570af292fb36b9b754f12a6f7` |

The lightweight verification for this revision was run on Darwin
25.5.0 arm64 with Python 3.9.0. The C++ source requires C++17; it was
compiled successfully with Apple clang 21.0.0. Full maximum-flow
runtime and peak memory remain hardware-dependent, so no
machine-independent timing claim is made.
