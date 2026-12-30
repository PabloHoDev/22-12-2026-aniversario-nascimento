# Prompts por cena: versão no estilo Pixar (IA)

> Rascunho de uma ideia que não foi adiante. Segue o roteiro antigo (antes do José e do Einar);
> a versão oficial é a pixel art gerada por `src/`.

## Como usar

1. **Comece pelas fichas dos personagens.** Gere primeiro a ficha de cada um (prompts abaixo),
   enviando a foto de referência junto. Escolha a melhor imagem e use-a como **referência de
   personagem** em todas as cenas; é o que mantém o rosto igual do começo ao fim.
2. **Cena por cena:** gere a **imagem-chave** com o prompt de imagem + a referência do
   personagem. Depois anime essa imagem numa ferramenta de imagem para vídeo, com o
   **prompt de movimento**.
3. **Sempre vertical 9:16.** Clipes de 4 a 8 s; a duração-alvo de cada cena está no título.
4. **Textos em português entram na edição, não na IA.** A IA erra letras e números. Deixe
   telas de monitor e celular "acesas e sem texto" e coloque depois as legendas, o "03:00",
   a notificação e os balões (os textos estão em `legenda-instagram.md` e no fim deste arquivo).
5. Em toda cena, cole o **bloco de estilo** e a descrição do personagem que aparece nela.

## Bloco de estilo (colar em todas as cenas)

```
Pixar-style 3D animated film still, stylized characters with slightly oversized heads and large expressive eyes, soft subsurface-scattered skin, detailed hair strands, cinematic lighting, shallow depth of field, warm emotional tone, high detail, vertical 9:16 composition
```

Negativo (se a ferramenta aceitar):

```
text, letters, numbers, watermark, logo, subtitles, extra fingers, deformed hands, photorealistic, uncanny, blurry face
```

## Fichas dos personagens

### Pablo (enviar a foto executiva como referência)

```
[ESTILO] Character sheet of PABLO: Brazilian man in his early 30s, warm light-brown tan skin, short dark-brown hair combed back with soft natural waves, full short dark beard connected to a mustache, thick dark eyebrows, dark brown eyes, kind confident face, navy blue button-up shirt with sleeves rolled to the forearm, black smartwatch on the left wrist. Front view, three-quarter view and profile, neutral light grey background.
```

### Mãe (enviar a selfie dela e a foto de vocês dois juntos)

```
[ESTILO] Character sheet of MOM: Brazilian woman in her 50s, warm tan skin, long straight dark-brown hair with a side part falling past the shoulders, thin rimless glasses, red lipstick, gentle warm smile, black sleeveless top with a criss-cross lattice neckline, thin gold necklace. She is shorter than Pablo: the top of her head reaches his chin. Front view, three-quarter view and profile, neutral light grey background.
```

### Jarde

```
[ESTILO] Character sheet of JARDE: Brazilian man in his early 30s who looks a lot like Pablo (same tan skin, short dark hair, full short dark beard), wearing large oversized square wire-frame eyeglasses in the style of Bill Gates in the 1980s, light blue casual shirt, joyful face of a brand-new father. Front view, three-quarter view and profile, neutral light grey background.
```

## Cenas

### 1. Cidade de madrugada (0:00–0:07, 7 s)

Imagem:
```
[ESTILO] Wide establishing shot of a quiet Brazilian city at 3 a.m., deep navy and violet night sky full of stars, big glowing full moon, apartment buildings with a few warm lit windows. In the center, one window glows bright cyan from a computer screen, with the small silhouette of a man sitting at a desk. Calm, lonely, beautiful mood.
```
Movimento:
```
Slow cinematic crane shot descending from the moon to the glowing cyan window, stars twinkling softly, a shooting star crosses the sky.
```

### 2. Programando de madrugada (0:07–0:14, 7 s)

Imagem:
```
[ESTILO] Over-the-shoulder shot from behind PABLO sitting at a wooden desk late at night, dark room lit by the cool cyan glow of a large monitor full of colorful lines of code, a small white crow logo subtly placed in the upper left corner of the code editor, coffee mug with steam, wall shelf with warm orange LED strip, hanging green plant and a small dark globe, window behind showing the night city and the moon.
```
Movimento:
```
Slow push-in toward the monitor, lines of code scrolling upward on the screen, Pablo typing, steam rising from the mug.
```

### 3. O relógio vira 03:00 (0:14–0:19, 4,5 s)

Imagem:
```
[ESTILO] Close-up of the corner of a computer screen at night, dim scrolling code in the background, a large digital clock area glowing soft cyan with no visible numbers, light reflecting on the edge of the monitor bezel.
```
Movimento:
```
Slow zoom into the clock area, the glow pulses brighter once as the hour changes.
```
Na edição: escrever "02:59" e trocar para "03:00" no pulso de luz; data "terça-feira, 22/12/2026".

### 4. Cai a ficha, sorriso e lágrima (0:19–0:29, 10 s; gerar em 2 clipes)

Imagem:
```
[ESTILO] Emotional close-up portrait of PABLO at night, face lit from the front by the cool blue light of the monitor and from behind by a warm orange rim light, blurred bokeh lights in the dark background. He has just realized it is his mother's birthday: eyes glistening, a sincere gentle smile forming, a single tear rolling down his cheek.
```
Movimento (clipe A, ~4 s):
```
He glances at the clock, his eyebrows lift slightly in realization, he blinks.
```
Movimento (clipe B, ~6 s):
```
A sincere warm smile slowly spreads across his face, his eyes fill with tears and a single tear rolls down his cheek, very slow camera push-in.
```

### 5. Da madrugada para a manhã (0:29–0:34, 5 s)

Imagem:
```
[ESTILO] View through an apartment window from inside a dark room, city skyline outside, sky transitioning from deep night to a pink and orange sunrise, small plant on the windowsill.
```
Movimento:
```
Time-lapse: stars fade, the sky goes from night blue to purple, orange and bright morning blue, the sun rises behind the buildings, clouds move fast, warm sunlight fills the room.
```

### 6. A notícia do nascimento (0:34–0:40, 6 s)

Imagem:
```
[ESTILO] Close-up of PABLO's hand holding a smartphone in a bright, warm morning room, sunlight through the window, the phone screen glowing with a soft purple-pink wallpaper and a blank white notification card near the top, no text.
```
Movimento:
```
The phone rises into frame, vibrates once, the notification card slides down from the top of the screen.
```
Na edição: hora "07:41" e notificação "Jarde · Ele nasceu! 👶💙".

### 7. Mensagem para a mãe: Pablo envia (0:40–0:45, 4,5 s)

Imagem:
```
[ESTILO] Medium shot of PABLO in the morning at home, bright window light, holding his phone with both hands at chest height, looking down at the screen with a tender smile, typing a message, cozy warm room.
```
Movimento:
```
He types with both thumbs, smiles more as he finishes, taps send.
```
Na edição: o balão com a mensagem para a mãe por cima.

### 8. A mãe recebe (0:45–0:49, 4,5 s)

Imagem:
```
[ESTILO] Medium shot of MOM in her bright kitchen with white tiled walls and a white refrigerator, morning light, holding her phone and reading a message, her face lighting up with a moved, loving smile.
```
Movimento:
```
Her phone buzzes, she picks it up, reads, puts her hand on her chest and smiles with emotion.
```

### 9. Mensagem para o Jarde: Pablo envia (0:49–0:55, 6 s)

Imagem:
```
[ESTILO] Medium shot of PABLO at home in the morning, holding his phone and typing, a playful amused grin, bright cozy room.
```
Movimento:
```
He types quickly, laughs to himself, taps send.
```
Na edição: o balão com a mensagem para o Jarde por cima.

### 10. O Jarde recebe (0:55–0:59, 4 s)

Imagem:
```
[ESTILO] Medium shot of JARDE in a light blue maternity room, a blue balloon floating behind him, holding his phone, laughing out loud while reading a message, eyes closed with joy behind his oversized square glasses.
```
Movimento:
```
His phone buzzes, he reads it and bursts out laughing, shoulders shaking.
```
### 11. Final: comemorar em dobro (0:59–1:07, 8 s)

Imagem:
```
[ESTILO] Warm golden-hour portrait of PABLO smiling peacefully, soft sunlight from the side, glowing orange and cream background, small floating hearts and sparkles drifting upward, feeling of gratitude and family love, empty space in the lower third for text.
```
Movimento:
```
Very slow push-in, hearts and sparkles float upward, he smiles and breathes calmly, gentle light flare.
```
Na edição: "Naquele dia, a gente ia comemorar em dobro." e depois "Quando minha família vence, eu venço também." + "22.12".

## Textos para a edição

| Tempo | Texto |
|---|---|
| 0:01 | 22 DE DEZEMBRO |
| 0:02 | Mais uma madrugada de código. |
| 0:09 | Até que eu olhei o relógio... |
| 0:16 | 03:00. Já era 22 de dezembro. |
| 0:20 | Era aniversário da minha mãe. |
| 0:24 | Tudo o que eu sou começou com ela. |
| 0:30 | Horas depois... |
| 0:36 | O filho do meu amigo de infância tinha acabado de nascer. |
| 0:40 | Balão: Feliz aniversário, mãe! Tenho muito orgulho da senhora. Mais tarde estaremos juntos comemorando. |
| 0:49 | Balão: Einar nasceu no meu aniversário de casamento, 22/07, e o José nasceu no meu aniversário de noivado com a Caroline, 22/12. Difícil esquecer o aniversário dos dois prodígios kkk |
| 1:00 | Naquele dia, a gente ia comemorar em dobro. |
| 1:03 | Quando minha família vence, eu venço também. |
