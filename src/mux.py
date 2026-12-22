"""Junta vídeo + áudio e grava as versões consolidadas em versoes-consolidadas/."""
import os
import subprocess

import imageio_ffmpeg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")
DST = os.path.join(ROOT, "versoes-consolidadas")
FF = imageio_ffmpeg.get_ffmpeg_exe()

NAMES = {"mae": "homenagem-mae", "ambos": "homenagem-mae-e-bebe"}

os.makedirs(DST, exist_ok=True)
for v, base in NAMES.items():
    video = os.path.join(OUT, f"video-{v}-sem-audio.mp4")
    if not os.path.exists(video):
        print("pulando", base, "(falta o vídeo)")
        continue
    for audio, suf in ((f"audio-{v}-efeitos.wav", "para-sign-of-the-times"), (f"audio-{v}-completo.wav", "trilha-original")):
        name = f"{base}-{suf}.mp4"
        subprocess.run([FF, "-v", "error", "-y", "-i", video, "-i", os.path.join(OUT, audio),
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart",
                        os.path.join(DST, name)], check=True)
        print("ok", name)
