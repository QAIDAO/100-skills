# Contributing to 100-skills

We welcome solutions to any of the 100 open problems, discussions on problem statements and acceptance criteria, and **negative results**. A well-documented failure under a fixed compute/shot budget saves others from repeating dead ends.

## Quick Start (First Contribution)

Start from the entry track ([starters/README.md](starters/README.md)). Warmup problems use public inputs and run on a laptop CPU:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r starters/requirements.txt
python starters/B16/run.py
```

In ~40 seconds, this downloads the pinned public input, verifies its SHA-256 hash, reproduces the `B16` reference numbers (CAS(2e,2o) CASCI and 2-qubit VQE energies), and checks every required metric against `starters/B16/expected.json`.

## Submitting a Solution

1. Pick a problem from [problems/INDEX.md](problems/INDEX.md) (or claim a scoped milestone task from [milestones/README.md](milestones/README.md)).
2. Scaffold a solution directory:

   ```bash
   python3 -I release/tools/new_solution.py <PROBLEM_ID> <your-name>-<short-slug> --author "Your Name"
   ```

   Use ASCII letters, digits, `.`, `_`, or `-` for the directory name. The tool copies [solutions/_template/](solutions/_template/SOLUTION.md), pins `problem_revision` to the current commit, and fills in public input hashes when available.
3. Fill in `SOLUTION.md` and `solution.json` (`schema_version: 2`). Partial scope is welcome—state clearly what is covered and what is not in `scope` and the Limitations section. See [solutions/B16/qaidao-vqe-shot-budget/SOLUTION.md](solutions/B16/qaidao-vqe-shot-budget/SOLUTION.md) for an example.
4. Run the local validator:

   ```bash
   python3 -I release/tools/check_submissions.py --root .
   ```

   Passing validation checks metadata, numeric types, local code paths, input SHA-256 hashes, run commands, wall time, and seed/uncertainty notes. It does **not** certify scientific validity or independent reproduction.
5. Commit with a DCO sign-off (`git commit -s` or `Signed-off-by: Name <email>` in the commit message) and open a Pull Request.

Code may live inside your solution directory (files ≤ 5 MB) or in an external repository referenced via `{"repository": "<URL>", "commit": "<hash>"}`. Do not commit large datasets; provide download URLs and SHA-256 hashes instead.

## Editing Problems

The public source of truth lives under `problems/<domain>/<id>/`: `problem.json`, `BACKGROUND.md`, `REFERENCE.md`, and `*.svg`. Do **not** edit `PROBLEM.md` or `release/promo/index.html` by hand.

1. Edit the source files and increment `version` in `problem.json`.
2. Regenerate derived artifacts:

   ```bash
   python3 -I release/tools/build_problems.py
   python3 -I release/tools/build_promo.py --out release/promo
   ```

3. Verify before opening a PR:

   ```bash
   python3 -I release/tools/build_problems.py --check
   python3 -I release/tools/build_promo.py --out release/promo --check
   ```

## Review, Independent Reproduction, and Acceptance

Four concerns are tracked separately:

| Concern | File | Author | Values |
|---|---|---|---|
| Research claim (`claims.conclusion`) | `solution.json` | Solution author | `supported`, `refuted`, `inconclusive`, `not_applicable` |
| Milestone status (`claims.milestone_status`) | `solution.json` | Solution author | `completed`, `partial`, `not_completed` |
| Review status (`status`) | `review.json` + `REVIEW.md` | Reviewer | `unreviewed`, `needs_changes`, `reviewed`, `independently_reproduced`, `accepted` |
| Original problem status (`application_status`) | `review.json` | Maintainer | `open`, `completed` |

- Merging a PR does **not** mean acceptance; submissions merge as `unreviewed` so others can reproduce them.
- `independently_reproduced` requires a reviewer **other than the author** to re-run the submission and log a `kind: reproduction` record in `review.json` (self-reproduction is rejected by CI).
- Once enough accepted solutions accumulate in a method family, they are distilled into reusable skills under `skills/` (see [skills/README.md](skills/README.md) and [skills/_template/SKILL.md](skills/_template/SKILL.md)), crediting all source authors.

## License & DCO

- Problem statements, figures, and documentation: **CC BY 4.0** ([LICENSE-CONTENT](LICENSE-CONTENT)).
- Code (including submitted solution code): **Apache-2.0** ([LICENSE](LICENSE)); solutions may also declare `MIT` or `BSD-3-Clause` in `solution.json`.
- Every commit requires a [Developer Certificate of Origin](https://developercertificate.org/) `Signed-off-by` line. For full Chinese guidelines, see [CONTRIBUTING.md](CONTRIBUTING.md).
