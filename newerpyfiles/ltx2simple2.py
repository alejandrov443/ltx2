import os
import time
from fastapi import FastAPI, HTTPException, File, UploadFile, Form, Header
from gradio_client import Client, handle_file

app = FastAPI(title="LTX2 Video API")

API_KEY = "supersecretkey"
API_URL = "http://localhost:7860/"

# -------------------------
# Optional image helper
# -------------------------
def optional_image(uploaded_file: UploadFile | None):
    if uploaded_file:
        tmp_path = f"temp_{uploaded_file.filename}"
        with open(tmp_path, "wb") as f:
            f.write(uploaded_file.file.read())
        return handle_file(tmp_path)
    return None


# -------------------------
# Generate endpoint
# -------------------------
@app.post("/generate")
async def generate_video(
    prompt: str = Form(...),
    reference: UploadFile | None = File(None),
    x_api_key: str = Header(...)
):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")

    try:
        client = Client(API_URL)

        ref_image = optional_image(reference)

        # -------------------------
        # Start Job
        # -------------------------
        job = client.predict(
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

        # -------------------------
        # Poll logs
        # -------------------------
        stage1_preview = None
        worker_log = ""

        while True:

            monitor = client.predict(api_name="/update_monitor")

            last_completed = monitor[0]
            stage1 = monitor[1]
            worker_log = monitor[2]
            system_status = monitor[3]

            # save stage1 preview
            if stage1 and isinstance(stage1, dict):
                stage1_preview = stage1.get("video")

            # -------------------------
            # Detect Stage 2
            # -------------------------
            if "Stage 2:" in worker_log:
                client.predict(api_name="/cancel_job")
                break

            # If finished normally
            if last_completed and isinstance(last_completed, dict):
                return {
                    "status": "completed",
                    "video": last_completed.get("video")
                }

            time.sleep(5)

        # -------------------------
        # Return Stage 1 Preview
        # -------------------------
        return {
            "status": "cancelled_after_stage1",
            "preview_video": stage1_preview,
            "message": "Stage 2 detected — job cancelled to save time."
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))