# Edge King

Jogo de quebra-cabeça isométrico em pygame: você controla um cubo vermelho e
precisa chegar à plataforma vermelha derrubando todos os pisos antes — sem cair
no vazio. Inspirado em *On The Edge*.

Versão original criada no primeiro semestre de Ciência da Computação na
Universidade Federal do Maranhão. Esta versão é uma reescrita sobre uma engine
mínima em pygame para facilitar a adição de novos níveis e novas mecânicas.

## Como rodar

```bash
python run.py
```

(Use o `venv` deste repositório, que já tem o pygame instalado.)

Para rodar os testes:

```bash
venv/bin/pytest
```

## Arquitetura

O código está dividido em três camadas:

```text
engine/  → engine reusável em pygame (não conhece nada do Edge King)
game/    → regras específicas do Edge King (tiles, mecânicas, cenas)
levels/  → dados de nível em JSON (1 arquivo por fase + manifesto)
assets/  → sprites, efeitos sonoros e músicas
```

### `engine/`

- `app.py` – classe `Game` com janela, clock e SceneManager
- `scene.py` – `Scene` base + `SceneManager` (push/pop/replace)
- `input.py` – mapeamento de ação→tecla (`MOVE_UP`, `MUSIC_NEXT`, …)
- `assets.py` – carregamento cacheado de imagens, sons e fontes
- `audio.py` – playlist + SFX, regras de volume por faixa em um único lugar
- `camera.py` – `IsometricProjection`: as constantes `405/22/11/90` vivem aqui e em nenhum outro lugar
- `events.py` – pub/sub leve usado pelas mecânicas
- `settings.py` – tamanho da janela, FPS, raiz dos assets, bindings padrão

### `game/`

- `tiles.py` – classe base `Tile` + `TILE_STACKS` (uma entrada por código de tile)
- `player.py` – `Player`, posição em grid projetada via `IsometricProjection`
- `level.py` – `Level` + `LevelLoader` (lê os JSONs e valida)
- `mechanics.py` – handlers pequenos: movimento, destruição, teleporte, gol, morte
- `hud.py` – cronômetro, mortes, pisos, linha de música
- `easter_egg.py` – gatilho do nível secreto
- `scenes/menu_scene.py`, `gameplay_scene.py`, `credits_scene.py`

## Adicionando uma fase nova

Crie `levels/31_minha_fase.json` no mesmo formato:

```json
{
  "name": "Minha fase",
  "music": "Space.mp3",
  "par_seconds": 30,
  "tutorial": "",
  "grid": [
    "000000000000000",
    "...",
    "005000000000000"
  ]
}
```

Códigos de tile: `0` vazio, `1` branco (destruir), `2` preto sobre branco
(destruir duas vezes), `3` azul (teleporte), `4` vermelho (objetivo), `5` spawn.

Adicione o nome do arquivo a `levels/_manifest.json`. O loader valida na hora:
exatamente 1 spawn, ≥1 objetivo, número par de teleportadores, dimensões 18×15.

## Adicionando um novo tile

Edite `game/tiles.py` e adicione uma `TileSpec` ao `TILE_STACKS` com as flags
necessárias (`destructible`, `is_goal`, `is_teleporter`, `kills_player`,
`counts_for_progress`). As mecânicas existentes leem essas flags — não precisam
saber do tipo concreto.

Exemplo: tile de espinho que mata o jogador

```python
SPIKE = TileSpec(code="6", sprite="spike_floor.png", name="spike",
                 kills_player=True)
TILE_STACKS["6"] = (SPIKE,)
```

Coloque `assets/sprites/spike_floor.png` e use `"6"` em qualquer fase.

## Adicionando uma nova mecânica

Crie um handler em `game/mechanics.py` que se inscreva em eventos relevantes
(`player_moved`, `tile_destroyed`, `level_loaded` …) via `EventBus`. As cenas
não precisam mudar.

## Easter egg

Preservado da versão original: morrer 7 vezes na fase 11 com a faixa
`Sentimental.wav` tocando carrega o nível secreto e mostra
*"Legal ver você por aqui!"*. Implementado em `game/easter_egg.py`.

## Créditos

By Max — 14/07/2022. Reescrita em 2026.
