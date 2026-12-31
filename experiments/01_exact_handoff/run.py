"""Run matched detector policies using only frozen RGB imagery."""
import argparse
from collections import deque
import gc
import hashlib
import importlib
import json
import time

import numpy as np
from PIL import Image

from common import HERE, read_csv, sha_file, write_json, load_detector_environment
from kaho_source import predict_online
from kaho_tta import Online, System, cfg, check_state, decode_payload, encode_payload, identity, restore
from kaho_similarity import describe
import torch


FROZEN = HERE / "frozen"
RAW = HERE / "raw"
TRANSFER = ("P2", "P3")
compare = importlib.import_module("07_transfer").compare


def digest_state(module):
    digest = hashlib.sha256()
    for key, tensor in module.state_dict().items():
        digest.update(f"{key}/{tensor.dtype}/{tuple(tensor.shape)}\n".encode())
        digest.update(tensor.detach().cpu().contiguous().numpy().tobytes())
    return digest.hexdigest()


def timed(action):
    torch.cuda.synchronize()
    start = time.perf_counter_ns()
    value = action()
    torch.cuda.synchronize()
    return value, (time.perf_counter_ns() - start) / 1e6


def read_tiles(row):
    with Image.open(row["image"]) as image:
        rgb = image.convert("RGB")
    if rgb.size != (1024, 1024) or hashlib.sha256(rgb.tobytes()).hexdigest() != row["rgb"]:
        raise ValueError(f"Changed RGB parent {row['parent']}")
    tiles = []
    for i, expected in enumerate(row["tiles"]):
        x, y = 512 * (i % 2), 512 * (i // 2)
        tile = rgb.crop((x, y, x + 512, y + 512))
        digest = hashlib.sha256(tile.tobytes()).hexdigest() if tile.getbbox() else "blank"
        if digest != expected:
            raise ValueError(f"Changed tile {row['parent']}/{i}")
        if digest != "blank":
            tiles.append(np.array(tile))
    return torch.from_numpy(np.stack(tiles)).permute(0, 3, 1, 2).contiguous().cuda()


def predict(net, images):
    predictions = predict_online(net, images)
    net.features.clear()
    return predictions


def save_predictions(path, groups):
    temporary = path.with_suffix(".tmp.npz")
    names, lengths, parts = [], [], []
    for name, prediction in groups.items():
        names.append(name)
        lengths.append([len(p) for p in prediction])
        parts.extend(prediction)
    np.savez_compressed(temporary, names=np.array(names), lengths=np.array(lengths), boxes=np.concatenate(parts))
    temporary.replace(path)


def read_predictions(path):
    with np.load(path) as data:
        lengths = data["lengths"]
        boxes = data["boxes"]
        offsets = np.concatenate(([0], lengths.ravel().cumsum()))
        count = lengths.shape[1]
        return {name: [boxes[offsets[j]:offsets[j+1]] for j in range(i * count, (i+1) * count)]
                for i, name in enumerate(data["names"])}


def check_independent(a, b):
    if a is b:
        raise ValueError("Reused detector")
    def pointers(model):
        return {tensor.untyped_storage().data_ptr() for tensor in model.state_dict().values() if tensor.numel()}
    if pointers(a) & pointers(b):
        raise ValueError("Shared parameter or buffer storage")


def fresh_online(net, reference):
    stats = {layer: {name: value.clone() if isinstance(value, torch.Tensor) else value
                     for name, value in values.items()} for layer, values in reference["stats"].items()}
    online = Online(net, stats, reference["ref"])
    if online.ema or online.opt.state:
        raise ValueError("Adaptation history leaked from a previous UAV")
    check_state({key: item["mean"] for key, item in stats.items()}, online.means, exact=True)
    return online


class EventInputs:
    def __init__(self, rows, reference):
        self.event = rows[0]["event"]
        self.reference = reference
        self.panel = torch.cat([read_tiles(row) for row in rows if row["role"] == "panel"])
        self.stream = {row["parent"]: read_tiles(row) for row in rows if row["role"] == "adapt"}
        self.cache = RAW / self.event / "panel"
        self.cache.mkdir(parents=True, exist_ok=True)
        self.survey_cache = {}
        source = System()
        self.base_hash = digest_state(source.base)
        self.source_hash = digest_state(source.adapters)
        self.descriptors = self.describe_stream(source)

    @torch.no_grad()
    def describe_stream(self, net):
        net.bypass = True
        descriptors = {}
        for parent, tiles in self.stream.items():
            net(tiles.float() / 255)
            descriptors[parent] = torch.cat([net.features[str(k)].mean((2, 3)) for k in cfg["layers"]], 1).mean(0).cpu().numpy()
        net.bypass = False
        net.features.clear()
        return descriptors

    def new_detector(self):
        model = System()
        if digest_state(model.base) != self.base_hash or digest_state(model.adapters) != self.source_hash:
            raise ValueError("Detector did not start from the identical source")
        return model

    def evaluate(self, model, adapter, force=False):
        key = self.cache / f"{adapter}.npz"
        if force or not key.exists():
            result = predict(model, self.panel)
            if digest_state(model.adapters) != adapter:
                raise ValueError("Panel inference changed adapter state")
            if key.exists():
                past = read_predictions(key)["panel"]
                if compare(result, past)["equal_tiles"] != len(result):
                    raise ValueError("Changed predictions for the same registered state")
            else:
                save_predictions(key, {"panel": result})
        return key.stem

    def survey(self, model, adapter, parent):
        key = (adapter, parent)
        if key not in self.survey_cache:
            self.survey_cache[key] = predict(model, self.stream[parent])
        return self.survey_cache[key]


def run_policy(inputs, parents, seed, setting, policy, directory):
    done = directory / "measurements.json"
    if done.exists():
        saved = json.loads(done.read_text())
        if saved["parents"] != parents or saved["policy"] != policy or saved["seed"] != seed:
            raise ValueError(f"Resume provenance mismatch: {done}")
        for file, expected in saved["artifacts"].items():
            if sha_file(directory / file) != expected:
                raise ValueError(f"Changed run artifact: {directory / file}")
        return
    directory.mkdir(parents=True, exist_ok=True)
    interval = setting["interval"] // 4
    wanted = set(setting["milestones"])
    model, init_ms = timed(inputs.new_detector)
    online = fresh_online(model, inputs.reference) if policy != "P0" else None
    adapter = inputs.source_hash
    window = deque(maxlen=cfg["window"])
    checkpoints, handoffs, updates, survey, artifacts = [], [], [], {}, {}
    initial = inputs.evaluate(model, adapter)
    checkpoints.append(dict(segment=1, offset=0, images=0, phase="start", adapter=adapter, panel=initial))
    for step, parent in enumerate(parents, 1):
        segment = (step - 1) // interval + 1
        offset = 4 * ((step - 1) % interval + 1)
        batch = inputs.stream[parent]
        survey[parent] = inputs.survey(model, adapter, parent)
        enabled = policy in ("P1", "P3", "P4") or (policy == "P2" and segment == 1)
        if enabled:
            diagnostics, adapt_ms = timed(lambda: online.step(batch.float() / 255))
            adapter = digest_state(model.adapters)
            if diagnostics["updated"]:
                window.append(parent)
        else:
            diagnostics, adapt_ms = {"updated": False}, 0.
        updates.append(dict(step=step, parent=parent, images=4 * step, segment=segment,
                            instance=1 if policy == "P4" else segment, opportunity=enabled,
                            adapt_ms=adapt_ms, adapter=adapter, **diagnostics))
        boundary = offset == 4 * interval and step < len(parents)
        if offset in wanted:
            panel = inputs.evaluate(model, adapter, force=boundary and policy in TRANSFER)
            checkpoints.append(dict(segment=segment, offset=offset, images=4*step,
                                    phase="end" if offset == 4 * interval else "adapt", adapter=adapter, panel=panel))
        if not boundary:
            continue
        before = adapter
        handoff = dict(boundary=segment, images=4 * step, before=before, payload_bytes=0,
                       serialize_ms=0., decode_ms=0., restore_ms=0., verify_ms=0., receiver_init_ms=0.,
                       independent=False, optimizer_reset=False, payload=None, payload_sha256=None)
        if policy != "P4":
            if digest_state(model.base) != inputs.base_hash:
                raise ValueError("Retiring detector base changed")
            receiver, handoff["receiver_init_ms"] = timed(inputs.new_detector)
            check_independent(model, receiver)
            handoff["independent"] = True
            adapter = inputs.source_hash
            if policy in TRANSFER:
                names = list(window)
                if len(names) < cfg["min_samples"]:
                    raise ValueError(f"Cannot serialize acquired state with {len(names)} contributors: {directory}")
                mean, var = map(torch.from_numpy, describe([inputs.descriptors[p] for p in names]))
                stamp = time.time_ns()
                payload, handoff["serialize_ms"] = timed(lambda: encode_payload(model, mean, var, names, seed, step, stamp))
                payload_file = directory / f"handoff_{segment}.kaho"
                payload_file.write_bytes(payload)
                raw = payload_file.read_bytes()
                if raw != payload:
                    raise ValueError("Serialized handoff changed on disk")
                decoded, handoff["decode_ms"] = timed(lambda: decode_payload(raw))
                if (decoded["seed"], decoded["step"], decoded["parents"], decoded["timestamp_ns"]) != (seed, step, names, stamp):
                    raise ValueError("Wrong predecessor checkpoint provenance")
                _, handoff["restore_ms"] = timed(lambda: restore(receiver, decoded))
                adapter, handoff["verify_ms"] = timed(lambda: digest_state(receiver.adapters))
                if before != adapter:
                    raise ValueError("Adapter hash differs after restoration")
                artifact_hash = hashlib.sha256(raw).hexdigest()
                artifacts[payload_file.name] = artifact_hash
                handoff.update(payload_bytes=len(raw), payload=payload_file.name, contributors=names,
                               payload_sha256=artifact_hash)
            online = fresh_online(receiver, inputs.reference) if policy in ("P1", "P3") else None
            handoff["optimizer_reset"] = online is not None
            model = receiver
            del receiver
            gc.collect()
        after_panel = inputs.evaluate(model, adapter, force=policy != "P4")
        before_predictions = read_predictions(inputs.cache / f"{panel}.npz")["panel"]
        after_predictions = read_predictions(inputs.cache / f"{after_panel}.npz")["panel"]
        fidelity = compare(before_predictions, after_predictions)
        if policy in TRANSFER and fidelity["equal_tiles"] != len(before_predictions):
            raise ValueError("Predictions do not match across transfer")
        handoffs.append(dict(**handoff, after=adapter, panel_before=panel, panel_after=after_panel, **fidelity))
        checkpoints.append(dict(segment=segment+1, offset=0, images=4*step,
                                phase="start", adapter=adapter, panel=after_panel))
    if digest_state(model.base) != inputs.base_hash:
        raise ValueError("Detector base changed during final segment")
    save_predictions(directory / "survey.npz", survey)
    artifacts["survey.npz"] = sha_file(directory / "survey.npz")
    for key in {r["panel"] for r in checkpoints}:
        artifacts[f"../../../panel/{key}.npz"] = sha_file(inputs.cache / f"{key}.npz")
    write_json(done, dict(event=inputs.event, seed=seed, policy=policy, parents=parents,
                          tiles_per_parent=4, initial_adapter=inputs.source_hash, base=inputs.base_hash,
                          initial_detector_ms=init_ms, checkpoints=checkpoints, handoffs=handoffs,
                          updates=updates, artifacts=artifacts))
    print(inputs.event, directory.parent.parent.name, seed, policy, len(parents),
          sum(row["updated"] for row in updates), "updates", flush=True)
    del online, model
    gc.collect()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", action="append")
    parser.add_argument("--scenario", action="append")
    args = parser.parse_args()
    if not (HERE / "reproduction/verification.json").is_file():
        raise FileNotFoundError("Exact historical replay must finish first")
    protocol_path = FROZEN / "protocol.json"
    protocol = json.loads(protocol_path.read_text())
    for path, expected in protocol["pins"].items():
        if sha_file(path) != expected:
            raise ValueError(f"Frozen input changed: {path}")
    version = load_detector_environment()
    reference = torch.load("checkpoints/tta/source_stats.pt", map_location="cuda", weights_only=True)
    if reference["identity"] != identity:
        raise ValueError("Reference does not match adaptation identity")
    RAW.mkdir(exist_ok=True)
    environment = dict(freeze_sha256=sha_file(protocol_path), torch=str(torch.__version__),
                       ultralytics=version, gpu=torch.cuda.get_device_name(), numpy=np.__version__)
    manifest = RAW / "environment.json"
    if manifest.exists() and json.loads(manifest.read_text()) != environment:
        raise ValueError("Execution environment changed")
    write_json(manifest, environment)
    rows = json.loads((FROZEN / "images.json").read_text())
    orders = read_csv(FROZEN / "orders.csv")
    events = args.event or protocol["events"]
    scenarios = args.scenario or list(protocol["scenarios"])
    for event in events:
        if event not in protocol["events"]:
            raise ValueError(f"Unknown frozen event {event}")
        inputs = EventInputs([row for row in rows if row["event"] == event], reference)
        for scenario in scenarios:
            setting = protocol["scenarios"][scenario]
            count = max(setting["configurations"]) * setting["interval"] // 4
            for seed in protocol["seeds"]:
                parents = [row["parent"] for row in orders if row["event"] == event and int(row["seed"]) == seed][:count]
                if len(parents) != count or len(set(parents)) != count:
                    raise ValueError(f"Bad frozen order {event}/{seed}")
                for policy in protocol["policies"]:
                    run_policy(inputs, parents, seed, setting, policy, RAW / event / scenario / str(seed) / policy)
        del inputs
        gc.collect()


if __name__ == "__main__":
    main()
