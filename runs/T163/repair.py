#!/usr/bin/env python3
"""T163: play past each T160 eligibility stop under first-eligible-remaining-v1.

    .cache/venv/bin/python runs/T163/repair.py --run [--commit] [--only NAME]
    .cache/venv/bin/python runs/T163/repair.py --check

The record is append-only. Runs take the capture lock per pair. Public --check needs no original
bytes; with the cache it also repeats week 10 and the policy-enabled week-4 -> week-5 identity.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
import team_selection as ts  # noqa: E402


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


chain = module("t160chain", "runs/T160/chain.py")
RECORD = HERE / "repairs-r0001.jsonl"
IMAGES = ROOT / ".cache/oracle/T163"


def recorded(path=RECORD):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def expected():
    return [r for r in chain.recorded() if r["verdict"] == "stopped"]


def run_pair(old, saves):
    import oracle
    source = old["from"]
    want = old["stopped"]["week"]
    o = oracle.Oracle(saves[source], team_policy=ts.POLICY)
    outdir = IMAGES / old["from_sha256"][:16]
    outdir.mkdir(parents=True, exist_ok=True)
    earlier = [chain.state(saves[source])]
    earlier[0].key = source
    weeks = []
    for number in range(1, 63):
        started = time.monotonic()
        image, info = o.week()
        info["seconds"] = round(time.monotonic() - started)
        info["rules"], state = chain.rules(image, earlier)
        if info["rules"]["errors"]:
            raise SystemExit(f"T163: {source}: rule errors: {info['rules']['errors']}")
        earlier.append(state)
        (outdir / f"week-{number:02d}-{image[oracle.WEEK]:02d}.1-0").write_bytes(image)
        weeks.append(info)
        print(f"  {source}: week {image[oracle.WEEK]} with {len(info['team_selections'])} selections "
              f"in {info['seconds']} s", flush=True)
        if image[oracle.WEEK] == want:
            break
    else:
        raise SystemExit(f"T163: {source}: stopped week {want} not reached")
    if not any(info["team_selections"] for info in weeks):
        raise SystemExit(f"T163: {source}: no team selection before recorded week {want}")
    return {
        "schema": "declared-xi-repair/1", "rule": ts.POLICY,
        "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "from": source, "from_sha256": old["from_sha256"], "to": old["to"],
        "to_sha256": old["to_sha256"], "stopped": old["stopped"], "weeks": weeks,
        "final_sha256": oracle.sha(image), "verdict": "played-past-stop",
    }


def verify(old, record):
    prefix = f"T163 FAILED: {record.get('from')}: "
    if record["schema"] != "declared-xi-repair/1" or record["rule"] not in (ts.POLICY, ts.POLICY_V2):
        raise SystemExit(prefix + "schema/rule differs")
    fill_empty = record["rule"] == ts.POLICY_V2
    for key in ("from", "from_sha256", "to", "to_sha256", "stopped"):
        if record[key] != old[key]:
            raise SystemExit(prefix + f"{key} differs from T160")
    if record["verdict"] != "played-past-stop" or not record["weeks"]:
        raise SystemExit(prefix + "the refused week did not complete")
    if record["weeks"][-1]["week"] != old["stopped"]["week"] or \
            record["weeks"][-1]["image_sha256"] != record["final_sha256"]:
        raise SystemExit(prefix + "the final image is not the recorded stopped week")
    selections = [s for week in record["weeks"] for s in week["team_selections"]]
    if not selections:
        raise SystemExit(prefix + "no declared selection")
    for selection in selections:
        blocks = selection["differing_blocks"]
        if blocks not in ([ts.BLOCK], ["[DS:D7BA]", ts.BLOCK]) or selection["draws_delta"] or \
                not selection["files_unchanged"] or selection["unsupported_delta"]:
            raise SystemExit(prefix + "a selection changed state outside the team-selection contract")
        sentinel = selection.get("empty_player_sentinel")
        if ("[DS:D7BA]" in blocks) != (sentinel is not None) or \
                (sentinel is not None and sentinel != {"before": 0, "after": 14}):
            raise SystemExit(prefix + "the original reorder's id-0 sentinel is absent or differs")
        players = {int(pid): value for pid, value in selection["players"].items()}
        if selection["rule"] != record["rule"]:
            raise SystemExit(prefix + "a selection's rule differs from its week")
        planned = ts.plan(selection["roster_before"], players, fill_empty=fill_empty)
        if len(planned) != selection["planned_choices"] or len(planned) != len(selection["choices"]):
            raise SystemExit(prefix + "the preflight and delivered choice counts differ")
        current = selection["roster_on_entry"]
        for choice in selection["choices"]:
            outgoing, incoming = ts.choose(current, players, fill_empty=fill_empty)
            if [choice["outgoing_slot"], choice["incoming_slot"]] != [outgoing, incoming] or \
                    [choice["outgoing_player"], choice["incoming_player"]] != [current[outgoing], current[incoming]]:
                raise SystemExit(prefix + "a choice did not follow the rule after the original's reorder")
            current = choice["roster_after"]
        if current != selection["roster_after"] or \
                sorted(selection["roster_before"]) != sorted(selection["roster_after"]):
            raise SystemExit(prefix + "the roster is not a permutation of the source")
        if any(not pid or not ts.eligible(players[pid]) for pid in selection["final_first_eleven"]):
            raise SystemExit(prefix + "the final XI is not occupied and eligible")
        # None is Week's already-queued Space, not a new press by the repair.
        # Depending on the stop boundary its delivery belongs to Week's context.
        expected_keys = [step["key"] for step in selection["keys"] if step["key"] is not None]
        delivered = [name for name, _ in selection["keys_delivered"]]
        # Week's keys immediately before the refusal remain in this receipt too.
        if delivered[-len(expected_keys):] != expected_keys:
            raise SystemExit(prefix + f"delivered keys {delivered} do not end with UI keys {expected_keys}")
        context = delivered[:-len(expected_keys)]
        if any(key not in ("space", "Down", "Return") for key in context):
            raise SystemExit(prefix + f"unexpected pre-repair Week keys: {context}")
        if any(step["key"] is not None and step["key"] not in
               ("space", "Up", "Down", "Return", "Escape") for step in selection["keys"]):
            raise SystemExit(prefix + "an unsupported UI key is recorded")
    if old["stopped"]["week"] == 55 and sum(len(s["choices"]) for s in selections) < 2:
        raise SystemExit(prefix + "the multi-ineligible stop did not make multiple choices")


def check(saves):
    old, lines = expected(), recorded()
    want = {(r["from"], r["to"]) for r in old}
    got = {(r["from"], r["to"]) for r in lines}
    if got != want or len(lines) != len(want):
        raise SystemExit(f"T163 FAILED: record holds {len(got)} pairs, expected {len(want)}")
    by_pair = {(r["from"], r["to"]): r for r in lines}
    for source in old:
        verify(source, by_pair[(source["from"], source["to"])])
    print(f"T163 record ok: {len(lines)} stopped pairs played past their refusals")
    if not saves:
        print("T163 skipped original replays: no 96 saves under .cache")
        return
    with chain.locked():
        immediate = next(r for r in old if r["stopped"]["week"] == 10)
        again = run_pair(immediate, saves)
        if again["final_sha256"] != by_pair[(immediate["from"], immediate["to"])]["final_sha256"]:
            raise SystemExit("T163 FAILED: the independent week-10 repeat differs")
        import oracle
        image, info = oracle.Oracle(saves[chain.IDENTITY[0]], team_policy=ts.POLICY).week()
    if image != saves[chain.IDENTITY[1]] or info["team_selections"]:
        raise SystemExit("T163 FAILED: the policy changed the week-4 -> week-5 identity")
    print("T163 original checks ok: week 10 repeated byte for byte; week 4 -> 5 remains identical")


def commit():
    subprocess.run(["git", "add", str(RECORD.relative_to(ROOT))], cwd=ROOT, check=True)
    count = len(recorded())
    subprocess.run(["git", "commit", "-q", "-m", f"T163: {count} stopped pairs repaired (append-only)"],
                   cwd=ROOT, check=True)
    subprocess.run(["git", "push", "-q"], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--commit", action="store_true")
    parser.add_argument("--only")
    args = parser.parse_args()
    saves = chain.corpus()
    if args.run:
        done = {(r["from"], r["to"]) for r in recorded()}
        for old in expected():
            pair = (old["from"], old["to"])
            if pair in done or (args.only and args.only not in old["from"]):
                continue
            with chain.locked():
                record = run_pair(old, saves)
            with RECORD.open("a") as output:
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(f"{pair[0]}: played past week {old['stopped']['week']}", flush=True)
            if args.commit:
                commit()
    if args.check:
        check(saves)


if __name__ == "__main__":
    main()
