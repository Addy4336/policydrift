"""Drive the final test run to the end, score it and build paper/test.

Run from the repository root:  uv run --no-sync python scripts/finish_final.py

It runs each final config once per model in order (the two models in parallel, since the rate
limits are per model), reruns a config while any answer is missing (the cache holds every answer
received, so a rerun only asks for what failed), waits out free-tier quota errors, then scores the
runs, writes paper/runs.test.yaml and builds paper/test/. Safe to stop and start again.

``--once`` is for a daily scheduled job (``.github/workflows/final-run.yml``): no waiting. Each
config gets one attempt; a chain stops for the day at the first config still missing answers (the
daily quota is spent). Attempts are counted in ``.cache/final_state.json``. Pre-registration
section 10 treats answers still missing after the retries as ``missing`` (excluded, not refusals):
a config is accepted with missing answers after ``ACCEPT_AFTER`` daily attempts if at most
``ACCEPT_SHARE`` of its answers are missing. Exit code 0 means paper/test/ was built, 3 means come
back tomorrow.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ["gemini-flash-lite", "gemini-35-flash-lite"]  # gpt-oss-20b dropped (deviation log)
ORDER = [
    "test-baseline-{m}",
    "test-m-a1-{m}-r3",
    "test-m-a2-{m}-r3",
    "test-m-b-{m}-r3",
    "test-m-c-{m}",
]
# Gemini free-tier daily quotas reset at midnight Pacific time (08:00 UTC in winter).
NOT_BEFORE_UTC = (8, 5)
RETRY_WAIT_S = 1800
MAX_ATTEMPTS = 12
STATE = ROOT / ".cache" / "final_state.json"
ACCEPT_AFTER = 3  # daily attempts before remaining missing answers are accepted (section 10)
ACCEPT_SHARE = 0.05  # at most this share of a config's answers may be missing


def log(msg: str) -> None:
    print(f"{datetime.now(UTC):%H:%M:%S}Z {msg}", flush=True)


def newest_run(name: str) -> Path | None:
    runs = sorted(r for r in (ROOT / "runs").glob(f"{name}-2*") if (r / "run.json").exists())
    return runs[-1] if runs else None


def missing_answers(run: Path) -> int:
    with (run / "answers.jsonl").open(encoding="utf-8") as f:
        return sum(1 for line in f if line.strip() and json.loads(line)["status"] != "ok")


def answers(run: Path) -> int:
    with (run / "answers.jsonl").open(encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def load_state() -> dict[str, int]:
    if STATE.exists():
        data: dict[str, int] = json.loads(STATE.read_text(encoding="utf-8"))
        return data
    return {}


def save_state(state: dict[str, int]) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def done(name: str, state: dict[str, int]) -> bool:
    """Complete, or accepted with a few answers missing after enough daily attempts."""
    run = newest_run(name)
    if run is None:
        return False
    left = missing_answers(run)
    if left == 0:
        return True
    return state.get(name, 0) >= ACCEPT_AFTER and left <= ACCEPT_SHARE * answers(run)


QUOTA_STREAK = 12  # this many missing answers in a row means the daily quota is spent


def latest_dir(name: str) -> Path | None:
    """Newest run directory of a config, finished or still running."""
    runs = sorted((ROOT / "runs").glob(f"{name}-2*"))
    return runs[-1] if runs else None


def quota_spent(run: Path | None) -> bool:
    if run is None or not (run / "answers.jsonl").exists():
        return False
    with (run / "answers.jsonl").open(encoding="utf-8") as f:
        tail = [json.loads(line)["status"] for line in f if line.strip()][-QUOTA_STREAK:]
    return len(tail) == QUOTA_STREAK and all(s != "ok" for s in tail)


def run_once(name: str) -> bool:
    """Run a config once. Returns False if it was stopped because the quota ran out; the
    answers received so far stay in the cache, so the next attempt only asks for the rest."""
    before = latest_dir(name)
    proc = subprocess.Popen(
        ["uv", "run", "--no-sync", "policydrift", "run", f"configs/final/{name}.yaml", "--final"],
        cwd=ROOT,
    )
    while proc.poll() is None:
        time.sleep(30)
        current = latest_dir(name)
        if current != before and quota_spent(current):
            log(f"{name}: {QUOTA_STREAK} failures in a row; quota spent, stopping this run")
            proc.terminate()
            try:
                proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                proc.kill()
            return False
    return True


def chain_once(model: str, state: dict[str, int]) -> bool:
    """One attempt per pending config. A config left with a few missing answers is retried on a
    later day; the chain stops for the day when the quota is spent."""
    finished = True
    for pattern in ORDER:
        name = pattern.format(m=model)
        if done(name, state):
            continue
        log(f"{name}: attempt {state.get(name, 0) + 1}")
        ran_through = run_once(name)
        state[name] = state.get(name, 0) + 1
        if done(name, state):
            log(f"{name}: complete")
            continue
        finished = False
        if not ran_through:
            log(f"{model}: stopping for today")
            return False
        run = newest_run(name)
        log(f"{name}: {missing_answers(run) if run else -1} answers missing; retry tomorrow")
    return finished


def run_config(name: str) -> None:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        run = newest_run(name)
        if run is not None and missing_answers(run) == 0:
            log(f"{name}: complete ({run.name})")
            return
        log(f"{name}: attempt {attempt}")
        subprocess.run(
            [
                "uv",
                "run",
                "--no-sync",
                "policydrift",
                "run",
                f"configs/final/{name}.yaml",
                "--final",
            ],
            cwd=ROOT,
            check=False,
        )
        run = newest_run(name)
        left = missing_answers(run) if run is not None else -1
        if left == 0:
            log(f"{name}: complete ({run.name if run else '?'})")
            return
        log(f"{name}: {left} answers missing (quota?); waiting {RETRY_WAIT_S // 60} min")
        time.sleep(RETRY_WAIT_S)
    log(f"{name}: giving up after {MAX_ATTEMPTS} attempts; the run stays incomplete")


def chain(model: str) -> None:
    for pattern in ORDER:
        run_config(pattern.format(m=model))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="one attempt per config, no waiting")
    once = ap.parse_args().once
    if once:
        state = load_state()
        with ThreadPoolExecutor(max_workers=len(MODELS)) as pool:
            finished = list(pool.map(lambda m: chain_once(m, state), MODELS))
        save_state(state)
        if not all(finished):
            log("not finished; the next daily run continues from the cache")
            return 3
        return build_outputs(state)
    now = datetime.now(UTC)
    start = now.replace(hour=NOT_BEFORE_UTC[0], minute=NOT_BEFORE_UTC[1], second=0, microsecond=0)
    if now < start:
        wait = (start - now).total_seconds()
        log(f"waiting {wait / 60:.0f} min for the Gemini daily quota to reset")
        time.sleep(wait)
    with ThreadPoolExecutor(max_workers=len(MODELS)) as pool:
        list(pool.map(chain, MODELS))
    return build_outputs(load_state())


def build_outputs(state: dict[str, int]) -> int:
    names = [p.format(m=m) for m in MODELS for p in ORDER]
    runs = [newest_run(n) for n in names]
    if not all(done(n, state) for n in names):
        log("some runs are incomplete; rerun this script later to finish them")
        return 1
    for run in runs:
        assert run is not None
        if not (run / "scores.jsonl").exists():
            log(f"scoring {run.name}")
            subprocess.run(
                ["uv", "run", "--no-sync", "policydrift", "score", str(run)], cwd=ROOT, check=True
            )
    manifest = ROOT / "paper" / "runs.test.yaml"
    lines = ["# Scored final test runs behind paper/test.", "split: test", "runs:"]
    lines += [f"  - runs/{r.name}" for r in runs if r is not None]
    manifest.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    subprocess.run(
        ["uv", "run", "--no-sync", "policydrift", "paper", "--manifest", str(manifest), "--final"],
        cwd=ROOT,
        check=True,
    )
    log("done: see paper/test/results.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
