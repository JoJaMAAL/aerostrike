#!/usr/bin/env python3
"""AeroStrike entry point."""

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
LOCAL_PIP = os.path.join(ROOT, ".local-pip")
if LOCAL_PIP not in sys.path:
    sys.path.insert(0, LOCAL_PIP)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def main() -> None:
    parser = argparse.ArgumentParser(description="AeroStrike")
    parser.add_argument("--stage", help="Stage ID e.g. stage_01")
    parser.add_argument("--difficulty", default="normal", choices=["normal", "hard", "insane"])
    args = parser.parse_args()

    from game.core.game_app import GameApp

    app = GameApp()
    if args.stage:
        app.set_mission(args.stage, args.difficulty)
    app.run()


if __name__ == "__main__":
    main()