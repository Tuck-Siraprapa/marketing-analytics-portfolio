"""Run with the local broker and emulator. Each logical day is replaceable."""

from datetime import datetime, timedelta, timezone

from airflow.decorators import dag, task
from airflow.operators.python import get_current_context

import pipeline as p


@dag(
    dag_id="settlement",
    schedule="@daily",
    start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=3)},
)
def settlement():
    @task
    def produce():
        return p.publish(get_current_context()["ds"])

    report = task(p.commit)(task(p.reconcile)(task(p.stage)(produce())))
    task(p.export)(report)


workflow = settlement()
if __name__ == "__main__":
    import json
    import sys

    from airflow.providers.fab.auth_manager.models import User  # noqa: F401 - register FAB foreign keys for replay

    run = workflow.test(
        execution_date=datetime.fromisoformat(sys.argv[1]).replace(tzinfo=timezone.utc)
    )
    tasks = {t.task_id: t.state for t in run.get_task_instances()}
    if len(tasks) != 5 or set(tasks.values()) != {"success"}:
        raise RuntimeError(tasks)
    result = run.get_task_instance("export").xcom_pull(task_ids="export")
    print(json.dumps(dict(tasks=tasks, result=result), indent=2))
    (p.ROOT / "run.json").write_text(
        json.dumps(dict(tasks=tasks, result=result), indent=2) + "\n"
    )
