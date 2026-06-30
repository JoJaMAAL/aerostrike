#!/usr/bin/env python3
"""AeroStrike Web Launcher - Simple localhost JS website to start the game."""

import http.server
import json
import os
import socketserver
import subprocess
import sys
import webbrowser
from urllib.parse import urlparse

PORT = 8080
ROOT = os.path.dirname(os.path.abspath(__file__))
GAME_ROOT = os.path.dirname(ROOT)

class LauncherHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def do_GET(self):
        if self.path == '/':
            self.path = '/index.html'
        elif self.path == '/stages':
            # Dynamically serve available stages
            stages_dir = os.path.join(GAME_ROOT, "game", "data", "levels")
            stages = []
            try:
                for f in sorted(os.listdir(stages_dir)):
                    if f.endswith(".json"):
                        with open(os.path.join(stages_dir, f)) as fh:
                            data = json.load(fh)
                            stages.append({
                                "id": data["stage_id"],
                                "name": data.get("name", data["stage_id"]),
                                "theme": data.get("theme", "default")
                            })
            except Exception as e:
                stages = [{"id": "stage_01", "name": "Coastal Assault", "theme": "coast"}]
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(stages).encode())
            return
        elif self.path == '/last-selection':
            # Return last saved selection if exists
            last_file = os.path.join(ROOT, 'last_selection.json')
            try:
                if os.path.exists(last_file):
                    with open(last_file) as fh:
                        data = json.load(fh)
                        self.send_response(200)
                        self.send_header('Content-type', 'application/json')
                        self.end_headers()
                        self.wfile.write(json.dumps(data).encode())
                        return
            except:
                pass
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({}).encode())
            return
        return super().do_GET()

    def do_POST(self):
        if self.path == '/launch':
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data)
                stage = data.get('stage', 'stage_01')
                difficulty = data.get('difficulty', 'normal')

                print(f"[Launcher] Starting game: {stage} / {difficulty}")

                # Launch the game in a new process with args for direct start
                cmd = [sys.executable, os.path.join(GAME_ROOT, 'main.py'), 
                       '--stage', stage, '--difficulty', difficulty]
                
                # Use Popen so it doesn't block the server
                subprocess.Popen(cmd, cwd=GAME_ROOT)

                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'status': 'launched', 'stage': stage, 'difficulty': difficulty}).encode())
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': str(e)}).encode())
        elif self.path == '/save-last':
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data)
                last_file = os.path.join(ROOT, 'last_selection.json')
                with open(last_file, 'w') as fh:
                    json.dump(data, fh, indent=2)
                print(f"[Launcher] Saved last selection: {data}")
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'status': 'saved'}).encode())
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': str(e)}).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def end_headers(self):
        # CORS for local dev if needed
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()

def run_server():
    with socketserver.TCPServer(("", PORT), LauncherHandler) as httpd:
        print(f"\n🚀 AeroStrike Launcher running at http://localhost:{PORT}")
        print("Open the URL in your browser for a nice starting screen.")
        print("Click a stage + difficulty then 'Launch Mission' to start the game directly.\n")
        
        # Auto open browser
        try:
            webbrowser.open(f"http://localhost:{PORT}")
        except:
            pass
            
        httpd.serve_forever()

if __name__ == "__main__":
    run_server()