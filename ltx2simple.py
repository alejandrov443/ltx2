import os
from fastapi import FastAPI, HTTPException, File, UploadFile, Form, Header
from gradio_client import Client, handle_file
import re
import requests
 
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
    print("REQUEST RECEIVED")
    print("Prompt:", prompt)
    print("Reference:", reference.filename if reference else None)
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")

    try:
        client = Client(API_URL)

        ref_image = optional_image(reference)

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

        job_id = str(result).split()[1]

        return {
            "status": "submitted",
            "result": str(job_id)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))




@app.post("/cancel")
async def generate_video(
    x_api_key: str = Header(...)
):
    print("CANCEL REQUEST RECEIVED")

    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")

    try:
        client = Client(API_URL)

        result = client.predict(
            api_name="/cancel_job"
        )

        return {
            "status": "cancelled",
            "result": str(result)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))





@app.post("/monitor")
async def generate_video(
    x_api_key: str = Header(...)
):
    print("Monitor request RECEIVED")
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")

    try:
        client = Client(API_URL)

        result = client.predict(            
            api_name="/update_monitor"
        )


        return {
            "status": "monitor request submitted",
            "result": str(result)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



