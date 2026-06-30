# AeroStrike

A fast-paced vertical scrolling shooter built in Python with Pygame.

Fly your ship through themed levels, fight waves of differentiated enemy ships, battle powerful mid-bosses and epic final bosses, collect power-ups, and survive intense action.

**Designed by Jannik and Grok**

## Features

- **7 Unique Themed Levels**
  - Coastal Assault
  - Urban Siege
  - Deep Space
  - Aqua Planet
  - Asteroid Fields
  - Sun Orbit
  - Gun Field

- **Varied Enemy Fleet**
  - Scout, Fighter, Bomber, Turret, Kamikaze
  - Interceptor, Destroyer, Assault
  - Each with distinct visuals, behaviors, and colors

- **Challenging Bosses**
  - Mid-boss in every level
  - Unique final end bosses with custom ship designs and multiple attack phases
  - Aggressive AI with support waves

- **Power-ups & Upgrades**
  - Weapon upgrades, power cores
  - Side shield drones that fly with you
  - Personal shields, lasers, bombs
  - Collect stars and rescue survivors

- **Polish**
  - Dynamic particle effects and explosions
  - Themed backgrounds with moving lights
  - Unique background music per level
  - Power level visual progression (bullet colors change from blue → green → red → gold)

- **Modern Launcher**
  - Beautiful JavaScript web interface (localhost)
  - Stage selection, difficulty (Normal/Hard/Insane)
  - Direct launch into gameplay
  - Save last selection to file

## How to Play

### Recommended: Use the Web Launcher (Best Experience)

```bash
python3 run_launcher.py
```

This starts a local server and opens a nice game-like website at `http://localhost:8080`.

From the website you can:
- Choose any stage
- Select difficulty
- Check "Save selection to file" to remember your choice
- Click **LAUNCH MISSION** — the game starts directly with your selection

The launcher page stays open so you can easily return and launch new runs.

### Run Directly

```bash
# Basic
python3 main.py

# Direct to a stage
python3 main.py --stage stage_03 --difficulty hard
```

### Controls

- **Arrow Keys / WASD**: Move
- **SPACE**: Shoot
- **B**: Bomb
- **L**: Laser (if equipped)
- **H**: Shield (if equipped)
- **ESC**: Pause

## Requirements

- Python 3.8+
- Pygame (`pip install -r requirements.txt`)

### Ubuntu Setup

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

### Windows Setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

The native game does not require browser CDNs. The optional web launcher uses CDN-hosted fonts/icons for its page styling.

## Project Structure

- `game/` — Core game (entities, systems, levels, etc.)
- `launcher/` — Web-based starting site (HTML/JS + Python server)
- `run_launcher.py` — One-command way to launch the website
- `main.py` — Game entry point (supports direct stage launch)

## Development Notes

All levels are defined in `game/data/levels/`.  
Enemy definitions in `game/data/enemies.json`.  
Weapon and upgrade data are JSON-driven for easy modding.

The game supports both mouse and keyboard controls.

---

**Designed by Jannik and Grok**
