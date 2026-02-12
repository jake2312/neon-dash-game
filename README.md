# Neon Dash: Slide & Surge

## Controls
- `SPACE` / `W` / `UP`: Jump
- `S` / `DOWN` (hold): Slide
- `ESC`: Pause / Resume
- `F3`: Toggle debug overlay (FPS, speed, spawn interval, active powerups)

## Powerups
- `Shield`: Blocks one obstacle hit, then breaks.
- `Slow Time`: Temporarily reduces world scroll speed.
- `Score Multiplier x2`: Temporarily doubles score gains.
- `Magnet`: Pulls nearby energy orbs toward the player.

## About The Tech
This project uses **pygame-ce** (the community edition of pygame), which is actively maintained and keeps familiar pygame-style APIs (`init`, display setup, event loop, etc.).

## Install & Run
```bash
python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
```

macOS/Linux:
```bash
source .venv/bin/activate
```

```bash
pip install pygame-ce
python main.py
```

## Features
- Endless obstacle runner with jump + hold-to-slide controls
- Three obstacle types with fair spawn logic
- Powerups and collectible energy orbs
- Score = distance + pickups + combo streak bonuses
- Main Menu, How To Play, Playing, Paused, Game Over states
- Local high score persistence in `data/save.json`
- Debug overlay + accessibility toggle (reduced shake and motion)
- Shape-based visuals (no external assets required)

## Project Structure
```text
neon-dash/
  main.py
  src/
    __init__.py
    game.py
    settings.py
    player.py
    obstacles.py
    powerups.py
    ui.py
    particles.py
    utils.py
  data/
    save.json
  README.md
```
