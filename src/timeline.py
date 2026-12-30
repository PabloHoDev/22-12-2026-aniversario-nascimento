"""Linha do tempo das versões consolidadas (vídeo e áudio leem daqui).

Versões:
  mae    -> homenagem só para a mãe
  ambos  -> homenagem para a mãe e para o bebê (a notícia chegou às 08:36)
"""

MSG_MAE = "Feliz aniversário, mãe! Tenho muito orgulho da senhora. Mais tarde estaremos juntos comemorando."
MSG_JARDE = ("Einar nasceu no meu aniversário de casamento, 22/07, e o José nasceu no meu aniversário "
             "de noivado com a Caroline, 22/12. Difícil esquecer o aniversário dos dois prodígios kkk")

VERSIONS = ("mae", "ambos")


def build(v):
    """Devolve (cenas, legendas, duração).

    cenas: lista de (ini, fim, chave, parâmetros)
    legendas: lista de (ini, fim, texto, posição) em tempo absoluto
    """
    assert v in VERSIONS
    sc = [
        ("ext", 9.0, {}, [(4.7, 8.8, "Mais uma madrugada trabalhando.", "top")]),
        ("room", 7.0, {}, [(1.2, 6.8, "Até que eu olhei o relógio...", "top")]),
        ("clock", 5.5, {}, [(1.8, 5.4, "03:00. Já era 22 de dezembro.", "top")]),
        ("face", 12.0, {}, [(1.0, 5.6, "Era aniversário da minha mãe.", "low"),
                            (6.1, 11.8, "Tudo o que eu sou começou com ela.", "low")]),
        ("dawn", 5.5, {"end": "07:30" if v == "mae" else "08:36"}, [(0.9, 5.3, "Horas depois...", "top")]),
    ]
    if v == "ambos":
        sc.append(("phone", 8.0, {"clock": "08:36", "note": "Ele nasceu!"},
                   [(2.0, 7.8, "08:36, chega a mensagem:\no filho dele nasceu!", "top")]))
    sc += [
        ("send", 7.6, {"to": "Mãe", "msg": MSG_MAE, "f": 50, "type": 3.0, "hold": 3.4, "yellow": True}, []),
        ("mae", 6.0, {}, []),
    ]
    if v == "ambos":
        sc += [
            ("jose", 3.5, {}, [(0.4, 3.3, "Bem-vindo, José.", "top")]),
            ("einar", 3.0, {}, [(0.3, 2.8, "E o Einar, meu sobrinho.", "top")]),
            ("send", 10.6, {"to": "Jarde", "msg": MSG_JARDE, "f": 46, "type": 4.2, "hold": 5.4, "yellow": False}, []),
            ("jarde", 5.5, {}, []),
        ]
    first = "Obrigado por tudo, mãe." if v == "mae" else "Naquele dia, a gente ia comemorar em dobro."
    sc.append(("final", 17.0, {}, [(0.8, 4.8, first, "low"),
                                   (5.1, 10.4, "Quando minha família vence,\neu venço também.", "quote"),
                                   (10.8, 17.0, "Você é uma vencedora, mãe.\nFeliz aniversário!", "final")]))

    scenes, caps, t = [], [], 0.0
    for key, dur, params, cs in sc:
        scenes.append((t, t + dur, key, params))
        for a, b, txt, pos in cs:
            caps.append((t + a, t + b, txt, pos))
        t += dur
    return scenes, caps, t
