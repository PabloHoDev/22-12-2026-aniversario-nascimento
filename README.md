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

## Versões consolidadas

A versão oficial é a **pixel art** (os personagens ficaram mais parecidos), em duas
homenagens: só para a mãe (`mae`) e para a mãe e o bebê (`ambos`). A linha do tempo das duas
fica em `src/timeline.py`, lida pelo vídeo e pelo áudio. A versão 3D (`3d/`) ficou como
experimento de comparação.

## Decisões

- **Sem música de terceiros embutida.** A trilha é original. Para usar a música oficial
  (por exemplo *Sign of the Times*), publique a versão `-efeitos` e adicione a música pela
  biblioteca do Instagram, que é licenciada. Música protegida embutida costuma ser silenciada
  ou derrubada.
- **Personagens desenhados a partir de fotos de referência**, que ficam fora do git.

## Como rodar

```bash
pip install pillow numpy imageio-ffmpeg
python src/video.py test mae 10 26 47  # quadros de teste em out/frames/ (versão mae ou ambos)
python src/audio.py                     # áudios das duas versões em out/
python src/video.py render mae          # out/video-mae-sem-audio.mp4
python src/video.py render ambos        # out/video-ambos-sem-audio.mp4
cd 3d && npm install && node render.js render && cd ..   # out/video3d-sem-audio.mp4
python src/mux.py                       # versões finais em versoes-consolidadas/
```
