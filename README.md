# 22/12 — vídeo de homenagem (pixel art e 3D)

Reel vertical (1080×1920, 30 fps, 67 s), em duas versões visuais com o mesmo roteiro e o mesmo áudio (pixel art e 3D estilizado), de homenagem: a madrugada de código em que
o relógio vira 03:00 e cai a ficha de que é aniversário da minha mãe; de manhã, a notícia de que o
filho de um amigo de infância nasceu; as mensagens; e o fecho *"Quando minha família vence, eu
venço também."*

## Stack

- **Python + Pillow + NumPy**: toda a arte é desenhada em código numa tela de 270×480 e ampliada
  4× sem suavização, o que mantém o pixel nítido. Os textos usam a fonte
  [Pixelify Sans](https://fonts.google.com/specimen/Pixelify+Sans) (OFL) em `assets/fonts/`.
- **three.js** (`3d/`): versão 3D com personagens de formas arredondadas, luz suave e sombras,
  renderizada quadro a quadro no Edge headless via `playwright-core`.
- **imageio-ffmpeg**: codifica os quadros em H.264 e junta o áudio.
- **Áudio sintetizado** (`src/audio.py`): trilha original de piano em Ré maior + efeitos
  (teclado, relógio, notificação, vibração, envio).

## Decisões

- **Sem música de terceiros embutida.** A trilha é original. Para usar a música oficial
  (por exemplo *Sign of the Times*), publique a versão `-efeitos` e adicione a música pela
  biblioteca do Instagram, que é licenciada. Música protegida embutida costuma ser silenciada
  ou derrubada.
- **Personagens desenhados a partir de fotos de referência**, que ficam fora do git.

## Como rodar

```bash
pip install pillow numpy imageio-ffmpeg
python src/video.py test 10 26 47.5   # quadros de teste em out/frames/
python src/audio.py                    # out/audio-completo.wav e out/audio-efeitos.wav
python src/video.py render             # out/video-sem-audio.mp4
cd 3d && npm install && node render.js render && cd ..   # out/video3d-sem-audio.mp4
python src/mux.py                      # junta vídeo + áudio nas versões finais (pixel e 3D)
```
