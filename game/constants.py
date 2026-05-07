"""Edge King-specific constants. Engine-level config lives in engine/settings.py."""
from __future__ import annotations

GRID_ROWS: int = 18
GRID_COLS: int = 15

# The original used `90 + 11*x + 11*y` for tile y but `81 + 11*x + 11*y` for
# the player. The 9-pixel gap centers the cube on top of the tile.
PLAYER_Y_OFFSET: int = -9

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# HUD positions (preserved from original layout in game_edge()).
HUD_TIMER_POS = (50, 10)
HUD_DEATHS_LABEL_POS = (300, 10)
HUD_DEATHS_VALUE_POS = (350, 50)
HUD_TILES_LABEL_POS = (680, 10)
HUD_TILES_VALUE_POS = (680, 50)
HUD_MUSIC_POS = (10, 550)
HUD_SECRET_MESSAGE_POS = (490, 500)

HUD_MUSIC_TEXT = "Música : Parar|P| - Próxima|L| - Anterior|K|"
HUD_DEATHS_LABEL_TEXT = "Mortes/Nível"
HUD_TILES_LABEL_TEXT = "Pisos"
SECRET_MESSAGE_TEXT = "Legal ver você por aqui!"
