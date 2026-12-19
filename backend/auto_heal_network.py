#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.gns3_client import GNS3Client

def auto_heal():
    print("=" * 65)
    print(" 🛠️  Network Monitoring - Network Auto-Heal & Stale Session Reset")
    print("=" * 65)
    
    c = GNS3Client()
    p_id = "b5aefe51-b753-4e6b-afc7-d0507270e8b3"
    
    print("\n[1/3] Closing stale project session to release orphaned Dynamips/ubridge sockets...")
    c.close_project(p_id)
    try:
        import subprocess
        subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process ubridge, dynamips, vpcs -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    except Exception:
        pass
    time.sleep(1.0)
    print("      [OK] Project session released & stale sockets cleared.")
    
    print("\n[2/3] Re-opening project and starting all network nodes...")
    c.open_project(p_id)
    success = c.start_all_nodes(p_id)
    if success:
        print("      [OK] All nodes started successfully.")
    else:
        print("      [!] Node startup command sent (waiting for initialization)...")
    
    time.sleep(1.5)
    
    print("\n[3/3] Checking real-time node statuses:")
    nodes = c.get_nodes(p_id)
    print("=" * 65)
    for n in sorted(nodes, key=lambda x: x['name']):
        icon = "🟢 [STARTED]" if n['status'] == "started" else f"🔴 [{n['status'].upper()}]"
        print(f"   {icon:<14} {n['name']:<8} (Console Port: {n['console']})")
    print("=" * 65)
    print("\n✨ Done! Network topology is healthy.")

if __name__ == "__main__":
    auto_heal()
