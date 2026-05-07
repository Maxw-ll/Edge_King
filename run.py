"""Edge King entry point."""
from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def main() -> None:
    from engine.app import Game
    from game.scenes.menu_scene import MenuScene

    game = Game()
    game.push(MenuScene())
    game.run()


if __name__ == "__main__":
    main()
