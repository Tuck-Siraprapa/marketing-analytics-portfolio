"""Record choices from a coding agent or replay them offline against real tests."""
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory

from context_search import retrieve, sections

BASE = Path(__file__).resolve().parent
# Editable sites are intentionally narrow. Never execute free-form model output.
CHOICES = {
    "tier": {op: f"subtotal {op} 50_000" for op in (">", ">=", "<", "<=")},
    "pickup": {op: f"seconds_late {op} 86_400" for op in (">", ">=", "<", "<=")},
    "posting": {"return": 'return "POSTING_FAILED"',
                "raise": 'raise sqlite3.IntegrityError("POSTING_FAILED")'},
}
INITIAL = {"tier": ">", "pickup": ">=", "posting": "return"}
ORIGINAL = {"tier": ">=", "pickup": ">", "posting": "raise"}


def candidate(settings):
    """Change only the three approved sites in a copy of the Python port."""
    text = (BASE / "translated.py").read_text(encoding="utf-8")
    for key, options in CHOICES.items():
        old = options[ORIGINAL[key]]
        if text.count(old) != 1:
            raise ValueError(f"Changed source location for {key}")
        text = text.replace(old, options[settings[key]])
    return text


def check(settings):
    with TemporaryDirectory() as work:
        for filename in ("compare.py", "reference.sql"):
            copyfile(BASE / filename, Path(work) / filename)
        (Path(work) / "translated.py").write_text(candidate(settings), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-B", "-c",
             "from compare import compare; import json; print(json.dumps(compare()))"],
            cwd=work, capture_output=True, text=True, check=True, timeout=15,
        )
        return json.loads(result.stdout)


def failures(result):
    return {row["case"]: row for row in result["cases"] if not row["match"]}


def step(settings, current, patch):
    if set(patch) != {"site", "value"} or patch["value"] not in CHOICES.get(patch["site"], {}):
        raise ValueError("Only one listed edit is allowed")
    proposed = {**settings, patch["site"]: patch["value"]}
    tested = check(proposed)
    # A strict subset removes at least one error and adds none.
    if not set(failures(tested)) < set(failures(current)):
        raise ValueError("Rejected an edit that regresses a case or makes no progress")
    return proposed, tested


def review(settings, result):
    print("Match", result["matched"], "/", result["total"])
    print("Edit options:", {k: list(v) for k, v in CHOICES.items()})
    print("Current settings:", settings)
    print("Mismatches:", json.dumps(list(failures(result).values())))
    print("Choose a short SQL search query, then submit one JSON edit.")


def run(record=False):
    settings = INITIAL.copy()
    current = check(settings)
    path = BASE / "repair_steps.json"
    planned = [] if record else json.loads(path.read_text(encoding="utf-8"))
    steps = []
    print(f"Seeded port: {current['matched']}/{current['total']}")
    for i in range(len(CHOICES)):
        if not failures(current):
            break
        if record:
            review(settings, current)
            query = input("SQL search> ")
        else:
            query = planned[i]["query"]
        section = retrieve(query)
        if section is None:
            raise ValueError("No relevant SQL section")
        if record:
            print(section, sections()[section], sep="\n")
            edit = json.loads(input('Edit {"site": ..., "value": ...}> '))
        else:
            edit = planned[i]["edit"]
        old = failures(current)
        settings, current = step(settings, current, edit)
        fixed = sorted(set(old) - set(failures(current)))
        steps.append({"query": query, "section": section, "edit": edit,
                      "resolved": fixed, "matched": current["matched"]})
        print(f"  {edit['site']}: {current['matched']}/{current['total']} matched")
    if failures(current):
        raise RuntimeError("Unresolved mismatches remain")
    if record:
        destination = BASE / "new_steps.json"
        destination.write_text(json.dumps(steps, indent=2) + "\n", encoding="utf-8")
        print("Saved", destination.name)
    elif steps != planned:
        raise AssertionError("Replay differs from the recorded session")
    return steps


if __name__ == "__main__":
    run(record="--record" in sys.argv)
