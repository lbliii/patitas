# Maintenance Baseline (60-Day GitHub Actions Snapshot)

Captured on **2026-12-24** from lbliii/patitas GitHub Actions history for runs created 2026-10-25 through 2026-12-24. The repository keeps 667 workflow runs, and the oldest is from 2026-12-12 16:46 UTC (11:46 AM ET), so the available window is about 12 days rather than a full 60 days. The newest PR or push runs are from 2026-12-21 00:44 UTC (2026-12-20 7:44 PM ET); scheduled Tests runs continue through 2026-12-24 08:01 UTC (3:01 AM ET). Use this for weekly flaky-test, CI-speed, and tech-debt maintenance.

## 1. CI workflow duration baseline (p50 / p90)

Durations are measured from run_started_at to updated_at for completed runs with conclusion success or failure.

| Workflow | Event | Sampled (success+failure / all) | Created window (UTC) | Success / Failure / Cancelled | Reruns (attempt > 1) | p50 | p90 |
|---|---|---:|---|---|---:|---:|---:|
| Tests | pull_request | 96/97 | 2026-12-13 .. 2026-12-21 | 92 / 4 / 1 | 3 | 0.7m (44s) | 1.1m (66s) |
| Tests | push | 65/66 | 2026-12-12 .. 2026-12-21 | 64 / 1 / 1 | 1 | 0.8m (45s) | 1.0m (58s) |
| Tests | schedule | 12/12 | 2026-12-13 .. 2026-12-24 | 11 / 1 / 0 | 0 | 0.7m (44s) | 1.0m (59s) |
| Type Check | pull_request | 97/97 | 2026-12-13 .. 2026-12-21 | 96 / 1 / 0 | 0 | 0.3m (17s) | 0.4m (25s) |
| Type Check | push | 66/66 | 2026-12-12 .. 2026-12-21 | 64 / 2 / 0 | 0 | 0.3m (17s) | 0.4m (26s) |
| Portable Markdown | pull_request | 79/99 | 2026-12-13 .. 2026-12-21 | 78 / 1 / 20 | 0 | 7.5m (447s) | 12.9m (776s) |
| Portable Markdown | push | 58/62 | 2026-12-13 .. 2026-12-21 | 58 / 0 / 4 | 0 | 7.7m (463s) | 13.1m (789s) |
| Deploy to GitHub Pages | pull_request | 86/88 | 2026-12-13 .. 2026-12-21 | 77 / 9 / 2 | 6 | 1.3m (80s) | 1.9m (114s) |
| Deploy to GitHub Pages | push | 64/66 | 2026-12-12 .. 2026-12-21 | 64 / 0 / 2 | 1 | 1.7m (104s) | 2.3m (140s) |
| Upload Python Package | release | 6/6 | 2026-12-13 .. 2026-12-21 | 6 / 0 / 0 | 0 | 1.9m (112s) | 2.0m (122s) |

Portable Markdown has the most cancelled PR runs (20 of 99); its concurrency group cancels superseded runs on the same ref. It is also the slowest workflow (p90 about 13 minutes).

## 2. Flaky-test and flaky-job inventory

Signals: reruns (attempt > 1), and failures that do not track a code change.

### A. Reruns

| Date (UTC) | Run ID | Workflow | Attempt 1 failure | Later attempt |
|---|---|---|---|---|
| 2026-12-13 | 49159610566 | Deploy to GitHub Pages (push main) | deploy: "Deployment failed, try again later." | passed |
| 2026-12-14 | 49193096090 | Deploy to GitHub Pages (PR) | "Install the isolated Furatena publisher": dependency resolution failed | failed again |
| 2026-12-14 | 49316826389 | Tests (PR), benchmarks | "Check thresholds": test_benchmark_parse_500kb 1003.0ms > 1000ms | passed |
| 2026-12-15 | 49596823676 | Deploy to GitHub Pages (PR) | publisher install: "No solution found" | passed |
| 2026-12-15 | 49598237069 | Tests (push main), benchmarks | "Check thresholds": 500kb 1008.0ms > 1000ms | passed |
| 2026-12-15 | 49663349061 | Deploy to GitHub Pages (PR) | publisher install: "No solution found" | passed |
| 2026-12-16 | 49682402107 | Deploy to GitHub Pages (PR) | publisher install: "No solution found" | passed |
| 2026-12-16 | 49682402096 | Tests (PR), benchmarks | "Check thresholds": 500kb 1003.5ms > 1000ms | passed |
| 2026-12-20 | 50624962958 | Deploy to GitHub Pages (PR) | "Verify published HTML, release tags and links": dependency resolution | cancelled on rerun |
| 2026-12-20 | 50678406546 | Tests (PR), benchmarks | "Check thresholds": 100kb 200.4ms > 200ms and 500kb 1020.1ms > 1000ms | passed |
| 2026-12-20 | 50685329608 | Deploy to GitHub Pages (PR) | "Check theme screenshots and keyboard controls": locator expected to be visible | passed |

### B. Other failures (deterministic for their branch, or environment)

| Date (UTC) | Run ID | Workflow | Failure |
|---|---|---|---|
| 2026-12-12 | 48999589933, 48999632612 | Type Check (push main) | ty |
| 2026-12-12 | 48999632577 | Tests (push main) | ty and ruff |
| 2026-12-13 | 49126447282 | Tests (schedule) | ty and ruff |
| 2026-12-13 | 49128974958, 49128975051 | Type Check, Tests (PR codex/furatena-docs-rollout) | ty and ruff |
| 2026-12-17 | 50111927427, 50111927674 | Portable Markdown, Tests (PR furatena-build-command) | ModuleNotFoundError furatena; fura invalid choice 'build' (branch issue) |
| 2026-12-17 | 50180726488 | Deploy to GitHub Pages (PR) | publisher install: "No solution found" |
| 2026-12-20 | 50621887427 | Tests (PR codex/patitas-docs-first-visit) | tests/test_first_visit.py::test_printed_examples[site/content/docs/directives/_index.md] |
| 2026-12-20 | 50634736833, 50638646805, 50685178815 | Deploy to GitHub Pages (PR) | publisher install: "No solution found" |
| 2026-12-20 | 50634961401 | Deploy to GitHub Pages (PR) | tests/test_pages.py::test_published_links_and_version_tags: _nav/en/api/sidebar.html missing anchor #page-content |
| 2026-12-20 | 50635466375, 50636233097 | Deploy to GitHub Pages (PR) | "Check theme screenshots and keyboard controls": locator expected to be visible |
| 2026-12-20 | 50662818399 | Tests (PR codex/discovery-examples-dec20) | tests/test_first_visit.py::test_printed_examples[site/content/use-cases/outline.md] |
| 2026-12-21 | 50700944791 | Deploy to GitHub Pages (PR) | slow render: views/doc.html about 115ms > 100ms threshold |

### C. Main after merge

Push-to-main failures in the window are the 2026-12-12 Type Check and Tests failures on the first commits that have Actions history (ty and ruff), and one benchmark threshold miss on main (49598237069) that passed on rerun. No push-to-main Pages run failed.

### Top candidates

1. **Benchmarks "Check thresholds"** - 4 runs (3 PR, 1 push to main) failed with parse benchmarks just over the 1000 ms or 200 ms limits (1003 to 1020 ms) and passed on rerun. Timing on shared runners sits close to the thresholds. These are job-level flakes, not individual test flakes.
2. **Pages "Install the isolated Furatena publisher"** - 8 failed runs with dependency resolution errors ("No solution found"); several passed on rerun, one failed again (49193096090). Depends on published package availability.
3. **Pages theme screenshots and render timing** - screenshot locator failures on docs PRs (some passed on rerun), and one "slow render" threshold miss at about 115 ms > 100 ms.
4. One-off: Pages deploy "Deployment failed, try again later." on main, passed on rerun.

## 3. CI parity (pull request vs push to main)

- .github/workflows/tests.yml (Tests) runs on pull_request and push to main with the same jobs for both: test (3.14 with GIL on, 3.14t with GIL off, plus coverage on 3.14t), typecheck, lint, commonmark-spec, and benchmarks including "Check thresholds". The slow-tests job, and the parallel-scaling and memory benchmark steps, run only on schedule (nightly) or workflow_dispatch. That is the same for PRs and pushes, so PR CI is not weaker than push CI, but perf-bound and differential-fuzz tests only run nightly.
- Type Check (ty.yml) runs on pull_request and push to main. Portable Markdown runs on pull_request, merge_group, push to main, and workflow_dispatch. Deploy to GitHub Pages runs on pull_request and push to main; only push to main uploads and deploys the Pages artifact, while PRs save a preview artifact.
- The main-protection ruleset (id 12579008) requires a pull request (0 approvals) and blocks deletion and force pushes, but lists no required status checks and no merge queue.
- **Recommendation:** no workflow change is needed for PR-vs-push parity. Consider adding required status checks to the ruleset so a red PR cannot merge. Any ruleset change is the owner's decision. TODO(lawrence): decide whether CI checks should be required on main.
