"""UNTESTED starting point. Run in a Kaggle GPU notebook (2x T4) after uploading storyboard.json and outputs/keyframes/.

Writes outputs/wan/<shot>.mp4 from each keyframe + motion_prompt. Copy outputs/wan/ back into the repo and run `make film`;
shots.py uses these clips and falls back to Ken Burns for any shot without one.
Check the current Diffusers class names and the model card before running; APIs move.
"""
import json
import pathlib
import time

import torch
from diffusers import WanImageToVideoPipeline
from diffusers.utils import export_to_video, load_image

MODEL = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
OUT = pathlib.Path("outputs/wan")
OUT.mkdir(parents=True, exist_ok=True)
sb = json.load(open("storyboard.json"))

pipe = WanImageToVideoPipeline.from_pretrained(MODEL, torch_dtype=torch.bfloat16)
pipe.enable_model_cpu_offload()  # T4 memory

for s in sb["shots"]:
    dst = OUT / f'{s["id"]}.mp4'
    if dst.exists():  # resume after a session timeout
        continue
    t0 = time.time()
    img = load_image(f'outputs/keyframes/{s["id"]}.jpg')
    frames = pipe(image=img, prompt=s["motion_prompt"], height=480, width=480, num_frames=49,
                  generator=torch.Generator().manual_seed(s["seed"])).frames[0]
    export_to_video(frames, str(dst), fps=24)
    print(s["id"], f"{time.time() - t0:.0f}s")  # copy these into runs.jsonl / COSTS.md
