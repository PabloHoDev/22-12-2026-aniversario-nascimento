"""Junta o vídeo renderizado com os dois áudios e gera as versões finais."""
import os
import subprocess

import imageio_ffmpeg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")
FF = imageio_ffmpeg.get_ffmpeg_exe()

JOBS = [
    ("video-sem-audio.mp4", "audio-completo.wav", "22-12-homenagem.mp4"),
    ("video-sem-audio.mp4", "audio-efeitos.wav", "22-12-homenagem-so-efeitos.mp4"),
    ("video3d-sem-audio.mp4", "audio-completo.wav", "22-12-homenagem-3d.mp4"),
    ("video3d-sem-audio.mp4", "audio-efeitos.wav", "22-12-homenagem-3d-so-efeitos.mp4"),
]
for video, audio, name in JOBS:
    if not os.path.exists(os.path.join(OUT, video)):
        print("pulando", name, "(falta", video + ")")
        continue
    subprocess.run([FF, "-v", "error", "-y", "-i", os.path.join(OUT, video), "-i", os.path.join(OUT, audio),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    os.path.join(OUT, name)], check=True)
    print("ok", name)
