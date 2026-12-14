"""Use a fresh temporary database. Every action in a demonstration is simulated."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from workflow import CASES, Desk


def run(cases, automatic=False):
    results = []
    with TemporaryDirectory() as temp, Desk(Path(temp) / "state.db") as desk:
        for code in cases:
            view = desk.start(code)
            note = view["pending"]
            if automatic:
                action = note["allowed"][0]
            else:
                print(json.dumps(note, indent=2, ensure_ascii=False))
                print("Practice only. Check the evidence. No external action will occur.")
                if input("Type checked to continue: ").strip() != "checked":
                    print("No decision recorded. Temporary session will close.")
                    continue
                action = input("Choose " + " / ".join(note["allowed"]) + ": ").strip()
                if action not in note["allowed"]:
                    print("Action blocked. Temporary session will close.")
                    continue
            output = desk.finish(view["id"], action, True)
            results.append({"case": code, "desk": note["desk"], "allowed": note["allowed"],
                            "finding": note["finding"], "trace": output["trace"],
                            "review": "scripted" if automatic else "interactive"})
            print(f'{code:7}  {note["finding"]["finding"]:23}  {note["desk"]:18}  {action}')
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("case", nargs="?", choices=CASES)
    p.add_argument("--replay", action="store_true", help="Run all 51 scenarios with scripted reviews")
    p.add_argument("--save", type=Path, help="New JSON file for local trace output")
    args = p.parse_args()
    if not args.replay and not args.case:
        p.error("Choose LOT-01, LOT-02, LOT-03, en-01, th-08 or --replay")
    records = run(CASES if args.replay else [args.case], args.replay)
    if args.save:
        with args.save.open("x", encoding="utf-8") as stream:
            json.dump(records, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
