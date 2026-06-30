#!/usr/bin/env python3
"""Quick launcher for the AeroStrike web starting site.

Run: python run_launcher.py
Then a beautiful JS website will open on localhost.
Choose stage + difficulty and click Launch to start the native game directly.
"""

import os
import sys
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
LAUNCHER_DIR = os.path.join(ROOT, "launcher")

if __name__ == "__main__":
    print("Starting AeroStrike Web Launcher...")
    print("Open http://localhost:8080 in your browser if it doesn't auto-open.")
    
    server_script = os.path.join(LAUNCHER_DIR, "server.py")
    
    # Run the server
    try:
        subprocess.run([sys.executable, server_script], cwd=LAUNCHER_DIR)
    except KeyboardInterrupt:
        print("\nLauncher stopped.")
    except Exception as e:
        print(f"Error: {e}")