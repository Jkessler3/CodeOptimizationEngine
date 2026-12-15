"""Compare deterministic workload executables; retain raw timing evidence."""
import argparse
import hashlib
import json
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

from . import __version__


def invoke(argv, cwd, timeout):
    if not isinstance(argv, list) or not argv or not all(isinstance(x, str) for x in argv):
        raise ValueError("commands must be nonempty argument arrays")
    start = time.perf_counter_ns()
    result = subprocess.run(argv, cwd=cwd, capture_output=True, timeout=timeout, check=False)
    elapsed = time.perf_counter_ns() - start
    if result.returncode:
        raise RuntimeError(f"command failed ({result.returncode}): {argv[0]}: "
                           f"{result.stderr.decode(errors='replace')[-2000:]}")
    if not result.stdout:
        raise RuntimeError("workload must emit deterministic nonempty result")
    return elapsed, hashlib.sha256(result.stdout).hexdigest(), result.stderr.decode(errors="replace")


def compare(manifest, root):
    variants = manifest["variants"]
    if len(variants) < 2 or len({v["name"] for v in variants}) != len(variants):
        raise ValueError("provide at least two uniquely named variants; first is reference")
    repeats = manifest.get("repeats", 9)
    warmups = manifest.get("warmups", 2)
    timeout = manifest.get("timeout_seconds", 120)
    if type(repeats) is not int or repeats < 3 or type(warmups) is not int or warmups < 0 or timeout <= 0:
        raise ValueError("invalid repeat, warmup, or timeout setting")
    results = {v["name"]: {"samples_ns": [], "stderr": []} for v in variants}
    oracle = None
    for i in range(warmups + repeats):
        # Rotate execution order so the reference does not always run first.
        order = variants[i % len(variants):] + variants[:i % len(variants)]
        for v in order:
            cwd = (root / v.get("cwd", ".")).resolve()
            elapsed, digest, stderr = invoke(v["argv"], cwd, timeout)
            if oracle is None:
                # First round starts with the reference.
                oracle = digest
            if digest != oracle:
                raise RuntimeError(f"observable output mismatch: {v['name']}")
            if i >= warmups:
                results[v["name"]]["samples_ns"].append(elapsed)
                results[v["name"]]["stderr"].append(stderr)
    baseline = statistics.median(results[variants[0]["name"]]["samples_ns"])
    for entry in results.values():
        samples = entry["samples_ns"]
        middle = statistics.median(samples)
        entry.update(median_ns=middle, min_ns=min(samples), max_ns=max(samples),
                     median_absolute_deviation_ns=statistics.median(abs(x-middle) for x in samples),
                     observed_ratio=baseline/middle)
    return {"schema": 1, "status": "output_match", "engine": __version__,
            "host": {"platform": platform.platform(), "machine": platform.machine(),
                     "python": platform.python_version()},
            "stdout_sha256": oracle, "manifest": manifest, "results": results,
            "measurement": "host process wall time including launch and output",
            "qualification": "output equality on this workload only; not proof of equivalence or merge approval"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        result = compare(manifest, args.manifest.resolve().parent)
        result["manifest_sha256"] = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"comparison refused: {exc}", file=sys.stderr)
        return 1
    for name, entry in result["results"].items():
        print(f"{name}: {entry['median_ns']/1e6:.3f} ms, observed ratio {entry['observed_ratio']:.3f}x")
    print(f"Evidence: {args.output}; no automatic acceptance")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
