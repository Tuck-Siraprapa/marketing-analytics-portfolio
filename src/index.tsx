import * as React from "react";
import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";

type Run = {
  name: string;
  digest: string;
  rows: number[][];
  hz: number;
  id: number;
  labels: string[];
  scale: number;
};
type Entry = { fixture: string; stamp: string; digest: string; id: number };

function Viewer({ run: r }: { run: Run }) {
  const [start, move] = useState(0),
    [span, zoom] = useState(3),
    [cursor, point] = useState(100);
  const [visible, toggle] = useState([true, true, true]);
  const names = r.labels;
  const slice = r.rows.slice(start * r.hz, (start + span) * r.hz);
  const i = Math.min(cursor, slice.length - 1);
  return (
    <section>
      <div className="bar">
        <h2>Waveforms · {r.name}</h2>
        <b>✓ Verified {r.hz === 160 ? "EDF" : "CSV"}</b>
      </div>
      <p>
        {r.hz} Hz &nbsp; / &nbsp; {r.rows.length.toLocaleString("en-US")}{" "}
        samples &nbsp; / &nbsp; 10 seconds &nbsp; / &nbsp;{" "}
        {r.hz === 160 ? "µV · first 10 s" : "Arbitrary units"}
      </p>
      <div className="bar">
        {names.map((n, j) => (
          <label key={j}>
            <input
              type="checkbox"
              checked={visible[j]}
              onChange={() => toggle(visible.map((x, k) => (k === j ? !x : x)))}
            />{" "}
            {n} &nbsp; {visible[j] ? slice[i][j].toFixed(2) : "—"}
          </label>
        ))}
        <select
          aria-label="Window"
          value={span}
          onChange={(e) => {
            zoom(+e.target.value);
            move(0);
            point(0);
          }}
        >
          {[1, 3, 5, 10].map((x) => (
            <option key={x} value={x}>
              {x} s window
            </option>
          ))}
        </select>
      </div>
      {!visible.some(Boolean) && <p>Select a channel to see its trace.</p>}
      <svg
        role="img"
        aria-label="Three synchronized traces"
        viewBox="0 0 900 294"
        onPointerMove={(e) => {
          const b = e.currentTarget.getBoundingClientRect();
          point(
            Math.max(
              0,
              Math.round(((e.clientX - b.left) / b.width) * (slice.length - 1)),
            ),
          );
        }}
      >
        {["#007973", "#365ec0", "#b64f20"].map(
          (color, j) =>
            visible[j] && (
              <g key={j}>
                <line
                  x2="900"
                  y1={49 + j * 98}
                  y2={49 + j * 98}
                  stroke="#bed2da"
                />
                <polyline
                  points={slice
                    .map((a, k) => [
                      (900 * k) / (slice.length - 1),
                      49 + 98 * j - (a[j] * 40) / r.scale,
                    ])
                    .join(" ")}
                  stroke={color}
                  strokeWidth="2"
                  fill="none"
                />
                <text x={6} y={16 + j * 98} fill={color}>
                  {names[j]}
                </text>
              </g>
            ),
        )}
        <line
          x1={(900 * i) / (slice.length - 1)}
          x2={(900 * i) / (slice.length - 1)}
          y2="294"
          stroke="#233e53"
          strokeDasharray="4 4"
        />
      </svg>
      <div className="bar">
        <small>{start.toFixed(2)} s</small>
        <strong>
          Cursor {(start + i / r.hz).toFixed(r.hz === 160 ? 5 : 2)} s
        </strong>
        <small>
          {(start + span - 1 / r.hz).toFixed(r.hz === 160 ? 5 : 2)} s
        </small>
      </div>
      <label>
        Sample{" "}
        <input
          type="range"
          value={i}
          max={slice.length - 1}
          onChange={(e) => point(+e.target.value)}
        />
      </label>
      <label>
        Start time{" "}
        <input
          type="range"
          disabled={span === 10}
          value={start}
          max={10 - span}
          onChange={(e) => move(+e.target.value)}
        />
      </label>
      <details>
        <summary>File integrity · SHA-256</summary>
        <code>{r.digest}</code>
      </details>
    </section>
  );
}
function App() {
  const [run, set] = useState<Run>(),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [log, history] = useState<Entry[]>([]);
  async function update() {
    const res = await fetch("/history");
    if (!res.ok) throw Error();
    history(await res.json());
  }
  async function load(source: string | File) {
    wait(true);
    fail("");
    set(undefined);
    try {
      const edf =
        typeof source !== "string" &&
        source.name.toLowerCase().endsWith(".edf");
      if (typeof source !== "string" && source.size > (edf ? 1275936 : 50000))
        throw Error("File exceeds demo limit.");
      const data =
        typeof source === "string"
          ? await (await fetch("/sample/" + source)).blob()
          : source;
      const res = await fetch("/inspect", {
        method: "POST",
        headers: { "Content-Type": edf ? "application/edf" : "text/csv" },
        body: data,
      });
      const result = await res.json();
      if (!res.ok) throw Error(result.detail);
      set(result);
      await update().catch(() => {
        history([]);
        fail("History unavailable.");
      });
    } catch (e) {
      fail(e instanceof Error ? e.message : "Unable to load file.");
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    void update().catch(() => fail("History unavailable."));
  }, []);
  return (
    <>
      <header>
        <strong>∿ &nbsp; SIGNAL BENCH</strong>
        <span>Research demo &nbsp; / &nbsp; v1.1</span>
      </header>
      <h1>Biosignal explorer</h1>
      <p>
        Compare synthetic traces or the public PhysioNet S001R01 EEG sample.
        Research demo only.
      </p>
      <article>
        <aside>
          <section>
            <h2>Test recordings</h2>
            {["burst", "steady"].map((x) => (
              <div className="choice" key={x}>
                <button disabled={busy} onClick={() => load(x)}>
                  {x === "burst" ? "Load burst" : "Load steady"}
                </button>
                <a href={"/sample/" + x} download>
                  CSV ↓
                </a>
              </div>
            ))}
            <hr />
            <label>
              Open demo CSV or S001R01.edf
              <input
                type="file"
                accept=".csv,.edf"
                disabled={busy}
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) void load(file);
                  e.target.value = "";
                }}
              />
            </label>
          </section>
          <section>
            <h2>Recent runs</h2>
            <p>
              Local history · UTC ·{" "}
              <a href="/audit" target="_blank" rel="noreferrer">
                Audit log
              </a>
            </p>
            {!log.length && "No runs yet."}
            {log.map((x) => (
              <details key={x.id}>
                <summary>
                  #{x.id} · {x.fixture} · {x.stamp.slice(11)}
                </summary>
                {x.stamp}
                <br />
                <code>{x.digest}</code>
              </details>
            ))}
          </section>
        </aside>
        <div>
          {error && <section role="alert">{error}</section>}
          {run ? (
            <Viewer run={run} />
          ) : (
            <section>
              <h2>
                {busy ? "Checking file…" : "Start with the burst recording"}
              </h2>
              <p>
                Look at seconds 1–2. Compare the larger oscillations with the
                steady recording. Move the cursor to read all three amplitudes
                at the same instant.
              </p>
            </section>
          )}
        </div>
      </article>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
