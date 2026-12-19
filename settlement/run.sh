#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source env.sh
: "${KAFKA_HOME:?Set KAFKA_HOME to Kafka 3.9.1}"
: "${BQ_EMULATOR:?Set BQ_EMULATOR to the BigQuery emulator executable}"
tmp=$(mktemp -d)
cleanup() {
  for pid in ${broker:-} ${emulator:-}; do kill "$pid" 2>/dev/null || true; done
  wait || true
  rm -rf "$tmp"
}
trap cleanup EXIT
mkdir -p .data
python -m pytest -q | tee .data/tests.txt
sed "s|^log.dirs=.*|log.dirs=$tmp/kraft|" kraft.properties > "$tmp/server.properties"
"$BQ_EMULATOR" --host=127.0.0.1 --project=cardflow --dataset=demo >.data/emulator.log 2>&1 &
emulator=$!
bin="$KAFKA_HOME/bin"
"$bin/kafka-storage.sh" format -t "$("$bin/kafka-storage.sh" random-uuid)" -c "$tmp/server.properties"
"$bin/kafka-server-start.sh" "$tmp/server.properties" >.data/kafka.log 2>&1 &
broker=$!
airflow db migrate
for i in {1..60}; do
  kill -0 "$broker" "$emulator"
  if grep -q 'Kafka Server started' .data/kafka.log; then break; fi
  sleep 1
done
grep -q 'Kafka Server started' .data/kafka.log
python dags/settlement.py 2026-12-01
cp .data/run.json .data/first.json
python dags/settlement.py 2026-12-01
python verify.py | tee .data/replay.json
