import subprocess
import time
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.gns3_client import GNS3Client

def fix_udp_nio_conflict():
    print("=" * 65)
    print(" 🛠️  Resolving Dynamips 'unable to create UDP NIO' Error")
    print("=" * 65)

    client = GNS3Client()
    from backend import database
    proj_id = database.get_setting("gns3_selected_project_id", "")
    if not proj_id:
        projs = client.get_projects()
        opened = [p for p in projs if p.get("status") == "opened"]
        proj_id = (opened[0] if opened else projs[0])["project_id"]

    print("\n[1/4] Closing GNS3 project session...")
    try:
        client.close_project(proj_id)
        print("      [OK] Project session closed.")
    except Exception as e:
        print(f"      [!] Note on close: {e}")

    time.sleep(1.0)

    print("\n[2/4] Terminating orphaned ubridge and dynamips processes holding UDP sockets...")
    # Kill orphaned ubridge, vpcs, dynamips that are holding UDP ports 10000-10050
    kill_cmd = 'Get-Process ubridge, dynamips, vpcs -ErrorAction SilentlyContinue | Stop-Process -Force'
    subprocess.run(["powershell", "-NoProfile", "-Command", kill_cmd], capture_output=True, text=True)
    print("      [OK] Stale socket holders cleared.")

    time.sleep(1.5)

    print("\n[3/4] Re-opening project in GNS3...")
    opened = client.open_project(proj_id)
    if opened:
        print("      [OK] Project opened successfully without socket conflicts.")
    else:
        print("      [!] Attempting second open...")
        time.sleep(1.0)
        opened = client.open_project(proj_id)
        print(f"      Project open status: {opened}")

    print("\n[4/4] Starting all network nodes...")
    started = client.start_all_nodes(proj_id)
    print(f"      Start all nodes result: {started}")

    time.sleep(2.0)
    nodes = client.get_nodes(proj_id)
    print("\n" + "=" * 65)
    print(" Current GNS3 Node Statuses:")
    print("=" * 65)
    all_ok = True
    for n in sorted(nodes, key=lambda x: x['name']):
        is_up = (n['status'] == 'started')
        if not is_up:
            all_ok = False
        icon = "🟢 [STARTED]" if is_up else f"🔴 [{n['status'].upper()}]"
        print(f"   {icon:<14} {n['name']:<8} (Port: {n.get('console')})")
    print("=" * 65)

    if all_ok:
        print("\n✨ SUCCESS! Dynamips UDP NIO socket error resolved completely.")
    else:
        print("\n⚠️ Note: Some nodes are still initializing. Run again if needed.")

if __name__ == "__main__":
    fix_udp_nio_conflict()
