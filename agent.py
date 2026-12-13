import asyncio
import datetime
import io
import json
import os
import random
import re
import subprocess
import time
import urllib.parse
import urllib.request
from google import genai
from google.genai import errors
from PIL import Image, ImageDraw, ImageFilter, ImageStat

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
        "3. 4 Detailed Visual/Image Prompts (in English for image AI)\n"
        "4. YouTube Title, Description & 10 Hashtags\n"
        "5. Next Automation Step"
    ),
    "shorts_pack": (
        "Create a high-retention short-form video pack in Hinglish:\n"
        "1. 3 Hooks\n"
        "2. Clean Voiceover Script\n"
        "3. 4 Image/Scene Prompts (English)\n"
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
used_model = "local-fallback-pack"
last_err = None

for api_k in candidate_keys:
    try:
        client = genai.Client(api_key=api_k)
    except Exception as e:
        last_err = e
        continue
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
    print(f"[SCRIPT] Gemini unavailable ({last_err}). Using local script fallback.")
    output_text = (
        f"Title: {TASK[:80]} #Shorts\n\n"
        f"Hooks:\n"
        f"- {TASK} ke peeche ki asli kahani aapne shayad hi suni hogi.\n"
        f"- Ek aisa pal jahan sab kuch badal gaya.\n"
        f"- Aakhir tak dekhiye {TASK} ka sach.\n\n"
        f"Voiceover:\n"
        f"Aaj hum baat kar rahe hain {TASK} ke baare mein. "
        f"Har scene mein chhupa hai ek bada sabak aur ek naya mor. "
        f"Poori kahani ko dhyan se samjhein aur aise hi aur videos ke liye jude rahein.\n\n"
        f"Hashtags: #Shorts #Trending #Story #Viral #Hindi #Reels #Automation #Facts #Drama #Creator"
    )

narration_lines = []
for line in output_text.splitlines():
    cleaned = line.strip()
    if not cleaned:
        continue
    if cleaned.startswith(("#", "*", "-", "|", "1.", "2.", "3.", "4.", "5.")):
        continue
    if cleaned.lower().startswith(("title:", "hooks:", "voiceover:", "hashtags:")):
        cleaned = cleaned.split(":", 1)[1].strip()
    if cleaned:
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


def validate_and_save_image(raw_bytes, out_path, min_bytes=4000, min_dim=256):
    if not raw_bytes or len(raw_bytes) < min_bytes:
        return False, "too_small"
    head = raw_bytes[:120].lstrip().lower()
    if head.startswith((b"{", b"[", b"<html", b"<!doctype", b"error")):
        return False, "not_image_payload"
    try:
        with Image.open(io.BytesIO(raw_bytes)) as im:
            im.verify()
        with Image.open(io.BytesIO(raw_bytes)) as im:
            rgb = im.convert("RGB")
            w, h = rgb.size
            if w < min_dim or h < min_dim:
                return False, f"low_res_{w}x{h}"
            stat = ImageStat.Stat(rgb)
            avg_std = sum(stat.stddev) / 3.0
            avg_mean = sum(stat.mean) / 3.0
            if avg_std < 6.0:
                return False, f"flat_blank_image(std={avg_std:.1f})"
            if avg_mean < 4.0 or avg_mean > 251.0:
                return False, f"extreme_exposure(mean={avg_mean:.1f})"
            rgb.save(out_path, format="JPEG", quality=92)
        return True, f"ok_{w}x{h}_std{avg_std:.1f}"
    except Exception as e:
        return False, f"corrupt({e})"


def generate_procedural_art(scene_idx, seed_text):
    w, h = 1080, 1920
    palettes = [
        [(20, 10, 42), (88, 28, 110), (255, 175, 70), (12, 6, 24)],
        [(10, 24, 48), (28, 82, 138), (90, 225, 255), (6, 12, 26)],
        [(46, 12, 18), (132, 30, 42), (255, 120, 80), (16, 5, 8)],
        [(14, 34, 26), (30, 98, 76), (120, 255, 185), (6, 16, 12)],
    ]
    top_c, bot_c, acc_c, fg_c = palettes[(scene_idx - 1) % len(palettes)]
    rng = random.Random(scene_idx * 9973 + sum(ord(c) for c in seed_text))
    img = Image.new("RGB", (w, h), top_c)
    draw = ImageDraw.Draw(img, "RGBA")
    for y in range(h):
        t = y / float(h)
        r = int(top_c[0] * (1 - t) + bot_c[0] * t)
        g = int(top_c[1] * (1 - t) + bot_c[1] * t)
        b = int(top_c[2] * (1 - t) + bot_c[2] * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    ox = rng.randint(260, 820)
    oy = rng.randint(360, 760)
    orad = rng.randint(150, 280)
    for k in range(5, 0, -1):
        rad = int(orad * (1 + k * 0.25))
        draw.ellipse([ox - rad, oy - rad, ox + rad, oy + rad], fill=(*acc_c, int(35 / k)))
    draw.ellipse([ox - orad, oy - orad, ox + orad, oy + orad], fill=(*acc_c, 180))
    hy = rng.randint(1050, 1350)
    pts = [(0, h), (0, hy)] + [(x, hy + rng.randint(-120, 110)) for x in range(120, w, 120)] + [(w, hy), (w, h)]
    mid_c = tuple(max(0, int(c * 0.45)) for c in bot_c)
    draw.polygon(pts, fill=(*mid_c, 245))
    draw.rectangle([0, int(h * 0.78), w, h], fill=(*fg_c, 255))
    for _ in range(70):
        px, py, pr = rng.randint(0, w), rng.randint(0, h), rng.randint(3, 9)
        draw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(*acc_c, rng.randint(110, 230)))
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


HF_IMAGE_MODELS = [
    "black-forest-labs/FLUX.1-schnell",
    "black-forest-labs/FLUX.1-dev",
    "stabilityai/stable-diffusion-3.5-large-turbo",
    "stabilityai/stable-diffusion-3.5-large",
    "stabilityai/stable-diffusion-xl-base-1.0",
    "playgroundai/playground-v2.5-1024px-aesthetic",
    "SG161222/RealVisXL_V4.0",
    "Lykon/dreamshaper-xl-1-0",
    "prompthero/openjourney-v4",
]

IMAGEN_MODELS = [
    "imagen-4.0-generate-001",
    "imagen-3.0-generate-002",
]

POLLINATIONS_MODELS = [
    "flux",
    "flux-realism",
    "turbo",
]

scene_prompts = [
    f"{TASK}, dramatic cinematic lighting, ultra detailed vertical 9:16",
    f"{TASK}, epic atmosphere, rich colors, sharp focus, 9:16 portrait",
    f"{TASK}, moody dramatic shadows, high contrast editorial art, 9:16",
    f"{TASK}, photorealistic cinematic frame, volumetric light, 9:16",
]

raw_image_paths = []
image_labels = []

for idx, img_prompt in enumerate(scene_prompts, start=1):
    img_path = os.path.join(run_dir, f"scene_{idx}.jpg")
    saved_this_scene = False

    if not saved_this_scene and API_KEY.startswith("AIza"):
        try:
            g_client = genai.Client(api_key=API_KEY)
            for im_model in IMAGEN_MODELS:
                try:
                    im_resp = g_client.models.generate_images(
                        model=im_model,
                        prompt=img_prompt,
                        config={"number_of_images": 1, "aspect_ratio": "9:16"},
                    )
                    if im_resp and getattr(im_resp, "generated_images", None):
                        img_bytes = im_resp.generated_images[0].image.image_bytes
                        ok, reason = validate_and_save_image(img_bytes, img_path)
                        if ok:
                            raw_image_paths.append(img_path)
                            image_labels.append(f"scene_{idx}.jpg (Imagen:{im_model} | {reason})")
                            print(f"[IMG-GUARD] Saved scene_{idx} via Imagen:{im_model} ({reason})")
                            saved_this_scene = True
                            break
                        else:
                            print(f"[IMG-GUARD] Rejected Imagen:{im_model} for scene_{idx}: {reason}")
                except Exception as e:
                    print(f"[IMAGEN] {im_model} failed for scene_{idx}: {e}")
        except Exception as e:
            print(f"[IMAGEN] Client init failed: {e}")

    if not saved_this_scene and HF_TOKEN:
        hf_headers = {
            "Authorization": f"Bearer {HF_TOKEN}",
            "Content-Type": "application/json",
        }
        for hf_model in HF_IMAGE_MODELS:
            try:
                hf_url = f"https://router.huggingface.co/hf-inference/models/{hf_model}"
                payload = json.dumps({"inputs": img_prompt}).encode("utf-8")
                req = urllib.request.Request(hf_url, data=payload, headers=hf_headers, method="POST")
                with urllib.request.urlopen(req, timeout=75) as r:
                    img_bytes = r.read()
                    ok, reason = validate_and_save_image(img_bytes, img_path)
                    if ok:
                        raw_image_paths.append(img_path)
                        image_labels.append(f"scene_{idx}.jpg (HF:{hf_model} | {reason})")
                        print(f"[IMG-GUARD] Saved scene_{idx} via HF:{hf_model} ({reason})")
                        saved_this_scene = True
                        break
                    else:
                        print(f"[IMG-GUARD] Rejected HF:{hf_model} for scene_{idx}: {reason}")
            except Exception as e:
                print(f"[HF] {hf_model} failed for scene_{idx}: {e}")

    if not saved_this_scene:
        encoded_p = urllib.parse.quote(img_prompt)
        for p_model in POLLINATIONS_MODELS:
            try:
                seed_val = random.randint(1000, 999999)
                p_url = f"https://image.pollinations.ai/prompt/{encoded_p}?width=768&height=1344&model={p_model}&seed={seed_val}&nologo=true"
                req = urllib.request.Request(p_url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    img_bytes = r.read()
                    ok, reason = validate_and_save_image(img_bytes, img_path)
                    if ok:
                        raw_image_paths.append(img_path)
                        image_labels.append(f"scene_{idx}.jpg (Pollinations:{p_model} | {reason})")
                        print(f"[IMG-GUARD] Saved scene_{idx} via Pollinations:{p_model} ({reason})")
                        saved_this_scene = True
                        break
                    else:
                        print(f"[IMG-GUARD] Rejected Pollinations:{p_model} for scene_{idx}: {reason}")
            except Exception as e:
                print(f"[POLLINATIONS] {p_model} failed for scene_{idx}: {e}")

    if not saved_this_scene:
        art_bytes = generate_procedural_art(idx, f"{TASK}_{idx}")
        ok, reason = validate_and_save_image(art_bytes, img_path)
        if ok:
            raw_image_paths.append(img_path)
            image_labels.append(f"scene_{idx}.jpg (2D-Art-Fallback | {reason})")
            print(f"[IMG-GUARD] Saved scene_{idx} via 2D-Art-Fallback ({reason})")


def make_smooth_flow_clip(img_path, dur_sec, clip_idx, out_clip_path):
    total_frames = max(60, int(round(dur_sec * 30)))
    if clip_idx % 2 == 1:
        zp = f"zoompan=z='1.0+0.14*(on/{total_frames})':x='iw/2-(iw/zoom/2)+(on/{total_frames})*24':y='ih/2-(ih/zoom/2)-(on/{total_frames})*18':d={total_frames}:s=1080x1920:fps=30"
    else:
        zp = f"zoompan=z='1.14-0.14*(on/{total_frames})':x='iw/2-(iw/zoom/2)-(on/{total_frames})*24':y='ih/2-(ih/zoom/2)+(on/{total_frames})*18':d={total_frames}:s=1080x1920:fps=30"
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        img_path,
        "-vf",
        f"scale=1280:2280:force_original_aspect_ratio=increase,crop=1280:2280,{zp},format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "22",
        "-t",
        f"{dur_sec:.2f}",
        out_clip_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return os.path.exists(out_clip_path) and os.path.getsize(out_clip_path) > 1000


video_file = None
video_status = "Skipped"
motion_notes = []

if raw_image_paths:
    try:
        total_dur = 12.0
        if audio_file and os.path.exists(audio_file) and os.path.getsize(audio_file) > 500:
            probe = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    audio_file,
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            total_dur = max(6.0, float(probe.stdout.strip() or "12.0"))

        per_img_dur = max(2.5, total_dur / len(raw_image_paths))
        clip_paths = []

        for idx, p in enumerate(raw_image_paths, start=1):
            flow_clip = os.path.join(run_dir, f"flow_clip_{idx}.mp4")
            if make_smooth_flow_clip(p, per_img_dur, idx, flow_clip):
                clip_paths.append(flow_clip)
                motion_notes.append(f"scene_{idx}:smooth-flow-motion")

        list_txt = os.path.join(run_dir, "clips.txt")
        with open(list_txt, "w", encoding="utf-8") as lf:
            for cp in clip_paths:
                abs_cp = os.path.abspath(cp).replace("'", "'\\''")
                lf.write(f"file '{abs_cp}'\n")

        out_mp4 = os.path.join(run_dir, "short_video.mp4")
        has_audio = bool(audio_file and os.path.exists(audio_file) and os.path.getsize(audio_file) > 500)
        if has_audio:
            cmd = [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                list_txt,
                "-i",
                audio_file,
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "22",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-shortest",
                out_mp4,
            ]
        else:
            cmd = [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                list_txt,
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "22",
                out_mp4,
            ]
        subprocess.run(cmd, check=True)
        if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 1000:
            video_file = out_mp4
            video_status = f"Rendered ({os.path.basename(video_file)} | {', '.join(motion_notes)})"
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
                token=None,
                refresh_token=YT_REFRESH_TOKEN,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=YT_CLIENT_ID,
                client_secret=YT_CLIENT_SECRET,
                scopes=["https://www.googleapis.com/auth/youtube.upload"],
            )
            youtube = build("youtube", "v3", credentials=creds)
            short_title = (TASK[:90] + " #Shorts") if "#Shorts" not in TASK else TASK[:95]
            body = {
                "snippet": {
                    "title": short_title,
                    "description": f"{TASK}\n\n{output_text[:1500]}",
                    "categoryId": "22",
                },
                "status": {
                    "privacyStatus": "unlisted",
                    "selfDeclaredMadeForKids": False,
                },
            }
            media = MediaFileUpload(video_file, mimetype="video/mp4", resumable=True)
            req_yt = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
            res_yt = req_yt.execute()
            yt_status = f"Uploaded (videoId: {res_yt.get('id')}, privacy: unlisted)"
            print(f"[YT] {yt_status}")
        except Exception as e:
            yt_status = f"Failed ({e})"
            print(f"[YT] {yt_status}")
    else:
        yt_status = "Missing YT_REFRESH_TOKEN or video_file"
        print(f"[YT] {yt_status}")

report_path = os.path.join(run_dir, "result.md")
with open(report_path, "w", encoding="utf-8") as f:
    f.write(f"# Agent Result (`{safe_mode}`)\n\n")
    f.write(f"- **Model:** `{used_model}`\n")
    f.write(f"- **Task:** {TASK}\n")
    f.write(f"- **TTS Status:** `{tts_status}`\n")
    f.write(f"- **Video Status:** `{video_status}`\n")
    f.write(f"- **YouTube Status:** `{yt_status}`\n")
    if image_labels:
        f.write(f"- **Images:** `{', '.join(image_labels)}`\n")
    f.write("\n---\n\n")
    f.write(output_text + "\n")

print(f"=== DONE (model: {used_model}, dir: {run_dir}) ===")
print(f"TTS: {tts_status}")
print(f"VIDEO: {video_status}")
print(f"YT: {yt_status}")
print(output_text)
