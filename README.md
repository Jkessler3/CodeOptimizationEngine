# Code Optimization Engine

A host-side tool for evaluating software optimization candidates with reproducible workload evidence. The first iteration compares already-built alternatives against deterministic reference output, retains raw timing samples, and reports observed ratios. Python 3.11+; no external Python packages.

## First run

From the repository root:

```sh
python3 -m unittest discover -s tests -v
python3 -m codeopt examples/smoke.json --output artifacts/smoke.json
```

The smoke workload only checks the evaluator. Its timings include process startup and must not be interpreted as an application speedup.

## Experiment contract

- Build reference and candidates separately using equivalent toolchains and settings. Pin source identities and record them in the manifest.
- List the reference first. Every variant must emit exactly the same deterministic, nonempty standard output. A nonzero exit, timeout or output difference rejects the experiment.
- Define workload commands as argument arrays. Use trusted local commands only. No shell commands are evaluated by the engine.
- Warm up and rotate execution order, retaining every sample. Measurements are host process wall times; batch substantial work inside each benchmark executable.
- Keep source-specific validation independent of candidate generation. Passing a workload here does not prove semantic equivalence, satisfy target integration gates, or authorize a merge.
- Store private target configurations, source, patches and logs outside this public project or in ignored local paths. Review provenance before publishing any experiment report.

## Development direction

1. Independent target adapter and build receipts.
2. Bounded candidate generation; initially use manually authored alternatives.
3. Isolated worktree management and source identity checks.
4. Target-specific operation counts and guest/native measurements.
5. Resource and correctness gates; no automatic integration until the evaluator is separately validated.
