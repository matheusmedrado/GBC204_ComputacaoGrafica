# Trabalho 2: Thousand Sunny — Defesa do Convés

Mini game 2D inspirado em **One Piece**. O Thousand Sunny fica no centro do mar, cercado por navios da Marinha. Você controla o canhão do convés: gire, dispare e proteja o casco pelo maior número de ondas que conseguir.

![Thousand Sunny no centro do mar, com navios da Marinha e balas de canhão em volta](docs/tela.png)

## Como rodar

Precisa de Python 3.11 ou mais novo. Na raiz do repositório:

```bash
cd miniGame
python3 -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

No Windows, use `python` no lugar de `python3`. Com o ambiente ativado, também dá para rodar pela raiz com `python miniGame/main.py` ou `python -m miniGame.main`.

## Como jogar

| Ação | Controle |
|---|---|
| Mirar | Mova o mouse no mar ou segure A/D ou ←/→ para girar |
| Disparar | Clique com o botão esquerdo no mar ou segure Espaço |
| Pausar ou retomar | P |
| Reiniciar | R |
| Sair | Esc |

- Afundar um navio vale **100 pontos**. Interceptar uma bala inimiga vale **10**. A barra do canhão mostra quando ele está pronto para disparar de novo.
- Tiros da Marinha tiram **1 ponto de casco**. Uma colisão entre navios tira **2**. Com o casco em zero, o Sunny afunda.
- Dê fim aos navios de uma onda para começar a próxima. As ondas seguintes trazem mais navios, que avançam e disparam mais depressa, até o limite de dificuldade.

## Onde está cada requisito

| Requisito | Onde |
|---|---|
| Jogo jogável, com regras claras | `game.py`: casco, pontuação, ondas, pausa e reinício; `render.py`: HUD e controles na tela |
| Translação, rotação e escala | `transform.py`: matrizes 3×3 em coordenadas homogêneas, com pontos em linha; `game.py`: `ship_matrix` compõe escala → rotação → translação para os navios. O canhão gira, as balas transladam e os navios crescem ao chegar e encolhem ao afundar |
| Colisões próprias | `collision.py` e `game.py`: círculo contra casco convexo por SAT, casco contra casco por SAT e círculo contra círculo para interceptar balas. Os cascos da Marinha são testados com os vértices já transformados |
| Primitivas gráficas | `raster.py`: Bresenham, círculos pelo ponto médio e preenchimento de polígonos por linhas de varredura; `render.py`: cascos, velas, tiros, ondas e efeitos |
| Game loop, update e render separados | `main.py`: acumula o delta de tempo e chama `Game.update` em passos de 1/60 s antes de desenhar; o OpenGL só apresenta o framebuffer RGB |
| Eventos de teclado e mouse em tempo real | `controls.py`: callbacks do GLFW para teclas pressionadas, posição do mouse e cliques |

## Testes

Na raiz do repositório, com o ambiente ativado:

```bash
python -m unittest discover -s miniGame/tests
```

Os testes cobrem as transformações, os contatos e separações nas colisões e os estados de disparo, onda, derrota, reinício e pausa.
