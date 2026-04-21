import os
import time
import shutil
import re
from fastapi import FastAPI, HTTPException, File, UploadFile, Form, Header
from fastapi.staticfiles import StaticFiles

from gradio_client import Client, handle_file  # LTX2 client

# -------------------------
# Setup
# -------------------------
app = FastAPI(title="LTX2 Video API")
output_dir = r"wwwroot/ltx2"
os.makedirs(output_dir, exist_ok=True)
app.mount("/ltx2", StaticFiles(directory=os.path.abspath(output_dir)), name="ltx2")

API_KEY = "supersecretkey"
API_URL = "http://localhost:7860/"

JOB_START_RE = re.compile(r"--- STARTED JOB:\s+([a-f0-9]+)\s+---")


# -------------------------
# Optional image helper
# -------------------------
def optional_image(uploaded_file: UploadFile | None):
    if uploaded_file:
        tmp_path = os.path.join(output_dir, f"ref_{int(time.time() * 1000)}_{uploaded_file.filename}")
        with open(tmp_path, "wb") as f:
            f.write(uploaded_file.file.read())
        return handle_file(tmp_path)
    return None


# -------------------------
# API endpoint
# -------------------------
@app.post("/generate_video")
async def generate_video(
    prompt: str = Form(...),
    reference: UploadFile | None = File(None),
    x_api_key: str = Header(...)
):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")

    client = Client(API_URL)
    print(f"Connected to LTX2 API at {API_URL}", flush=True)

    # Save uploaded reference image (Postman compatible)
    ref_image = optional_image(reference)

    # Enqueue job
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

        img1_path=ref_image,
        img1_idx=0,
        img1_str=0.8,
        img2_path=None,
        img2_idx=0,
        img2_str=0.0,
        img3_path=None,
        img3_idx=0,
        img3_str=0.0,

        selected_loras=[],
        api_name="/enqueue_job"
    )

    print("Job enqueued. Monitoring logs...", flush=True)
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

            if job_active:
                current_job_log = worker_log[job_log_start_pos:]

                if "Stage 2: Upsample and refine the video" in current_job_log:
                    final_path = None
                    if stage1_preview and stage1_preview.get("video"):
                        src = stage1_preview["video"]
                        if os.path.exists(src):
                            final_path = os.path.join(output_dir, os.path.basename(src))
                            shutil.move(src, final_path)
                            print(f"✔ Video ready: {final_path}", flush=True)

                    # Cancel job to avoid continuing processing
                    client.predict(api_name="/cancel_job")
                    return {"path": "/" + final_path.replace("\\", "/").split("wwwroot/")[-1]}
        time.sleep(0.5)