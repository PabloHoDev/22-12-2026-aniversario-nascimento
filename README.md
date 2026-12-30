# 22/12

### ▶️ [Assista ao vídeo aqui](https://pablohodev.github.io/22-12-2026-aniversario-nascimento/)

<a href="https://pablohodev.github.io/22-12-2026-aniversario-nascimento/"><img src="videos/capa-homenagem-mae.png" alt="Capa do vídeo: 22.12, eu e minha mãe em pixel art, com a frase Quando minha família vence, eu venço também. Clique para assistir." width="270"></a>

Duas versões, com som, direto no navegador: uma para a minha mãe e outra para ela e para o José.

---

Eram três da manhã do dia 22 de dezembro de 2026. Eu estava trabalhando, como em tantas outras madrugadas, com o
código subindo na tela e a casa em silêncio. Olhei o relógio e a ficha caiu: já era 22.

Era o aniversário da minha mãe.

Algumas horas depois, chegou a mensagem: o José tinha nascido. O José é filho de um grande amigo de infância, e
nasceu justo no dia 22/12. É o aniversário da minha mãe e também o aniversário do meu noivado com a Caroline.

Aí veio o Einar na cabeça. O Einar é filho do meu irmão e nasceu em 22/07/2025, no dia do meu aniversário de
casamento.

Duas crianças, duas datas que já eram importantes para mim e que agora ficaram ainda maiores. Ali, sozinho na
madrugada, meu peito se encheu de gratidão. Pela minha mãe, que começou tudo. Pela Caroline. Pelo meu irmão e pelo
Einar. Pelo meu amigo e pelo José, que acabou de chegar.

Não teve nada de grandioso naquela hora. Foi só um homem cansado na frente do computador, sorrindo sozinho, feliz
pela família. E foi um dos momentos mais bonitos do meu ano.

Este repositório é o jeito que encontrei de guardar esse dia: um vídeo curto, em pixel art, contando aquela
madrugada.

> **Quando minha família vence, eu venço também.**

Feliz aniversário, mãe. Você é uma vencedora.

Bem-vindo ao mundo, José.

---

## Como o vídeo foi feito

Um Reel vertical (1080×1920, 30 fps) em pixel art, com tudo desenhado em código, em duas versões com o mesmo
começo: uma só para a minha mãe (1:09) e outra para ela e para o José (1:40).

- **Python, Pillow e NumPy**: a arte é desenhada numa tela de 270×480 e ampliada 4× sem suavização, para o pixel
  ficar nítido. Os textos usam a fonte [Nunito](https://fonts.google.com/specimen/Nunito) (OFL), em `assets/fonts/`.
- **imageio-ffmpeg**: codifica os quadros em H.264, com a cor em bt709.
- **Áudio sintetizado** (`src/audio.py`): trilha original de piano mais os efeitos (teclado, relógio, notificação e
  envio). Não há música de terceiros no repositório. Para usar *Sign of the Times*, publique a versão sem música e
  adicione a faixa pela biblioteca licenciada do Instagram.
- **three.js** (`3d/`): uma versão 3D feita para comparar. A oficial é a pixel art.
- As fotos que serviram de referência para os personagens ficam fora do Git.

```bash
pip install -r requirements.txt
python src/video.py test mae 10 30 66  # quadros de teste em out/frames/ (versão mae ou ambos)
python src/audio.py                    # áudio das duas versões em out/
python src/video.py render mae         # out/video-mae-sem-audio.mp4
python src/video.py render ambos       # out/video-ambos-sem-audio.mp4
python src/mux.py                      # vídeos finais em versoes-consolidadas/
python src/cover.py                    # capas dos Reels em versoes-consolidadas/
```

A linha do tempo das duas versões fica em `src/timeline.py`, e as legendas para o post estão em
[`docs/legenda-instagram.md`](docs/legenda-instagram.md).

## Licença

O código está sob a licença [MIT](LICENSE). Os vídeos, as capas, os personagens e este texto são da família e não
estão licenciados para reuso. A fonte Nunito segue a [SIL Open Font License](assets/fonts/OFL.txt). Para
contribuir, veja o [CONTRIBUTING.md](CONTRIBUTING.md).
