# fastapi_ltx2_rz.py
import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Header
from fastapi.responses import JSONResponse
from gradio_client import Client

# -------------------------
# Configuration
# -------------------------
API_URL = "http://localhost:7860/"  # Replace with actual LTX2 API endpoint
OUTPUT_DIR = "wwwroot/ltxvideos"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# -------------------------
# FastAPI app
# -------------------------
app = FastAPI(title="LTX2 Video Generation API")
client = Client(API_URL)
API_KEY = "supersecretkey"  # optional check if needed

# -------------------------
# Video generation endpoint
# -------------------------
@app.post("/generate_video")
async def generate_video(
    prompt: str = Form(...),
    reference: UploadFile | None = File(None),
    x_api_key: str | None = Header(None)
):
    # Optional API key check
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")

    try:
        # Save reference image if provided
        ref_image_path = None
        if reference:
            filename = f"{uuid.uuid4()}_{reference.filename}"
            ref_image_path = os.path.join(OUTPUT_DIR, filename)
            with open(ref_image_path, "wb") as f:
                shutil.copyfileobj(reference.file, f)

        # Call LTX2 API
        result = client.predict(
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

            img1_path=ref_image_path,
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

        # Return job info
        return JSONResponse({
            "success": True,
            "job_id": getattr(result, "id", None),
            "output": getattr(result, "output_path", None)
        })

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
async def root():
    return {"message": "LTX2 Video Generation API is running"}