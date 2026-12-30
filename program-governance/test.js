const assert = require("node:assert/strict");
const {
  plan,
  compare,
  triage,
  benchmark,
  train,
  evaluation,
} = require("./core.js");
const expected = [0, 0, 0, 2, 1, 1, -1, -1, -1, -1, -1];
for (let d = 0; d <= 10; d++) {
  const { best, plans } = compare(d);
  assert.equal(best, expected[d]);
  plans.forEach((p, i) => {
    assert.equal(p.cost, [6570, 6690, 6640][i]);
    assert.equal(p.finish, Math.max(20, [18 + d, 15 + d, 17 + d][i]));
    assert.equal(p.feasible, p.finish <= 20 && p.cost <= 6700);
    assert.equal(p.over, p.cost - 6400);
    assert(p.rows.every((r) => r.day >= r.due));
  });
}
assert.deepEqual(plan(4, 2).rows[4].drivers, ["D"]);
assert.deepEqual(plan(3, 0).rows[4].drivers, ["C"]);
for (const x of [-1, 2.3, 11, NaN]) assert.throws(() => plan(x, 0));
assert.throws(() => plan(1, 3));
assert.equal(triage("???").label, "Unsure");
assert.equal(new Set([...train.flat(), ...evaluation.flat()]).size, 52);
for (const key of ["keyword", "model"]) {
  const data = benchmark(),
    counts = ["Flag", "Routine"].map((e) =>
      ["Flag", "Unsure", "Routine"].map(
        (l) => data.filter((t) => t.expected === e && t[key] === l).length,
      ),
    );
  console.log(key, counts);
  assert.deepEqual(
    counts,
    key === "model"
      ? [
          [6, 4, 0],
          [2, 3, 5],
        ]
      : [
          [4, 0, 6],
          [1, 0, 9],
        ],
  );
}
console.log(
  "All 33 cost and schedule scenarios passed. Synthetic note checks passed.",
);
