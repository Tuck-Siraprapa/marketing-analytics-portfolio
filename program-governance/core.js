// Synthetic weekly status notes. Training and evaluation examples are fixed separately.
const train = [
  [
    "Missing supplier signature prevents release",
    "Vendor approval still pending",
    "Blocked by missing data access",
    "Waiting for legal approval",
    "Testing cannot start without signed terms",
    "Blocked pending security approval",
    "No response from supplier",
    "Capacity shortfall prevents migration",
    "Waiting for supplier to fix defects",
    "Access request rejected by security",
    "Integration stalled without credentials",
    "No owner for unresolved exceptions",
    "Vendor cannot meet the deadline",
    "Failed controls prevent release",
    "Consent records missing",
    "Pilot paused after failed audit",
  ],
  [
    "Supplier signed the agreement",
    "Security approval received",
    "Data access granted",
    "Testing complete and results verified",
    "Migration finished on schedule",
    "Vendor confirmed delivery",
    "All controls passed",
    "Legal terms signed",
    "Release completed successfully",
    "Audit closed and verified",
    "Credentials issued to engineers",
    "Capacity confirmed and tested",
    "Exceptions resolved by owner",
    "Pilot completed as planned",
    "Integration tests passed",
    "Deadline met and approved",
  ],
];
const evaluation = [
  [
    "Approval pending for the new interface",
    "Supplier cannot ship on schedule",
    "Audit evidence missing",
    "Waiting for data owner",
    "Release blocked by failed checks",
    "No credentials for testing",
    "Security rejected the request",
    "Migration paused until next week",
    "Contract remains in limbo",
    "Support has yet to respond",
  ],
  [
    "Vendor delivery confirmed",
    "Legal approval received yesterday",
    "All defects resolved",
    "New access granted",
    "No unresolved defects remain",
    "Testing finished as planned",
    "The supplier signed today",
    "Security checks passed",
    "Pilot verified by engineers",
    "No longer blocked",
  ],
];
const words = (s) => s.toLowerCase().match(/[a-z]+/g) || [];
const counts = train.map((group) => {
  const m = new Map();
  for (const note of group)
    for (const w of words(note)) m.set(w, (m.get(w) || 0) + 1);
  return m;
});
const vocabulary = new Set(counts.flatMap((m) => [...m.keys()]));
const totals = counts.map(
  (m) => [...m.values()].reduce((a, b) => a + b, 0) + vocabulary.size,
);
// Multinomial naive Bayes, equal priors and Laplace smoothing. Scores are not calibrated probabilities.
function triage(note) {
  const tokens = words(note).filter((w) => vocabulary.has(w));
  const evidence = tokens.map((w) => [
    w,
    Math.log(((counts[0].get(w) || 0) + 1) / totals[0]) -
      Math.log(((counts[1].get(w) || 0) + 1) / totals[1]),
  ]);
  const score = evidence.reduce((n, e) => n + e[1], 0);
  return {
    label: score >= 0.55 ? "Flag" : score <= -0.55 ? "Routine" : "Unsure",
    score,
    evidence,
  };
}
function benchmark() {
  return evaluation.flatMap((group, i) =>
    group.map((note) => ({
      note,
      expected: i ? "Routine" : "Flag",
      keyword: /\b(blocked|failed|missing|pending|rejected)\b/i.test(note)
        ? "Flag"
        : "Routine",
      model: triage(note).label,
    })),
  );
}
// Units are THB thousands. Dates are calendar days in June. Index order is topological.
const work = [
  [
    "A",
    "Vendor access",
    "Sourcing",
    1200,
    1320,
    4,
    [],
    "Supplier signature still pending",
  ],
  [
    "B",
    "Data controls",
    "Privacy",
    900,
    940,
    8,
    [[0, 3]],
    "Consent audit complete",
  ],
  [
    "C",
    "Workflow build",
    "Engineering",
    1600,
    1640,
    12,
    [[0, 6]],
    "Integration tests passed",
  ],
  [
    "D",
    "Policy review",
    "Risk",
    700,
    670,
    13,
    [[1, 4]],
    "Waiting for legal approval",
  ],
  [
    "E",
    "Acceptance tests",
    "Quality",
    1000,
    1030,
    17,
    [
      [2, 5],
      [3, 3],
    ],
    "Test environment ready",
  ],
  [
    "F",
    "Staff training",
    "Operations",
    600,
    570,
    18,
    [[2, 3]],
    "Training schedule confirmed",
  ],
  [
    "G",
    "Pilot launch",
    "Sponsor",
    400,
    400,
    20,
    [
      [4, 3],
      [5, 2],
    ],
    "Launch communications prepared",
  ],
];
const options = [
  [
    "Wait for supplier",
    0,
    0,
    0,
    "Keep the existing sequence. Request a signed delivery date from Sourcing.",
  ],
  [
    "Expedite access",
    120,
    3,
    0,
    "Buy up to three days of supplier acceleration. Require a written commitment before spending.",
  ],
  [
    "Parallel build",
    70,
    0,
    3,
    "Start three days of build work on synthetic fixtures. Require Privacy sign-off and rerun acceptance tests on real inputs.",
  ],
];
const budget = work.reduce((a, w) => a + w[3], 0),
  target = 20,
  limit = budget + 300;
function plan(lag, choice) {
  if (
    !Number.isInteger(lag) ||
    lag < 0 ||
    lag > 10 ||
    !Number.isInteger(choice) ||
    !options[choice]
  )
    throw Error("Invalid scenario");
  const [, fee, recover, parallel] = options[choice],
    rows = [];
  work.forEach(([id, name, owner, cap, estimate, due, deps, note], i) => {
    const candidates = deps.map(([j, gap]) => [
      j,
      rows[j].day + gap - (i === 2 ? parallel : 0),
    ]);
    const day = i
      ? Math.max(due, ...candidates.map((c) => c[1]))
      : due + Math.max(0, lag - recover);
    const drivers = candidates
      .filter((c) => c[1] === day && day > due)
      .map((c) => rows[c[0]].id);
    rows.push({
      id,
      name,
      owner,
      cap,
      estimate: estimate + (i === (parallel ? 2 : 0) ? fee : 0),
      due,
      day,
      drivers,
      note,
    });
  });
  const cost = rows.reduce((a, w) => a + w.estimate, 0),
    finish = rows[6].day;
  return {
    rows,
    cost,
    finish,
    over: cost - budget,
    late: finish - target,
    slips: rows.filter((r) => r.day > r.due).length,
    feasible: cost <= limit && finish <= target,
  };
}
function compare(lag) {
  const plans = options.map((_, i) => plan(lag, i));
  const best = plans
    .map((p, i) => ({ ...p, i }))
    .filter((p) => p.feasible)
    .sort((a, b) => a.cost - b.cost)[0];
  return { plans, best: best?.i ?? -1 };
}
if (typeof module !== "undefined")
  module.exports = {
    plan,
    compare,
    triage,
    benchmark,
    train,
    evaluation,
    limit,
    budget,
  };
