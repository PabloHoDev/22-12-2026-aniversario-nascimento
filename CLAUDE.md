# CLAUDE.md do projeto

Reel em pixel art (Python, Pillow e NumPy) que homenageia o aniversário da mãe do Pablo e o nascimento do José,
em 22/12/2026. A página do GitHub Pages (`index.html`) serve os vídeos de `videos/`.

## Mapa

- `src/timeline.py`: as cenas, as durações e as legendas das duas versões (`mae` e `ambos`).
- `src/video.py`: os personagens e as cenas. A tela tem 270×480 e é ampliada 4× com vizinho mais próximo.
  O `outlined()` contorna os personagens, e o `shade()` faz as sombras frias.
- `src/audio.py`: a trilha original e os efeitos (sem música de terceiros).
- `src/mux.py` e `src/cover.py`: os vídeos finais e as capas, gravados em `versoes-consolidadas/`.
- `3d/`: a versão experimental em three.js, parada no roteiro antigo.

## Regras

- Os traços dos personagens foram aprovados um a um pelo Pablo. Não mude o rosto, a barba, as roupas ou a cor
  da pele sem ele pedir.
- Nunca versione as fotos de referência nem músicas de terceiros.
- Depois de mudar o vídeo, confira os quadros de teste antes do render completo e copie os MP4s
  `*-trilha-original.mp4` e as capas para `videos/`.
- Siga o [CONTRIBUTING.md](CONTRIBUTING.md): branch, Conventional Commits em português e PR com a CI verde.
