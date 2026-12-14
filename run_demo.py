"""Run the entire offline sample with one command and write an evidence report."""
import json
from pathlib import Path
import sys
import unittest

from compare import report
from context_search import evaluate
from repair import run

BASE = Path(__file__).resolve().parent


def main():
    checks = unittest.defaultTestLoader.discover(str(BASE), pattern="test_*.py")
    tests = unittest.TextTestRunner(verbosity=1).run(checks)
    if not tests.wasSuccessful():
        sys.exit(1)

    data = report()
    control, port = data["seeded_controls"], data["translation"]
    print(f"Python translation: {port['matched']}/{port['total']} matched")
    steps = run()
    probes = evaluate()
    hits = sum(item["first"] == item["expected"] for item in probes)
    print(f"Correct first SQL section: {hits}/{len(probes)}")
    print(f"{tests.testsRun} tests passed")
    lines = [
        "# Reproduced test results", "",
        "Run `python3 run_demo.py` from the checked-out branch to regenerate this report.", "",
        f"**{tests.testsRun} automated tests passed.** The separate scenario comparisons below "
        "use the same 30 fixtures throughout.", "",
        "| Version | Matches | Mismatches |", "| --- | ---: | ---: |",
        f"| Original Python translation | {port['matched']}/30 | {30-port['matched']} |",
        f"| Three deliberate faults | {control['matched']}/30 | {30-control['matched']} |",
    ]
    for item in steps:
        lines.append(f"| After changing {item['edit']['site']} | {item['matched']}/30 "
                     f"| {30-item['matched']} |")

    lines += ["", "## Four mismatches from three faults", "",
              "The stock checks include every intermediate state. For the prior-commit case, "
              "the same error message hides a difference in the final quantity.", "",
              "| Scenario | SQL reference | Faulty Python |", "| --- | --- | --- |"]
    for item in control["cases"]:
        if item["match"]:
            continue
        def show(value):
            if item["case"].startswith("stock/"):
                return " → ".join(f"{s['status']} ({s['stock']} units)" for s in value)
            if item["case"].startswith("discount/"):
                return str(value[0]) + " cents"
            return "Alert" if value[1] else "No alert"
        lines.append(f"| {item['case']} | {show(item['sql'])} | {show(item['python'])} |")

    lines += ["", "## SQL context retrieval", "",
              f"The expected section ranked first on **{hits}/{len(probes)}** hand-written probes. "
              "The corpus consists of six labeled sections of a single SQL file. "
              "The probes are a diagnostic set, separate from the repair queries.", "",
              "| Question | Expected | First result | Match |", "| --- | --- | --- | --- |"]
    for row in probes:
        match = "Yes" if row["first"] == row["expected"] else "No"
        lines.append(f"| {row['query']} | {row['expected']} | {row['first']} | {match} |")
    lines += ["", "[Per-case outputs and stock states](results.json) · "
              "[Recorded edits](repair_steps.json) · [Method and limits](README.md)", ""]
    (BASE / "RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
    (BASE / "results.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
