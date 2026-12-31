"""Run the original two fog commands with fresh output paths in this experiment."""
import argparse
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from legacy_rescore import HERE, LEGACY, sha_file, write_json


ARMS = {
    "source": ("baseline_fog", "train_net.py", "coco_instances_results.json"),
    "online": ("adapt_fog", "adapt_fog.py", "coco_instances_results_fog.json"),
}


def replay(base, arm):
    folder, script, predictions = ARMS[arm]
    source_log = base / "outputs" / folder / "run.log"
    transcript = source_log.read_text(encoding="utf-8", errors="replace")
    config = re.search(r"config_file='([^']+)'", transcript)[1]
    original = ast.literal_eval(re.search(r"opts=(\[.*?\]), wandb=False\)", transcript)[1])
    options = dict(zip(original[::2], original[1::2]))
    destination = HERE / "raw/fresh_replay" / arm
    complete = destination / "replay.json"
    if complete.exists():
        current = json.loads(complete.read_text())
        if sha_file(destination/"inference"/predictions) != current["predictions_sha256"]:
            raise ValueError("Previously replayed prediction file changed")
        print(f"Already completed {arm}", flush=True)
        return
    destination.mkdir(parents=True, exist_ok=True)
    options["OUTPUT_DIR"] = str(destination)
    command = [sys.executable, "-B", "-u", str(Path(__file__).with_name("legacy_torch.py")), str(base/"tools"/script),
               "--config-file", config, "--eval-only"]
    for key, value in options.items():
        command.extend((key, value))
    environment = os.environ.copy()
    environment.update(PYTHONDONTWRITEBYTECODE="1", WANDB_MODE="disabled", DETECTRON2_DATASETS=str(base/"datasets"),
                       MPLCONFIGDIR=str(HERE/".mpl"))
    start = time.perf_counter()
    log_path = destination/"command.log"
    if log_path.exists():
        attempts = len(list(destination.glob("attempt_*.log")))
        log_path.replace(destination/f"attempt_{attempts+1:02d}.log")
    with log_path.open("w", encoding="utf-8") as log:
        subprocess.run(command, cwd=base, env=environment, stdout=log, stderr=subprocess.STDOUT, check=True)
    output = destination/"inference"/predictions
    write_json(complete, dict(arm=arm, command=command, elapsed_s=time.perf_counter()-start,
               predictions_sha256=sha_file(output), archived_log_sha256=sha_file(source_log)))
    print(f"Completed {arm} fresh replay", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, default=LEGACY)
    parser.add_argument("--arm", choices=ARMS, action="append")
    args = parser.parse_args()
    for name in args.arm or ARMS:
        replay(args.legacy.resolve(), name)
