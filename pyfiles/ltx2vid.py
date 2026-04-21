import time
import sys
import shutil
import os
import re

from gradio_client import Client, handle_file

# -------------------------
# Environment setup
# -------------------------

os.environ["PYTHONUNBUFFERED"] = "1"

STAGE1_DEST = r"C:\wwwroot\ltxvideos"
os.makedirs(STAGE1_DEST, exist_ok=True)

API_URL = "http://localhost:7860/"

# -------------------------
# Arguments
# -------------------------
# Python receives:
#   argv[1] = prompt
#   argv[2] = optional image
prompt = sys.argv[1] if len(sys.argv) > 1 else "Default prompt"

image_path = sys.argv[2] if len(sys.argv) > 2 else None
if not image_path or image_path.lower() == "null":
    image_path = None

print(f"Prompt: {prompt}", flush=True)
print(f"Image: {image_path}", flush=True)

# -------------------------
# Connect to API
# -------------------------
client = Client(API_URL)
print(f"Loaded as API: {API_URL} ✔", flush=True)

print("Enqueuing job...", flush=True)

# -------------------------
# Optional reference images
# -------------------------
def optional_image(path_or_url):
    if path_or_url:
        return handle_file(path_or_url)
    return None

# -------------------------
# Enqueue job
# -------------------------
client.predict(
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

    img1_path=optional_image(image_path),
    img1_idx=0,
    img1_str=0.8,

    img2_path=optional_image(None),
    img2_idx=0,
    img2_str=0.0,

    img3_path=optional_image(None),
    img3_idx=0,
    img3_str=0.0,

    selected_loras=[],
    api_name="/enqueue_job"
)

print("Job enqueued. Monitoring logs...", flush=True)

# -------------------------
# Log monitoring
# -------------------------
JOB_START_RE = re.compile(r"--- STARTED JOB:\s+([a-f0-9]+)\s+---")
current_job_id = None
job_active = False
last_log_len = 0
job_log_start_pos = 0

while True:
    _, stage1_preview, worker_log, _ = client.predict(api_name="/update_monitor")

    if worker_log:
        new_log = worker_log[last_log_len:]
        last_log_len = len(worker_log)

        if new_log:
            print(new_log, flush=True)

        matches = JOB_START_RE.findall(new_log)
        if matches:
            current_job_id = matches[-1]
            job_active = True
            job_log_start_pos = last_log_len
            print(f"\n🟢 Job started: {current_job_id}", flush=True)
            print(f"Image: {image_path}", flush=True)

        if job_active:
            current_job_log = worker_log[job_log_start_pos:]

            if "Stage 2: Upsample and refine the video" in current_job_log:
                print(f"\n⚠ Stage 2 detected for job {current_job_id}", flush=True)

                final_path = None
                if stage1_preview and stage1_preview.get("video"):
                    src = stage1_preview["video"]
                    if os.path.exists(src):
                        final_path = os.path.join(STAGE1_DEST, os.path.basename(src))
                        shutil.move(src, final_path)

                        print(f"OUTPUT_VIDEO={final_path}", flush=True)
                        print(f"✔ Stage 1 preview moved: {final_path}", flush=True)

                print("\n🚫 Cancelling job...", flush=True)
                client.predict(api_name="/cancel_job")

                print("Exiting after output generation.", flush=True)
                sys.exit(0)

    time.sleep(0.5)
