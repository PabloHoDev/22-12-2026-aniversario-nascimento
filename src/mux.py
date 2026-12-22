"""Junta o vídeo renderizado com os dois áudios e gera as versões finais."""
import os
import subprocess

import imageio_ffmpeg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")
FF = imageio_ffmpeg.get_ffmpeg_exe()

for audio, name in (("audio-completo.wav", "22-12-homenagem.mp4"), ("audio-efeitos.wav", "22-12-homenagem-so-efeitos.mp4")):
    subprocess.run([FF, "-v", "error", "-y", "-i", os.path.join(OUT, "video-sem-audio.mp4"), "-i", os.path.join(OUT, audio),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    os.path.join(OUT, name)], check=True)
    print("ok", name)
