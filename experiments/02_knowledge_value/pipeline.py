"""Resume the detector experiment from validated replay, trajectory and analysis artifacts."""
import argparse
import fcntl
import json
from pathlib import Path
import subprocess
import sys
import time

from legacy_rescore import HERE, LEGACY, write_json


RAW = HERE / "raw"
PROTOCOL = HERE / "frozen/protocol.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run(base, script, *args):
    command = [sys.executable, "-B", "-u", str(HERE/script), "--legacy", str(base), *map(str, args)]
    print("Running", script, *args, flush=True)
    subprocess.run(command, check=True)


def render():
    for script in ("figures.py", "report.py"):
        subprocess.run([sys.executable, "-B", "-u", str(HERE/script)], check=True)


def choose_batch(base, protocol):
    path = HERE / "frozen/effective_batch.json"
    if path.exists():
        return read(path)["batch"]
    import torch
    candidates = [protocol["batch_requested"], *protocol["authorized_memory_fallback"]]
    trials = []
    for batch in candidates:
        free, total = torch.cuda.mem_get_info()
        try:
            run(base, "maturity.py", "--smoke", "--seed", 1729, "--batch", batch)
        except subprocess.CalledProcessError as error:
            if error.returncode != 75:
                raise RuntimeError(f"Batch-{batch} preflight failed. Diagnose the recorded error before continuing.") from error
            trials.append(dict(batch=batch, passed=False, reason="CUDA out of memory on the padding stress batch"))
            continue
        record = RAW/f"maturity/dev/archive_fog/smoke_isolated_batch{batch}/1729/0016_measurement.json"
        result = read(record)
        # Keep headroom for shape variation and the allocator above its active bytes.
        allowed = result["peak"] + 512 * 1024**2 <= free
        trials.append(dict(batch=batch, peak_bytes=result["peak"], available_before=free,
                           total_device_bytes=total, passed=allowed, note="512 MiB minimum headroom"))
        if allowed:
            write_json(path, dict(batch=batch, trials=trials, decision_scope="preflight memory and no AP"))
            return batch
    raise RuntimeError(f"Device has insufficient preflight memory headroom: {trials}")


def main(base, wait):
    start = time.monotonic()
    online = RAW/"fresh_replay/online/replay.json"
    if wait:
        while not online.exists() and time.monotonic()-start < wait*60:
            time.sleep(5)
        if not online.exists():
            raise TimeoutError("The already-started historical online replay has not produced its completion marker")
    run(base, "legacy_rescore.py")
    run(base, "legacy_replay.py")
    run(base, "audit_archives.py")
    if not (RAW/"fresh_replay/verification.json").exists():
        run(base, "score.py", "--fresh", "--workers", 2)
    render()
    protocol = read(PROTOCOL)
    batch = choose_batch(base, protocol)
    primary = protocol["primary_condition"]
    for seed in protocol["order_seeds"]:
        run(base, "maturity.py", "--condition", primary, "--batch", batch, "--seed", seed)
        run(base, "score.py", "--workers", 2)
        render()
    for condition in protocol["environment_conditions"]:
        name = condition["name"]
        if name != primary:
            run(base, "maturity.py", "--condition", name, "--batch", batch, "--screen")
    run(base, "score.py", "--workers", 3)
    selection_file = HERE/"analysis/selection.json"
    selection = read(selection_file)
    for condition in selection["need_development_orders"]:
        run(base, "maturity.py", "--condition", condition, "--batch", batch)
    if selection["need_development_orders"]:
        run(base, "score.py", "--workers", 3)
        selection = read(selection_file)
    if not selection["frozen_selection_ready"]:
        raise ValueError("Required development evidence is missing")
    if selection["selected"]:
        condition = selection["selected"]
        run(base, "transfer.py", "--condition", condition, "--batch", batch, "--seed", 1729)
        run(base, "maturity.py", "--condition", condition, "--phase", "confirm", "--batch", batch)
        run(base, "transfer.py", "--condition", condition, "--phase", "confirm", "--batch", batch)
    else:
        run(base, "transfer.py", "--condition", primary, "--batch", batch, "--seed", 1729)
    run(base, "score_transfer.py")
    render()
    audit = read(HERE/"frozen/audit_plan.json")
    failures = []
    for item in audit["variants"]:
        try:
            run(base, "maturity.py", "--batch", batch, "--audit", item["name"])
        except subprocess.CalledProcessError as error:
            failures.append(dict(variant=item["name"], exit_code=error.returncode))
            print(f"Diagnostic {item['name']} exited with code {error.returncode}; see the pipeline log.", flush=True)
    write_json(RAW/"audit_failures.json", failures)
    run(base, "score.py", "--workers", 3)
    run(base, "score_transfer.py")
    run(base, "uncertainty.py")
    render()
    write_json(RAW/"pipeline_complete.json", dict(completed=True, failed_diagnostics=failures,
                                                 selected_condition=selection["selected"], effective_batch=batch))


def already_finished():
    marker = RAW/"pipeline_complete.json"
    if marker.exists() and not read(marker)["failed_diagnostics"]:
        return True
    # Earlier pipeline invocations may have started before the marker was added.
    analysis = HERE/"analysis"
    required = (analysis/"paired_intervals.json", analysis/"recovery.csv", RAW/"audit_failures.json")
    return all(p.is_file() for p in required) and not read(required[-1]) and len(list((HERE/"figures").glob("fig*.pdf"))) == 8


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, default=LEGACY)
    parser.add_argument("--wait-replay-minutes", type=int, default=0)
    parser.add_argument("--wait-for-lock", action="store_true", help="Wait for the current study runner to finish before resuming")
    args = parser.parse_args()
    RAW.mkdir(exist_ok=True)
    with (RAW/"pipeline.lock").open("a", encoding="utf-8") as lock:
        if args.wait_for_lock:
            print("Waiting for the exclusive study runner lock", flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX if args.wait_for_lock else fcntl.LOCK_EX | fcntl.LOCK_NB)
        if already_finished():
            print("All planned measurements and reports are already present", flush=True)
        else:
            main(args.legacy.resolve(), args.wait_replay_minutes)
