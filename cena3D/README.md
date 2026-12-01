# Trabalho 3: Going Merry — Cena 3D

Visualizador 3D em OpenGL 3.3 Core do **Going Merry** (One Piece), modelado em estilo low-poly no Blender. A aplicação carrega o modelo exportado em Wavefront `.obj`/`.mtl`, posiciona o navio sobre um oceano animado e permite navegar livremente ao redor da cena com câmera em órbita.

![Going Merry navegando no visualizador OpenGL 3D](docs/tela.png)

## Como rodar

Precisa de Python 3.11 ou mais novo. Na raiz do repositório:

```bash
cd cena3D
python3 -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

No Windows, use `python` no lugar de `python3`. Com o ambiente ativado, também dá para rodar pela raiz com `python cena3D/main.py` ou `python -m cena3D.main`.

## Controles

| Ação | Controle |
|---|---|
| Orbitar câmera ao redor do navio | Arrastar botão esquerdo do mouse, ou `W`/`A`/`S`/`D` e setas |
| Aproximar / afastar (zoom) | Roda do mouse, ou `E`/`Q` e `+`/`-` |
| Mover alvo da câmera (pan) | Arrastar botão direito (ou `Shift` + botão esquerdo) |
| Ajustar campo de visão (FOV) | `[` e `]` (ou `F` e `G`) |
| Ângulos prontos (3/4, proa, popa, topo) | `1`, `2`, `3`, `4` |
| Pausar ou retomar balanço no mar | `Espaço` |
| Alternar wireframe | `Tab` |
| Girar direção do sol (luz difusa) | `J` / `K` ou `L` (órbita automática da luz) |
| Resetar câmera e cena | `R` |
| Sair | `Esc` |

## Onde está cada requisito

| Requisito | Onde |
|---|---|
| Modelo 3D criado no Blender | `assets/going_merry.blend` (arquivo fonte do Blender) e `blender/build_going_merry.py` (script `bpy`/`bmesh` que gera o `.blend` e exporta `assets/going_merry.obj` + `assets/going_merry.mtl`) |
| Pipeline 3D completo (modelo → mundo → view → projeção → viewport) | `math3d.py` (matrizes 4×4 e matriz normal), `renderer.py` (vertex shader `u_projection * u_view * u_model` e `glViewport` adaptado ao tamanho real do framebuffer) |
| Transformações MVP | `renderer.py` (`ship_model_matrix` com translação + rotações X/Y/Z), `camera.py` (`view_matrix` e `projection_matrix`) |
| Câmera controlável (órbita) | `camera.py` (`OrbitCamera`: órbita esférica com limite de pitch, zoom, pan e presets) e `controls.py` (callbacks GLFW de mouse, scroll e teclado) |
| Carregamento de modelo 3D | `obj_loader.py` (`load_obj` e `load_mtl`: leitura de vértices, normais, materiais `Kd` e triangulação de polígonos) |
| Iluminação básica (ambiente + difusa) | `renderer.py` (fragment shader GLSL 330 core com luz ambiente hemisférica, termo difuso de Lambert e brilho especular sutil) |
| Teste de profundidade (depth buffer) | `main.py` (`DEPTH_BITS = 24`) e `renderer.py` (`GL_DEPTH_TEST`, `GL_LESS` e limpeza de `GL_DEPTH_BUFFER_BIT` a cada quadro) |
| Projeção perspectiva (FOV, near/far) | `math3d.py` (`perspective`) e `camera.py` (`fov` ajustável entre 20° e 90°, `near = 0.1`, `far = 100.0`) |

## Modelo no Blender

O arquivo `assets/going_merry.blend` contém o navio modelado em low-poly (casco de caravela, cabeça de carneiro com chifres na proa, convés, cabine da popa com janelas e timão, as três laranjeiras da Nami, mastro principal com vela enfunada e Jolly Roger dos Chapéus de Palha, mastro de mezena, canhões e âncora).

Se quiser regenerar o `.blend` e os arquivos `.obj`/`.mtl` a partir do script com o Blender instalado:

```bash
blender --background --python cena3D/blender/build_going_merry.py
```

## Testes

Na raiz do repositório, com o ambiente ativado:

```bash
python -m unittest discover -s cena3D/tests
```

Os testes cobrem as matrizes 3D (`math3d.py`), os limites e presets da câmera em órbita (`camera.py`) e o carregamento do `.obj`/`.mtl` e a presença do `.blend` (`obj_loader.py`).
