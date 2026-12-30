# Como contribuir

Este é um projeto pessoal, mas segue o mesmo fluxo de um time de software.

## Fluxo

1. A `main` é sempre estável: a página do GitHub Pages é publicada a partir dela.
2. Crie uma branch a partir da `main` atualizada, no formato `tipo/descricao-curta`
   (`feat/`, `fix/`, `docs/`, `chore/`, `ci/`, `refactor/`, `perf/`).
3. Faça commits no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/), em português e
   no imperativo, agrupados por assunto. Exemplo: `feat(video): mostra o Einar de macacão de dinossauro`.
4. Abra um Pull Request com o template preenchido. A CI precisa passar.
5. O merge é feito com *Squash and merge*, e a branch é apagada depois.

## Antes de abrir o PR

```bash
pip install -r requirements.txt ruff
ruff check src
python src/video.py test ambos 3 30 62 65 95   # olhe os quadros em out/frames/
```

Se a mudança altera o vídeo, renderize as duas versões, confira a duração e a cor com o ffprobe e atualize as
cópias em `videos/` (que a página serve).

## O que nunca entra no repositório

- Fotos pessoais (`*.jpg`, `*.jpeg` e `*.png`, exceto as capas em `videos/`).
- Música de terceiros: a trilha é sintetizada em `src/audio.py`.
- Segredos e arquivos `.env*`.
