import sys
import os
from gradio_client import Client, handle_file

# -------------------------
# Configuration
# -------------------------
API_URL = "http://localhost:7860/"
STAGE1_DEST = r"C:\BitVidPremium\BitVid2003\BitVid11\wwwroot\ltxvideos"
os.makedirs(STAGE1_DEST, exist_ok=True)

client = Client(API_URL)

# -------------------------
# Get prompt from command line
# -------------------------
prompt = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Default prompt"

# -------------------------
# Optional reference image
# -------------------------
def optional_image(path_or_url):
    return handle_file(path_or_url) if path_or_url else None

# -------------------------
# Enqueue video generation job
# -------------------------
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

# -------------------------
# Return job ID for C# to track
# -------------------------
print(f"JOB_ID={job_result['job_id']}")