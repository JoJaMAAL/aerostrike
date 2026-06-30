# AeroStrike Polish Design

Date: 2026-06-30

## Goal

Make AeroStrike stable, playable, and visibly more exciting in a Sky Force-inspired direction while keeping the existing Python/Pygame codebase. The first pass should give Jannik a working Ubuntu-friendly version with stronger graphics, richer sound, cleaner UI, and a repo state that can later be pushed back to GitHub.

## Current State

The project is a Python/Pygame vertical shooter with JSON-driven levels, enemies, upgrades, and weapons. It also includes a small local web launcher.

The current commit does not run because `game.core.game_app`, tests, the hangar, and pickup systems import `game.save`, but no `game/save` package exists. The renderer is almost entirely procedural Pygame drawing. That makes it easy to improve without introducing a new asset pipeline, but the visual impact needs better layering, glow, parallax, hit feedback, and HUD polish. Sound is also procedural and mono, so it can be upgraded without external audio files.

## Chosen Approach

Use a focused premium-polish pass rather than a full rewrite.

This keeps the existing Pygame stack, level JSONs, launcher, tests, and gameplay model. It avoids a risky engine change and keeps Ubuntu setup simple. Deeper progression redesign, new missions, or asset-heavy art can come after the game is stable and fun to test.

## Scope

In scope:

- Restore missing save/profile functionality so the game and tests run.
- Improve the gameplay presentation with layered backgrounds, glow effects, trails, explosions, pickup effects, boss warning cues, and screen feedback.
- Improve projectile and ship readability without requiring external image assets.
- Improve procedural sound with cleaner channels, punchier shots, explosions, pickups, shields, warnings, and music handling.
- Polish HUD and launcher enough that the project feels coherent.
- Add Ubuntu-friendly setup notes and ensure paths/process launching remain cross-platform.
- Preserve current controls, stages, JSON data format, and Pygame dependency.

Out of scope for this first pass:

- Rewriting the game in another engine.
- Adding large external commercial-style art or music packs.
- Redesigning the whole progression economy.
- Online services, accounts, or multiplayer.

## Technical Design

### Save And Profile

Add `game/save/profile_data.py` and `game/save/save_system.py`.

`ProfileData` owns the save dictionary, stars, upgrades, ships, technicians, consumables, stage progress, cards, and effective player stats. It must expose the methods already used by the game and tests:

- `purchase_upgrade`
- `upgrade_cost`
- `get_upgrade_level`
- `compute_effective_stats`
- `is_difficulty_unlocked`
- `record_stage_result`
- `get_stage_progress`

`SaveSystem` loads and saves `save/profile.json`, creates a default profile when missing, and tolerates malformed or outdated files by falling back to defaults.

### Visual Systems

Keep entity drawing procedural, but introduce reusable helpers instead of duplicating glow and panel details everywhere. The first pass should favor high-impact visual wins:

- Multi-layer parallax backgrounds per theme.
- Additive-feeling glow surfaces for engine trails, projectiles, pickups, shields, lasers, explosions, and boss cores.
- Better particles: sparks, smoke, shock rings, debris, streaks, and brief screen flashes.
- Stronger boss presence: entry warning, phase-change flash, heavier projectile patterns, clearer boss HP.
- Player readable silhouette with power-level-dependent weapons and thrusters.
- Enemy readable silhouettes by class, with more distinct ground versus air styling.

The visuals should remain performant at 480x800 and deterministic enough for headless tests.

### Audio Systems

Keep procedural audio, but upgrade it to feel less like simple tones:

- Initialize mixer with enough channels for simultaneous effects.
- Add separate sounds for shoot, missile, pickup, power-up, shield, player hit, enemy explosion, boss explosion, laser, and warning.
- Use envelopes, noise bursts, layered tones, and pitch variation.
- Avoid crashing on systems without audio devices by keeping the current silent fallback behavior.

### HUD And Launcher

The in-game HUD should become denser and cleaner:

- Score/stars, timer, HP, bombs, shield/laser states, and objectives should be compact and legible.
- Boss HP should feel like a boss bar, not a small utility bar.
- Remove bottom control text from active gameplay if it crowds the action; keep help in menus.

The launcher should be cleaned without making it a separate product:

- Remove duplicate JS functions.
- Keep local `/stages`, `/launch`, and selection saving.
- Keep CDN use acceptable for now, but document that the native game itself does not need browser assets.

### Compatibility

The game must run on Windows and Ubuntu with:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

On Windows, the equivalent `py -m venv .venv` or bundled Python workflow should also work. The launcher must use `sys.executable` and `subprocess.Popen` in a cross-platform way.

## Testing

Minimum verification before completion:

- `test_game.py` passes with dummy video/audio drivers.
- `test_gameplay_sim.py` passes with dummy video/audio drivers.
- A manual or scripted short render path confirms the gameplay scene can draw frames without exceptions.
- Launcher static tests are run when Node/Playwright dependencies are available; otherwise note the missing dependency.

## Risks

The main risk is trying to make procedural Pygame drawing look like high-end bitmap art. The mitigation is to focus on motion, glow, layering, contrast, and feedback rather than pretending to have full painted sprites.

The second risk is destabilizing gameplay while polishing visuals. The mitigation is to keep the first pass compatible with existing JSON data and tests, and only make small balancing changes where needed for feel.

## Success Criteria

- The repo runs again from a clean checkout after installing requirements.
- The first mission can be simulated headlessly without errors.
- Gameplay immediately looks more dynamic: richer background, brighter weapons, stronger explosions, clearer HUD, better boss presentation.
- Audio has more impact and remains safe on machines without an audio device.
- README explains Windows and Ubuntu setup clearly.
- The code remains understandable enough for Jannik and Grok to continue from another PC.
