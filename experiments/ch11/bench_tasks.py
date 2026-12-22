"""งานเปล่างานเดียวกันสำหรับคิวทั้งสองแบบ งานจดเวลาเริ่มลงไฟล์ของแต่ละโพรเซส"""
import os
import time

from celery import Celery
from django.tasks import task

app = Celery("bench_tasks", broker=os.environ.get(
    "REDIS_URL", "redis://127.0.0.1:6399/0"))
app.conf.update(task_ignore_result=True, worker_hijack_root_logger=False)


def record(sent):
    with open(f"{os.environ['BENCH_LOG']}.{os.getpid()}", "a") as f:
        f.write(f"{sent} {time.time()}\n")


@task
def db_job(sent: float) -> None:
    record(sent)


@app.task(name="redis_job")
def redis_job(sent):
    record(sent)
