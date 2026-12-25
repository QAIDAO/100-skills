# Contributing to 100-skills

We welcome solutions to any of the 100 open problems, discussions on problem statements, quantitative acceptance gates, and classical baselines, as well as **negative results**. A reproducible failure analysis under a fixed compute or shot budget saves the community from repeating dead ends.

## Challenge and judging

The four-week pilot is in preparation. Dates and reviewers are pending. The open collection remains available to individuals and teams. Report AI tools, their use, manual checks, external sources and licenses. Authors remain responsible. Use an alias if desired and obtain consent for assisted submissions. Remove secrets, personal paths and restricted data.

1. Submit the target and version, environment, steps and redacted output via [Issue or PR](solutions/REPRODUCE.md). Installation reports and starter runs earn separate credit. Neither qualifies a solution for promotion.
2. Judges check inputs, controls, budget, errors and stopping rules against the version claimed. Report complete, partial or changes requested. Negative or inconclusive findings can complete a task. Keep the original problem open. Change thresholds only in a new version.
3. A non-author reruns the specified solution independently. Verify identity, conflicts, revision, input hashes, logs and every required metric. Document limits and accepted claims. Retain old records and request missing evidence. No automatic promotion. For [skills](skills/README.md), also verify independent inputs, failure boundaries and a held-out run.
4. During the event aim to acknowledge within 2 working days and return a first decision within 5 working days of complete evidence. Use the [receipt](milestones/REVIEW.md) with owner, reasons, gaps and next date. Appeal on the original thread within 5 working days of publication. A fresh reviewer checks the cited rule and records corrections.

Rank only research submissions passing all hard gates on the same card, version and budget. Award 30 for fair controls, 25 for statistical evidence, 25 for reproducibility and 20 for insight and reuse. Give zero, half or full credit for absent, partial or fully verifiable evidence. Two independent judges give reasons and average their scores. Ties stand. On pass disagreement or a gap over 15 points, a third judge adjudicates under the original rules. Use the median of three scores.

Authors, teammates and interested parties recuse. Pending reproductions may be shown but cannot win. Suspend ranking if judges are unavailable. Maintainer examples are calibration only. Recognize independent checks, useful bug reports, rigorous negative results, engineering and reusable methods separately. Credit duplicate reports for the same version and environment together. Do not rank by votes or PR counts.

## Quick Start (First Contribution)

The easiest first contribution is an **independent reproduction** of one of the reference solutions: one command runs its `--check` mode and appends a reproduction record to `review.json` (see [solutions/REPRODUCE.md](solutions/REPRODUCE.md); no domain background needed, and a zero-install [GitHub Codespace](https://codespaces.new/QAIDAO/100-skills?quickstart=1) is available). Beyond that, start from the entry track ([starters/README.md](starters/README.md)). All 5 warmup problems (`B14`, `B16`, `B22`, `C07`, `F16`) use public inputs and run on a laptop CPU with Python 3.12:

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r starters/requirements.txt
python -B starters/B16/run.py
```

In under a minute, each starter downloads its pinned public input, verifies its SHA-256 hash, reproduces the reference numbers, and checks every required metric against `expected.json` (or run all 5 starters via `mise run starters`).

### Reporting a reproduction

No fork is needed. In the same environment, check a full solution you did not write:

```bash
python -B release/tools/record_reproduction.py solutions/C07/qaidao-kraus-step-vs-eigenreadout --reviewer "Your Name" --dry-run
```

It runs the solution's own acceptance checks and prints the paths of `reproduction.json` and `run.log` in a temporary directory. Nothing in the repository changes. A downloaded ZIP works too: without a commit hash the record keeps file SHA-256 values, so say when or where you downloaded it. Remove private paths and tokens from the log, then attach both files to the [bilingual report form](https://github.com/QAIDAO/100-skills/issues/new?template=reproduction.yml). Failed runs and failed installs are useful reports too. Tool output and most linked guides are in Chinese. Reports in English are welcome.

## Submitting a Solution

1. Pick a problem from [problems/INDEX.md](problems/INDEX.md) (or browse by domain, 8 quantum method families, and readiness on [qaidao.github.io/100-skills](https://qaidao.github.io/100-skills/)), or claim a `ready` milestone task from [milestones/README.md](milestones/README.md).
2. Scaffold a solution directory:

   ```bash
   python3 -I release/tools/new_solution.py <PROBLEM_ID> <your-name>-<short-slug> --author "Your Name"
   ```

   Use ASCII letters, digits, `.`, `_`, or `-` for `<your-name>-<short-slug>`. The tool creates `code/`, `SOLUTION.md`, `solution.json`, `review.json`, and `REVIEW.md` from [solutions/_template/](solutions/_template/SOLUTION.md), pins `problem_revision` to the current commit (supporting both `jj` and `git`), maps a default `method.family` from `track.methods`, and pre-fills public input URLs and hashes.
3. Complete `SOLUTION.md` (all five required sections non-empty, with valid relative links) and `solution.json` (`schema_version: 2`):
   - **Controlled `method.family`**: must be one of `vqe`, `qpe`, `sqd`, `dynamics`, `annealing`, `amplitude-estimation`, `qlsa`, or `embedding`.
   - **Explicit units**: every entry in both `results` and `baseline_comparison` must include a non-empty `unit` string (e.g., `Ha`, `kJ/mol`, `eV`, `shots`, or `无量纲` for dimensionless quantities).
   - **Scoped contributions**: partial scope is welcome—state clearly what is covered and what is omitted in `scope` and `## 局限`. See [solutions/README.md](solutions/README.md) for 6 reference examples.
4. Rebuild the two web pages (they embed the solution list, so CI fails if you skip this), then run the validator. With `mise`, use `mise run build && mise run check`:

   ```bash
   python3 -I release/tools/build_promo.py --out release/promo
   python3 -I release/tools/build_showcase.py --out release/showcase
   python3 -I release/tools/check_submissions.py --root .
   ```

   Commit the changes in `release/promo/` and `release/showcase/` with your solution. Run it again after changing the title, authors or review record. If these pages conflict with `main`, merge `main` and rebuild instead of resolving by hand.

   Validation checks metadata completeness, controlled vocabularies, numeric types, relative links, local code paths, input SHA-256 hashes, run commands, wall time, and seed/uncertainty notes. It does **not** certify scientific validity or independent reproduction.
5. Commit with a DCO sign-off (`Signed-off-by: Name <email>`, e.g., `git commit -s`) and open a Pull Request.

Code may live inside your solution's `code/` directory (files ≤ 5 MB; adding a `--check` fast verification flag is encouraged) or in an external repository referenced via `{"repository": "<URL>", "commit": "<hash>"}`. Never commit large datasets; provide public download URLs and SHA-256 hashes instead.

`contribution_type` must be one of `reproduction`, `baseline`, `method-comparison`, `failure-analysis`, `hardware-validation`, `input-curation` or `literature`. The last two may have an empty results list. When a result cannot be computed, set `value` to `null` and add a `status` (`not_evaluable` or `skipped`) and a `reason`.

## CI Checks & Execution Boundaries

Pull Requests run two workflow tiers:

- **`check` workflow (runs on all PRs without executing untrusted submission code)**: read-only verification of problem/page synchronization, repository-wide Markdown relative links, submission/skill schema compliance, DCO sign-off, and multi-viewport Playwright checks for both web pages.
- **`starters` workflow (runs when `starters/` or `solutions/` change)**: executes all `starters/*/run.py` benchmarks and solution scripts supporting `--check` on a CI runner with read-only repository permissions with cached `uv` dependencies (first-time fork PRs require maintainer approval under standard GitHub Actions security policy).

## Editing Problems & Rebuilding Pages

For scoped bounty tests, `BENCHMARK.md` contains the protocol and `input.json` the data or manifest. The `benchmark` field in `problem.json` pins the question and input SHA-256. A record with `archived_version` retains an earlier test and its own gates. Use the top-level `acceptance_gates` for the current research question. Check the interactive platform for availability.

The public sources under `problems/<domain>/<id>/` include `problem.json`, `BACKGROUND.md`, `REFERENCE.md` and `*.svg`. The build generates `PROBLEM.md`, `INDEX.md`, [the research index](problems/RESEARCH.md) and both HTML catalogs.

For `research` entries, point `source` at the published DOI record in `sources`. Include the online publication date, the evidence consulted and a narrow statement of what the source supports. Record the application, the relationship to the paper, the open question, the input and the held-out comparison separately. Document any [CPU control](starters/benchmarks/README.md) and its limits. Report the problem version, the inputs actually used and which answers were already known when choosing parameters.

Use `scale` for the model size, grid or sample count and `tags` for searchable terms. Include `first_author`, `author_count` and `access_level` in the paper record. Identify the version and page or section with `evidence_url` and `locator`. Omit those two fields for abstract-only evidence.

Register new controls in [solvers.json](starters/benchmarks/solvers.json). Record sources, byte counts and SHA-256 hashes for data files in [inputs.json](starters/benchmarks/inputs.json). Run `mise run calibrations` with `BENCHMARK_INPUT_DIR` set for tests that require downloaded data.

1. Edit the source files and increment `version` in `problem.json`.
2. Regenerate and verify all derived artifacts (or run `mise run build && mise run check`):

   ```bash
   python3 -I release/tools/build_problems.py
   python3 -I release/tools/build_promo.py --out release/promo
   python3 -I release/tools/build_showcase.py --out release/showcase
   python3 -I release/tools/selftest.py
   ```

## Review, Independent Reproduction, and Skill Distillation

Four concerns are tracked separately:

| Concern | File | Author | Values |
|---|---|---|---|
| Research claim (`claims.conclusion`) | `solution.json` | Solution author | `supported`, `refuted`, `inconclusive`, `not_applicable` |
| Milestone status (`claims.milestone_status`) | `solution.json` | Solution author | `completed`, `partial`, `not_completed` |
| Review status (`status`) | `review.json` + `REVIEW.md` | Reviewer | `unreviewed`, `needs_changes`, `reviewed`, `independently_reproduced`, `accepted` |
| Original problem status (`application_status`) | `review.json` | Maintainer | `open`, `completed` |

- Submissions merge as `unreviewed` after format validation so others can reproduce them.
- `reviewed` requires passing format validation, a response to all five acceptance criteria, and a classical baseline that uses the same model or data as the tested method.
- `independently_reproduced` requires a reviewer **other than the author** (checked case-insensitively and ignoring `@` prefixes) to re-run the submission, log a `kind: reproduction` record in `review.json` (`schema_version: 1`), and complete `REVIEW.md` without placeholders. Every metric must be within tolerance.
- `accepted` requires an independent reproduction plus accurately stated conclusions and limits. `accepted_claims` lists the exact claims adopted, which are then added to the problem's existing references. Merging a PR is not acceptance.
- Once at least 2 `accepted` solutions accumulate in the same `method.family` across ≥ 2 problems (or ≥ 2 independent inputs) with documented failure boundaries, they can be distilled into a reusable skill under `skills/<skill-name>/SKILL.md` (see [skills/README.md](skills/README.md) and [skills/_template/SKILL.md](skills/_template/SKILL.md)), validated automatically by `check_submissions.py`, crediting all source authors.

## Claiming a Task

Claim a [milestone task](milestones/README.md) with the "认领任务" (claim a task) issue form and give the date of your first update, ideally within two weeks. Claims are not exclusive, so others may still submit independently. If a claim goes quiet past its date, maintainers will ask before releasing it.

## License & DCO

- Problem statements, figures, and documentation: **CC BY 4.0** ([LICENSE-CONTENT](LICENSE-CONTENT)).
- Code (including submitted solution code): **Apache-2.0** ([LICENSE](LICENSE)); solutions may also declare `MIT` or `BSD-3-Clause` in `solution.json`.
- Citation metadata is provided in [CITATION.cff](CITATION.cff). Every commit requires a [Developer Certificate of Origin](https://developercertificate.org/) `Signed-off-by` line, which `git commit -s` adds (GitHub noreply addresses are fine). If the `dco` check fails, run `git rebase --signoff origin/main` on your branch and update it with `git push --force-with-lease`. For full Chinese guidelines, see [CONTRIBUTING.md](CONTRIBUTING.md).
