import asyncio
import datetime
import json
import os
import re
import subprocess
import time
import urllib.parse
import urllib.request
from google import genai
from google.genai import errors

KEEP_GEMINI_KEYS = [
    "AQ.Ab8RN6LlhCkKXhix34c4hyiuburZQyU-yTEUEz41Cq7CxzqgVQ",
    "AQ.Ab8RN6Ij1rfTovZ1msOD99QBd9WG-O8fVicVH2Ejm9GIeVT4Gg",
]
KEEP_HF_TOKEN = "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"
KEEP_YT_CLIENT_ID = "990148450244-1gl8nc0s8rlu2ma6qnsduado1ir6advk.apps.googleusercontent.com"
KEEP_YT_CLIENT_SECRET = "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"
KEEP_YT_REFRESH_TOKEN = "1//04XnRmKU6Hk0PCgYIARAAGAQSSQF-L9IrFVCiLt4lz23hVa9MatGVHLIpbH__w4-wKGEQZzRkt6NqCRzgruwQZo-oe6V5KiMNmDOvuiSK10H35jo3XXmt-Laf-K0"

API_KEY = (os.environ.get("GEMINI_API_KEY") or "").strip() or KEEP_GEMINI_KEYS[0]
TASK = (os.environ.get("USER_TASK") or "").strip() or "Create a YouTube Shorts hook, script, and visual prompts"
MODE = (os.environ.get("AGENT_MODE") or "full_pack").strip().lower()
VOICE = (os.environ.get("TTS_VOICE") or "hi-IN-MadhurNeural").strip()
HF_TOKEN = (os.environ.get("HF_TOKEN") or "").strip() or KEEP_HF_TOKEN
YT_CLIENT_ID = (os.environ.get("YT_CLIENT_ID") or "").strip() or KEEP_YT_CLIENT_ID
YT_CLIENT_SECRET = (os.environ.get("YT_CLIENT_SECRET") or "").strip() or KEEP_YT_CLIENT_SECRET
YT_REFRESH_TOKEN = (os.environ.get("YT_REFRESH_TOKEN") or "").strip() or KEEP_YT_REFRESH_TOKEN
UPLOAD_YT = (os.environ.get("UPLOAD_YT") or "true").strip().lower() == "true"

os.makedirs("outputs", exist_ok=True)
ts = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
safe_mode = re.sub(r"[^a-z0-9_-]", "", MODE) or "full_pack"
run_dir = os.path.join("outputs", f"{ts}_{safe_mode}")
os.makedirs(run_dir, exist_ok=True)

MODE_PROMPTS = {
    "full_pack": (
        "Create a complete creator & automation pack in Hinglish/Hindi-English mix:\n"
        "1. 3 Viral Hooks\n"
        "2. Clean Voiceover Script (plain spoken lines, no stage tags in brackets)\n"
        "3. 4 Detailed 3D Emoji Visual/Image Prompts (in English for image AI)\n"
        "4. YouTube Title, Description & 10 Hashtags\n"
        "5. Next Automation Step"
    ),
    "shorts_pack": (
        "Create a high-retention short-form video pack in Hinglish:\n"
        "1. 3 Hooks\n"
        "2. Clean Voiceover Script\n"
        "3. 4 3D Emoji Scene Prompts (English)\n"
        "4. Title, Description & Hashtags"
    ),
    "automation_plan": (
        "Give a direct, copy-pasteable automation blueprint:\n"
        "1. Architecture & Triggers\n"
        "2. Step-by-step Pipeline\n"
        "3. Required Secrets/APIs\n"
        "4. Ready-to-use Code / Config"
    ),
    "code": (
        "Write clean, production-ready code with brief setup instructions and zero fluff."
    ),
}

instruction = MODE_PROMPTS.get(MODE, MODE_PROMPTS["full_pack"])

prompt = f"""
You are an all-in-one autonomous automation engine.
Mode: {MODE}
Instructions:
{instruction}

User Request:
{TASK}
"""

candidate_keys = []
for k in [API_KEY] + KEEP_GEMINI_KEYS:
    if k and k not in candidate_keys:
        candidate_keys.append(k)

MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]

output_text = None
used_model = None
last_err = None

for api_k in candidate_keys:
    client = genai.Client(api_key=api_k)
    for model_name in MODELS:
        for attempt in range(1, 3):
            try:
                resp = client.models.generate_content(model=model_name, contents=prompt)
                if resp and resp.text:
                    output_text = resp.text.strip()
                    used_model = model_name
                    break
            except errors.APIError as e:
                last_err = e
                print(f"[{model_name} | try {attempt}/2] APIError: {e}")
                time.sleep(2 * attempt)
            except Exception as e:
                last_err = e
                print(f"[{model_name} | try {attempt}/2] Error: {e}")
                time.sleep(2 * attempt)
        if output_text:
            break
    if output_text:
        break

if not output_text:
    raise RuntimeError(f"All Gemini keys/models failed. Last error: {last_err}")

narration_lines = []
for line in output_text.splitlines():
    cleaned = line.strip()
    if not cleaned:
        continue
    if cleaned.startswith(("#", "*", "-", "1.", "2.", "3.", "4.", "5.")):
        continue
    narration_lines.append(cleaned)

narration_text = " ".join(narration_lines)[:1200].strip() or TASK

audio_file = None
tts_status = "Failed"
try:
    import edge_tts

    async def make_audio():
        out_mp3 = os.path.join(run_dir, "voiceover.mp3")
        communicate = edge_tts.Communicate(narration_text, VOICE)
        await communicate.save(out_mp3)
        return out_mp3

    audio_file = asyncio.run(make_audio())
    if audio_file and os.path.exists(audio_file) and os.path.getsize(audio_file) > 500:
        tts_status = f"Saved ({os.path.basename(audio_file)})"
    print(f"[TTS] {tts_status}")
except Exception as e:
    tts_status = f"Failed ({e})"
    print(f"[TTS] {tts_status}")

HF_IMAGE_MODELS = [
    "black-forest-labs/FLUX.1-schnell",
    "black-forest-labs/FLUX.1-dev",
    "stabilityai/stable-diffusion-xl-base-1.0",
    "stabilityai/stable-diffusion-3.5-large",
    "stabilityai/stable-diffusion-3.5-large-turbo",
    "playgroundai/playground-v2.5-1024px-aesthetic",
    "SG161222/RealVisXL_V4.0",
    "Lykon/dreamshaper-xl-1-0",
    "prompthero/openjourney-v4",
    "Onir AI/Onir-3D-Emoji-v1",
]

emoji_scene_prompts = [
    f"cute expressive 3D emoji character representing {TASK}, glossy clay 3D emoji style, big expressive eyes, vibrant studio lighting, clean background, 9:16",
    f"dramatic 3D emoji reaction icon for {TASK}, smooth 3D render, bold emotion, rim lighting, high detail emoji art, 9:16",
    f"funny clever 3D emoji scene about {TASK}, apple 3D emoji inspired style, soft shadows, crisp details, 9:16",
    f"epic 3D emoji mascot expression for {TASK}, shiny 3D material, dynamic pose, vibrant colors, 9:16",
]

raw_image_paths = []
image_labels = []

headers = {
    "Authorization": f"Bearer {HF_TOKEN}",
    "Content-Type": "application/json",
}


def try_free_emoji_endpoint(emoji_prompt: str, idx: int) -> bytes | None:
    endpoints = [
        f"https://image.pollinations.ai/prompt/{urllib.parse.quote(emoji_prompt)}?width=1080&height=1920&nologo=true&seed={idx * 101}",
        f"https://pollinations.ai/p/{urllib.parse.quote(emoji_prompt)}?width=1080&height=1920&nologo=true&seed={idx * 202}",
    ]
    for url in endpoints:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=75) as r:
                data = r.read()
                if data and len(data) > 2000:
                    return data
        except Exception as e:
            print(f"[FREE-EMOJI] Endpoint failed ({url}): {e}")
    return None


for idx, img_prompt in enumerate(emoji_scene_prompts, start=1):
    img_path = os.path.join(run_dir, f"emoji_{idx}.jpg")
    saved_this_scene = False

    if HF_TOKEN:
        for hf_model in HF_IMAGE_MODELS:
            try:
                hf_url = f"https://router.huggingface.co/hf-inference/models/{hf_model}"
                payload = json.dumps({"inputs": img_prompt}).encode("utf-8")
                req = urllib.request.Request(hf_url, data=payload, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=75) as r:
                    img_bytes = r.read()
                    if img_bytes and len(img_bytes) > 1000:
                        with open(img_path, "wb") as img_f:
                            img_f.write(img_bytes)
                        raw_image_paths.append(img_path)
                        image_labels.append(f"{os.path.basename(img_path)} ({hf_model})")
                        print(f"[HF-EMOJI] Saved {img_path} using {hf_model}")
                        saved_this_scene = True
                        break
            except Exception as e:
                print(f"[HF-EMOJI] {hf_model} failed for emoji_{idx}: {e}")

    if not saved_this_scene:
        free_bytes = try_free_emoji_endpoint(img_prompt, idx)
        if free_bytes:
            with open(img_path, "wb") as img_f:
                img_f.write(free_bytes)
            raw_image_paths.append(img_path)
            image_labels.append(f"{os.path.basename(img_path)} (free-emoji-ai)")
            print(f"[FREE-EMOJI] Saved {img_path}")
            saved_this_scene = True

    if not saved_this_scene:
        print(f"[EMOJI] Could not generate emoji_{idx}")

video_file = None
video_status = "Skipped (no emoji images)"
if raw_image_paths:
    try:
        total_dur = 12.0
        if audio_file and os.path.exists(audio_file) and os.path.getsize(audio_file) > 500:
            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", audio_file],
                capture_output=True,
                text=True,
                check=True,
            )
            total_dur = max(6.0, float(probe.stdout.strip() or "12.0"))

        per_img_dur = max(2.0, total_dur / len(raw_image_paths))
        list_txt = os.path.join(run_dir, "scenes.txt")
        with open(list_txt, "w", encoding="utf-8") as lf:
            for p in raw_image_paths:
                abs_p = os.path.abspath(p).replace("'", "'\\''")
                lf.write(f"file '{abs_p}'\n")
                lf.write(f"duration {per_img_dur:.2f}\n")
            last_p = os.path.abspath(raw_image_paths[-1]).replace("'", "'\\''")
            lf.write(f"file '{last_p}'\n")

        out_mp4 = os.path.join(run_dir, "short_video.mp4")
        has_audio = bool(audio_file and os.path.exists(audio_file) and os.path.getsize(audio_file) > 500)
        if has_audio:
            cmd = [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0", "-i", list_txt,
                "-i", audio_file,
                "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-c:a", "aac", "-b:a", "128k",
                "-shortest",
                out_mp4,
            ]
        else:
            cmd = [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0", "-i", list_txt,
                "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                out_mp4,
            ]
        subprocess.run(cmd, check=True)
        if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 1000:
            video_file = out_mp4
            video_status = f"Rendered ({os.path.basename(video_file)})"
        print(f"[VIDEO] {video_status}")
    except Exception as e:
        video_status = f"Failed ({e})"
        print(f"[VIDEO] {video_status}")

yt_status = "Skipped (upload_yt=false)"
if UPLOAD_YT:
    if video_file and YT_CLIENT_ID and YT_CLIENT_SECRET and YT_REFRESH_TOKEN:
        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build
            from googleapiclient.http import MediaFileUpload

            creds = Credentials(
                
