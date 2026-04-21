import time
import sys
import io
import shutil
import os
import re
import gc

from gradio_client import Client, handle_file

# gets destination for videos
STAGE1_DEST = r"C:\BitVidPremium\BitVid2003\BitVid11\wwwroot\ltxvideos"
os.makedirs(STAGE1_DEST, exist_ok=True)

# has video been moved?
stage1_moved = False

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

API_URL = "http://localhost:7860/"

prompt = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Default prompt"

client = Client(API_URL)
print(f"Loaded as API: {API_URL} ✔\n")

print("Enqueuing job...")

# -------------------------
# Cleanup function
# -------------------------

def cleanup():
    print("\n🧹 Cleaning up...")

    gc.collect()

    temp_dirs = [
        "./outputs",
        "./gradio_tmp",
        "./temp"
    ]

    for d in temp_dirs:
        try:
            if os.path.exists(d):
                shutil.rmtree(d)
                os.makedirs(d, exist_ok=True)
                print(f"✔ Cleared {d}")
        except Exception as e:
            print(f"Cleanup warning: {e}")

    print("✔ Cleanup complete\n")

# Optional reference images
def optional_image(path_or_url):
    if path_or_url:
        return handle_file(path_or_url)
    return None

job_result = client.predict(
    prompt=prompt,
    preset="1536x1024 (Standard)",
    num_frames=242,
    disable_audio=False,
    frame_rate=24,
    steps=8,
    seed=10,
    randomize_seed=True,
    enhance_prompt=False,
    enable_fp8=True,
    checkpoint_path="./models/ltx-2-19b-distilled-fp8.safetensors",
    gemma_path="./models/gemma3",
    upsampler_path="./models/ltx-2-spatial-upscaler-x2-1.0.safetensors",

    img1_path=optional_image(None),
    img1_idx=0,
    img1_str=0.0,

    img2_path=optional_image(None),
    img2_idx=0,
    img2_str=0.0,

    img3_path=optional_image(None),
    img3_idx=0,
    img3_str=0.0,

    selected_loras=[],
    api_name="/enqueue_job"
)

print("Job enqueued. Monitoring logs...\n")

# -------------------------
# Live log streaming
# -------------------------

JOB_START_RE = re.compile(r"--- STARTED JOB:\s+([a-f0-9]+)\s+---")
JOB_END_RE = re.compile(r"--- JOB (COMPLETE|FAILED) ---")

current_job_id = None
job_active = False
stage1_moved = False
cancel_used = False

last_log_len = 0
job_log_start_pos = 0

while True:
    _, stage1_preview, worker_log, _ = client.predict(api_name="/update_monitor")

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
            new_job_id = matches[-1]

            if new_job_id != current_job_id:
                current_job_id = new_job_id
                job_active = True
                stage1_moved = False
                cancel_used = False

                job_log_start_pos = last_log_len

                print(f"\n🟢 Job started: {current_job_id}")

        # -------------------------
        # Detect Stage 2
        # -------------------------
        if job_active and not cancel_used:

            current_job_log = worker_log[job_log_start_pos:]

            if "Stage 2: Upsample and refine the video" in current_job_log:
                print(f"\n⚠ Stage 2 detected for job {current_job_id}")

                if stage1_preview and stage1_preview.get("video"):
                    src = stage1_preview["video"]

                    if os.path.exists(src):
                        dst = os.path.join(STAGE1_DEST, os.path.basename(src))
                        shutil.move(src, dst)
                        print(f"✔ Stage 1 preview moved: {dst}")
                        stage1_moved = True

                print("\n🚫 Cancelling job...")
                client.predict(api_name="/cancel_job")

                cleanup()

                cancel_used = True
                job_active = False
                current_job_id = None

        # -------------------------
        # Job end cleanup
        # -------------------------
        if JOB_END_RE.search(new_log):

            print("\n🔵 Job finished")

            job_active = False
            current_job_id = None
            stage1_moved = False
            cancel_used = False

            cleanup()

    time.sleep(0.5)