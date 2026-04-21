import os
import time
import shutil
import re
from gradio_client import Client

API_URL = "http://localhost:7860/"

OUTPUT_DIR = "wwwroot/ltx2"
os.makedirs(OUTPUT_DIR, exist_ok=True)

POLL_INTERVAL = 0.5

JOB_START_RE = re.compile(r"--- STARTED JOB:\s+([a-f0-9]+)\s+---")

print("Starting LTX2 monitor...")

client = Client(API_URL)

last_log_len = 0
current_job_id = None
job_active = False
job_log_start = 0

while True:

    try:
        queue_state, stage1_preview, worker_log, _ = client.predict(api_name="/update_monitor")

        if worker_log:

            new_log = worker_log[last_log_len:]
            last_log_len = len(worker_log)

            if new_log:
                print(new_log)

            # -------------------------
            # Detect job start
            # -------------------------
            matches = JOB_START_RE.findall(new_log)

            if matches:
                current_job_id = matches[-1]
                job_active = True
                job_log_start = last_log_len

                print(f"\n🟢 Job detected: {current_job_id}")

            # -------------------------
            # Monitor active job
            # -------------------------
            if job_active:

                job_log = worker_log[job_log_start:]

                if "Stage 2: Upsample and refine the video" in job_log:

                    print("Stage 2 detected → capturing video")

                    if stage1_preview and stage1_preview.get("video"):

                        src = stage1_preview["video"]

                        if os.path.exists(src):

                            filename = os.path.basename(src)
                            dest = os.path.join(OUTPUT_DIR, filename)

                            shutil.move(src, dest)

                            print("✔ Saved video:", dest)

                    # cancel the upscale stage
                    client.predict(api_name="/cancel_job")

                    print("Job cancelled after Stage 1")

                    job_active = False
                    current_job_id = None

        time.sleep(POLL_INTERVAL)

    except Exception as e:

        print("Monitor error:", e)

        time.sleep(2)