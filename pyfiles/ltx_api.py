from fastapi import FastAPI, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from gradio_client import Client, handle_file
import os, uuid

app = FastAPI(title="LTX 2 API")

# Folder to store finished videos
VIDEO_FOLDER = r"C:\wwwroot\ltxvideos"
os.makedirs(VIDEO_FOLDER, exist_ok=True)

# Serve videos publicly
app.mount("/videos", StaticFiles(directory=VIDEO_FOLDER), name="videos")

API_URL = "http://localhost:7860/"

class GenerateRequest(BaseModel):
    prompt: str

def optional_image(path_or_file):
    if path_or_file:
        return handle_file(path_or_file)
    return None

@app.post("/generate")
async def generate(request: GenerateRequest = None, image: UploadFile | None = None):

    # Support both JSON-only and multipart/form-data with 'request'
    if request is None:
        # FastAPI parses multipart/form-data JSON part named 'request'
        raise ValueError("No prompt provided")

    prompt = request.prompt
    img_path = None

    # Save optional uploaded image
    if image:
        img_path = os.path.join(VIDEO_FOLDER, f"{uuid.uuid4()}_{image.filename}")
        with open(img_path, "wb") as f:
            f.write(await image.read())

    # Connect to LTX 2 local API
    client = Client(API_URL)
    client.predict(
        prompt=prompt,
        preset="1536x1024 (Standard)",
        num_frames=242,
        disable_audio=False,
        frame_rate=24,
        steps=8,
        seed=10,
        randomize_seed=True,
        enable_fp8=True,
        checkpoint_path="./models/ltx-2-19b-distilled-fp8.safetensors",
        img1_path=optional_image(img_path),
        img1_idx=0,
        img1_str=0.8,
        api_name="/enqueue_job"
    )

    # Return newest video in folder
    files = sorted(
        [f for f in os.listdir(VIDEO_FOLDER) if f.endswith(".mp4")],
        key=lambda x: os.path.getctime(os.path.join(VIDEO_FOLDER, x)),
        reverse=True
    )

    latest_file = files[0] if files else None

    return {
        "message": "Video generated",
        "video_url": f"http://127.0.0.1:5002/videos/{latest_file}" if latest_file else None
    }