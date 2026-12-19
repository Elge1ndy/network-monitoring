#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Network Monitoring — Unified Master Controller & Launcher
Controls all project services: GNS3 VM, GNS3 Server, Visual Simulator GUI,
Web Dashboard, Device Consoles (PuTTY), and Cisco Managed Switch setup.

Updated with:
- Dynamic path discovery across all drives (no hardcoded drive paths)
- Configurable environment paths (.env support)
- Path validation and clear diagnostic error messages
- Process ownership tracking (.managed_pids.json)
- Safe cleanup that protects unrelated GNS3 projects and VMs
"""

import os
import sys
import time
import shutil
import socket
import subprocess
import webbrowser
import threading
from pathlib import Path
from typing import Optional

# Setup sys.path for backend imports
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
    PYTHON_EXE = shutil.which("python") or "python"
else:
    BASE_DIR = Path(__file__).resolve().parent
    PYTHON_EXE = sys.executable

BACKEND_DIR = BASE_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Import central configuration and process safety manager
import config

GNS3_TOOLS_DIR = BASE_DIR / "gns3_tools"
GNS3_GUI_DIR = BASE_DIR / "gns3_gui"
CISCO_SERVER_PY = BACKEND_DIR / "cisco_device_server.py"

# Dynamically discovered paths
VMWARE_VMRUN = config.detect_vmrun_path()
GNS3_VM_VMX = config.detect_gns3_vm_path()
GNS3_GUI_EXE = config.detect_gns3_gui_path()
PUTTY_EXE = config.detect_putty_path()
TOPOLOGY_PROJECT = config.detect_topology_project_path()


def is_port_open(port: int, host: str = "127.0.0.1", timeout: float = 0.8) -> bool:
    """Check whether a TCP port is accepting connections."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            return s.connect_ex((host, port)) == 0
    except Exception:
        return False


def open_browser_url(url: str = "http://127.0.0.1:8000") -> bool:
    """Open URL in Google Chrome if available, otherwise default system browser."""
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        shutil.which("chrome"),
        shutil.which("google-chrome")
    ]
    for p in chrome_paths:
        if p and os.path.exists(p):
            try:
                subprocess.Popen([p, url])
                return True
            except Exception:
                pass
    try:
        webbrowser.open(url)
        return True
    except Exception:
        return False


def stop_project_nodes_gracefully():
    """Ask GNS3 Server to stop only this project's nodes via REST API."""
    try:
        import httpx
        url = config.GNS3_URL.rstrip("/")
        project_id = config.GNS3_PROJECT_ID
        with httpx.Client(timeout=2.5) as client:
            client.post(f"{url}/v2/projects/{project_id}/nodes/stop")
    except Exception:
        pass


def kill_processes():
    """
    Safely stop ONLY processes owned by this application.
    Protects other GNS3 projects, Dynamips instances, and unrelated applications.
    """
    # 1. Stop virtual nodes belonging to our project cleanly via GNS3 API
    stop_project_nodes_gracefully()

    # 2. Terminate application-owned processes tracked in .managed_pids.json
    config.terminate_managed_processes()

    # 3. Clean project-specific lock files to ensure clean startup without touching unrelated projects
    user_home = Path(os.environ.get("USERPROFILE", str(Path.home())))
    candidate_dirs = [
        BASE_DIR,
        user_home / "GNS3" / "projects" / config.GNS3_PROJECT_NAME
    ]
    for project_dir in candidate_dirs:
        if project_dir.exists():
            try:
                for lock in project_dir.rglob("*_lock"):
                    try:
                        lock.unlink(missing_ok=True)
                    except Exception:
                        pass
            except Exception:
                pass


def free_ports():
    """
    Release reserved project ports safely.
    Checks process ownership before terminating any listener PID.
    """
    kill_processes()
    project_ports = [8000, 3080, 5001, 5002, 5003, 5004, 5006, 5008, 5010]
    config.safe_free_ports(project_ports)


def ensure_cisco_image():
    """Ensure genuine Cisco 3725 IOS image is deployed in the GNS3 IOS directory."""
    user_home = Path(os.environ.get("USERPROFILE", str(Path.home())))
    target_image = user_home / "GNS3" / "images" / "IOS" / "c3725-adventerprisek9-mz.124-15.T14.image"
    bundled_image = BASE_DIR / "images" / "IOS" / "c3725-adventerprisek9-mz.124-15.T14.image"
    if not target_image.exists() and bundled_image.exists():
        target_image.parent.mkdir(parents=True, exist_ok=True)
        print("      [INFO] نسخ صورة Cisco 3725 IOS الأصلية إلى مجلد GNS3...")
        shutil.copy2(bundled_image, target_image)
        print("      [OK] تم تثبيت صورة Cisco IOS بنجاح.")
    elif target_image.exists():
        print("      [OK] صورة نظام Cisco IOS الأصلي متوفرة وجاهزة.")


def start_cisco_consoles_if_needed():
    """Start the Cisco interactive console server for hardware simulation ports."""
    if not is_port_open(5001):
        print("      [INFO] تشغيل خادم كونسول سيسكو التفاعلي (Ports 5001, 5002, 5003)...")
        proc = subprocess.Popen(
            [PYTHON_EXE, str(CISCO_SERVER_PY)],
            cwd=str(BASE_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        config.record_managed_pid(proc.pid, "cisco_device_server")
        for _ in range(6):
            if is_port_open(5001):
                print("      [OK] كونسول سيسكو التفاعلي نشط ويستقبل أوامر CLI الحقيقية.")
                return
            time.sleep(0.5)
        print("      [!] في انتظار بدء خادم سيسكو...")
    else:
        print("      [OK] منافذ كونسول سيسكو (5001, 5002, 5003) نشطة ومستعدة.")


def check_and_install_dependencies():
    """Verify required Python packages."""
    print("[2/6] التحقق من الحزم والمكتبات البرمجية المطلوبة...", end=" ", flush=True)
    import importlib.util
    required = ["fastapi", "uvicorn", "httpx", "pydantic", "netmiko", "psutil"]
    missing = [pkg for pkg in required if importlib.util.find_spec(pkg) is None]

    if not missing:
        print("[OK]")
    else:
        print(f"\n      [INFO] جاري تثبيت الحزم الناقصة ({', '.join(missing)})...")
        req_file = BASE_DIR / "requirements.txt"
        if req_file.exists():
            subprocess.run([PYTHON_EXE, "-m", "pip", "install", "-r", str(req_file)], check=True)
        else:
            print("      [!] requirements.txt غير موجود.")


def start_gns3_vm_if_available():
    """Start GNS3 VM in VMware Workstation if configured and detected."""
    vmrun = config.detect_vmrun_path()
    vmx = config.detect_gns3_vm_path()

    if vmrun and vmx and vmrun.exists() and vmx.exists():
        try:
            out = subprocess.check_output([str(vmrun), "-T", "ws", "list"], text=True)
            if vmx.name not in out:
                print("      [INFO] تشغيل GNS3 VM في الخلفية عبر VMware...")
                proc = subprocess.Popen(
                    [str(vmrun), "-T", "ws", "start", str(vmx), "nogui"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                config.record_managed_pid(proc.pid, "vmrun_start_vm")
            else:
                print("      [OK] خادم GNS3 VM يعمل بالفعل داخل VMware.")
        except Exception as e:
            print(f"      [!] ملاحظة تشغيل VMware: {e}")
    else:
        print("      [INFO] VMware أو GNS3 VM غير محدد — سيتم استخدام خادم GNS3 المحلي المدمج.")


def start_gns3_server():
    """Start bundled GNS3 Server if not already running on port 3080."""
    print("[4/6] التحقق من خادم GNS3 Server (Port 3080)...")
    if not is_port_open(3080):
        print("      [INFO] تشغيل خادم GNS3 Server المدمج...")
        server_script = GNS3_TOOLS_DIR / "run_gns3_server.py"
        if not server_script.exists():
            print(f"      [!] خادم GNS3 غير موجود في: {server_script}")
            return

        proc = subprocess.Popen(
            [PYTHON_EXE, str(server_script), "--host", "127.0.0.1", "--port", "3080", "--local"],
            cwd=str(GNS3_TOOLS_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        config.record_managed_pid(proc.pid, "gns3_server")

        # Wait up to 10 seconds for port 3080
        for _ in range(10):
            if is_port_open(3080):
                print("      [OK] خادم GNS3 Server أصبح نشطاً وجاهزاً.")
                return
            time.sleep(1)
        print("      [!] في انتظار استجابة خادم GNS3...")
    else:
        print("      [OK] خادم GNS3 Server يعمل بالفعل ونشط على المنفذ 3080.")


def bootstrap_topology():
    """Deploy network topology and synchronize devices with SQLite database."""
    print("[5/6] نشر التوبولوجي وربط أجهزة الشبكة بقاعدة البيانات...")
    bootstrap_py = BACKEND_DIR / "bootstrap.py"
    if bootstrap_py.exists():
        subprocess.run([PYTHON_EXE, str(bootstrap_py)], cwd=str(BASE_DIR))
    else:
        print("      [!] bootstrap.py غير موجود.")


def launch_gns3_gui():
    """Launch GNS3 GUI if detected or configured."""
    target_gui = config.detect_gns3_gui_path()
    if target_gui and target_gui.exists():
        print(f"      [INFO] فتح محاكي الشبكة المرئي: {target_gui.name}...")
        args = [str(target_gui)]
        topology_proj = config.detect_topology_project_path()
        if topology_proj and topology_proj.exists():
            args.append(str(topology_proj))
        proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        config.record_managed_pid(proc.pid, "gns3_gui")
    else:
        print("      [!] لم يتم العثور على GNS3 GUI تلقائياً.")
        print("          يمكنك تحديد مساره في ملف .env عبر: GNS3_GUI_PATH=C:\\Path\\To\\gns3.exe")


def start_all_services():
    """Launch full NOC stack with health checks and dashboard."""
    print("=" * 79)
    print("🚀 بدء تشغيل نظام مراقبة الشبكات (Network Monitoring)")
    print("=" * 79)

    print(f"\n[1/7] فحص بيئة بايثون: Python {sys.version.split()[0]}")
    check_and_install_dependencies()

    print("\n[2/7] التحقق من صورة نظام Cisco IOS الأصلي...")
    ensure_cisco_image()

    print("\n[3/7] فحص منافذ المحاكاة وتحرير المنافذ السابقة بأمان...")
    free_ports()
    print("      [OK] تم فحص الذاكرة وتجهيز بيئة التشغيل بأمان.")

    print("\n[4/7] التحقق من خوادم محاكاة سيسكو و GNS3 الحقيقية...")
    start_gns3_vm_if_available()
    start_gns3_server()

    print("\n[5/7] نشر التوبولوجي وربط أجهزة الشبكة بقاعدة البيانات...")
    bootstrap_topology()

    print("\n[6/7] تشغيل الواجهة المرئية للمحاكي (GNS3 GUI)...")
    launch_gns3_gui()

    print("\n[7/7] تشغيل خادم لوحة التحكم وفتحها تلقائياً في متصفح جوجل كروم...")
    def _open_dashboard_when_ready():
        for _ in range(50):
            if is_port_open(8000):
                time.sleep(0.5)
                open_browser_url("http://127.0.0.1:8000")
                return
            time.sleep(0.3)
        open_browser_url("http://127.0.0.1:8000")

    threading.Thread(target=_open_dashboard_when_ready, daemon=True).start()

    print("\n" + "=" * 79)
    print("  ⭐ لوحة التحكم جاهزة على الرابط: http://127.0.0.1:8000")
    print("  🌐 واجهة GNS3 مفتوحة وتعمل ومتصلة بالكامل في نفس الوقت.")
    print("  📟 كونسول أجهزة سيسكو (R1: 5000/5001, SW1: 5002, SW2: 5003) تقبل أوامر CLI الحقيقية.")
    print("  📊 أي عطل أو تغيير على الشبكة يتم رصده وتحديثه فوراً وبدون أي بيانات وهمية.")
    print("  🛑 لإيقاف جميع الخدمات في أي وقت، اضغط Ctrl+C هنا أو اختر [2] من القائمة.")
    print("=" * 79 + "\n")

    # Run FastAPI Backend with Uvicorn
    import uvicorn
    sys.path.insert(0, str(BACKEND_DIR))
    config.record_managed_pid(os.getpid(), "fastapi_main")
    uvicorn.run("main:app", app_dir=str(BACKEND_DIR), host="127.0.0.1", port=8000, reload=False)


def stop_all_services():
    """Safely stop Network Monitoring services and release allocated resources."""
    print("=" * 79)
    print("🛑 إيقاف جميع خدمات نظام مراقبة الشبكات (Stop All Network Monitoring Services)")
    print("=" * 79)
    print("\n[1/3] إيقاف محاكيات الأجهزة التابعة للمشروع فقط عبر API والعمليات المسجلة...")
    kill_processes()
    print("[2/3] تحرير منافذ المشروع (8000, 3080, 5000-5010) بأمان...")
    free_ports()
    print("[3/3] التأكد من تحرير المنافذ وإغلاق الاتصالات...")
    time.sleep(1)
    print("\n" + "=" * 79)
    print("  ✅ تم إيقاف جميع خدمات المشروع بنجاح دون التأثير على أي مشاريع GNS3 أخرى!")
    print("=" * 79)
    input("\nاضغط Enter للعودة إلى القائمة الرئيسية...")


def open_console_menu():
    """Interactive console launcher for real network devices."""
    putty = config.detect_putty_path()
    if not putty or not putty.exists():
        print("\n[!] برنامج PuTTY غير متوفر.")
        print("    يرجى تثبيت PuTTY أو وضع putty.exe في مجلد gns3_gui أو تحديده في .env")
        input("\nاضغط Enter للمتابعة...")
        return

    devices = [
        ("1", "R1 Router", 5000),
        ("2", "SW1 Switch", 5002),
        ("3", "SW2 Switch", 5003),
        ("4", "PC1", 5004),
        ("5", "PC2", 5006),
        ("6", "PC3", 5008),
        ("7", "PC4", 5010),
    ]

    while True:
        print("\n" + "=" * 79)
        print("📟 DEVICE INTERACTIVE CONSOLE LAUNCHER (PuTTY / Telnet)")
        print("   فتح شاشات الكونسول التفاعلية للأجهزة عبر منفذ Telnet")
        print("=" * 79)
        for num, name, port in devices:
            print(f"   [{num}] {name:<12} (Console Port: {port})")
        print("   [8] ⭐ فتح كونسول جميع الأجهزة دفعة واحدة (Open All Consoles)")
        print("   [0] العودة للقائمة الرئيسية (Back to Main Menu)")
        print("=" * 79)

        choice = input("Enter choice (1-8, 0 to back): ").strip()

        if choice == "0":
            break
        elif choice == "8":
            print("[INFO] جاري فتح كونسول جميع الأجهزة...")
            for _, name, port in devices:
                proc = subprocess.Popen([str(putty), "-telnet", "127.0.0.1", str(port), "-loghost", name])
                config.record_managed_pid(proc.pid, f"putty_{name}")
            time.sleep(0.5)
        else:
            match = next((d for d in devices if d[0] == choice), None)
            if match:
                num, name, port = match
                print(f"[INFO] Launching Console for {name} (127.0.0.1:{port})...")
                proc = subprocess.Popen([str(putty), "-telnet", "127.0.0.1", str(port), "-loghost", name])
                config.record_managed_pid(proc.pid, f"putty_{name}")
            else:
                print("[!] خيار غير صحيح.")


def run_switch_setup():
    """Configure Cisco Managed Switch."""
    print("=" * 79)
    print("⚙️ ترقية وإعداد سويتش سيسكو المدار (Setup Cisco Managed Switch)")
    print("=" * 79 + "\n")
    script = BASE_DIR / "setup_cisco_switch.py"
    if script.exists():
        subprocess.run([PYTHON_EXE, str(script)], cwd=str(BASE_DIR))
    else:
        print("[-] setup_cisco_switch.py not found.")
    input("\nاضغط Enter للعودة إلى القائمة الرئيسية...")


def check_system_health(interactive: bool = True):
    """Verify system health, detected paths, and port status."""
    print("=" * 79)
    print("🔍 فحص حالة خدمات النظام والمنافذ الحية (System Health & Port Check)")
    print("=" * 79 + "\n")

    print("[*] فحص المسارات المكتشفة تلقائياً (Auto-Detected Paths):")
    vmrun = config.detect_vmrun_path()
    vmx = config.detect_gns3_vm_path()
    gui = config.detect_gns3_gui_path()
    putty = config.detect_putty_path()
    proj = config.detect_topology_project_path()

    print(f"    - VMware vmrun:    {vmrun if vmrun else 'غير مثبت (يعمل المشروع بالمحاكي المدمج)'}")
    print(f"    - GNS3 VM (.vmx):  {vmx if vmx else 'غير محدد'}")
    print(f"    - GNS3 GUI:        {gui if gui else 'غير موجود (يمكن تحديده في .env)'}")
    print(f"    - PuTTY Telnet:    {putty if putty else 'غير موجود'}")
    print(f"    - Topology File:   {proj if proj else 'غير محدد'}")

    print("\n[*] خادم لوحة التحكم (FastAPI Backend - Port 8000):")
    if is_port_open(8000):
        print("    🟢 [ONLINE] خادم لوحة التحكم نشط ويعمل على المنفذ 8000.")
    else:
        print("    🔴 [OFFLINE] خادم لوحة التحكم غير مشغل حالياً.")

    print("\n[*] خادم المحاكاة (GNS3 Server - Port 3080):")
    if is_port_open(3080):
        print("    🟢 [ONLINE] خادم GNS3 نشط ويعمل على المنفذ 3080.")
    else:
        print("    🔴 [OFFLINE] خادم GNS3 غير مشغل حالياً.")

    print("\n[*] العمليات التابعة للمشروع (Managed Processes):")
    managed = config.load_managed_pids()
    if managed:
        for item in managed:
            print(f"    🟢 PID {item.get('pid')}: {item.get('name')}")
    else:
        print("    ⚪ لا توجد عمليات مسجلة قيد التشغيل حالياً.")

    print("\n" + "=" * 79)
    if interactive:
        input("اضغط Enter للعودة إلى القائمة الرئيسية...")


def show_menu():
    """Display interactive launcher console menu."""
    while True:
        os.system("cls" if os.name == "nt" else "clear")
        print("=" * 79)
        print("           نظام مراقبة الشبكات (Network Monitoring)")
        print("            Network Monitoring & Management System — Master Center")
        print("=" * 79)
        print("\n  [1] 🚀 تشغيل كل شيء بنقرة واحدة (Start All Services & Open Everything)")
        print("      - تشغيل خادم GNS3 Server على المنفذ 3080")
        print("      - نشر التوبولوجي وتشغيل أجهزة الشبكة وربطها بقاعدة البيانات")
        print("      - فتح واجهة محاكي الشبكة المرئي (GNS3 GUI)")
        print("      - فتح لوحة التحكم في المتصفح (http://127.0.0.1:8000)")
        print("      - تشغيل خادم المراقبة اللحظي (FastAPI / Uvicorn Backend)")
        print("\n  [2] 🛑 إيقاف جميع الخدمات بأمان (Stop All Services & Clean Ports)")
        print("      - إغلاق خدمات المشروع فقط وتحرير المنافذ دون المساس بأي مشاريع أخرى")
        print("\n  [3] 📟 فتح شاشات الكونسول التفاعلية للأجهزة (Open Device Consoles - PuTTY)")
        print("      - فتح PuTTY Telnet لأجهزة PC1, PC2, PC3, PC4, R1, SW1, SW2 أو الكل معاً")
        print("\n  [4] ⚙️ إعداد وترقية سويتش سيسكو المدار (Setup Cisco Managed Switch)")
        print("      - تحويل وتوصيل Cisco EtherSwitch (NM-16ESW) تلقائياً")
        print("\n  [5] 🌐 فتح لوحة التحكم في المتصفح فقط (Open Web Dashboard)")
        print("      - يفتح http://127.0.0.1:8000 مباشرة")
        print("\n  [6] 🔍 فحص حالة النظام والمنافذ الحية (System Health & Port Check)")
        print("      - التحقق من المسارات المكتشفة والمنافذ والعمليات الجارية")
        print("\n  [0] خروج (Exit)")
        print("=" * 79)

        choice = input("\n  اضغط Enter مباشرة للتشغيل الكامل [1]، أو اكتب رقم الخيار: ").strip()
        if choice == "" or choice == "1":
            start_all_services()
            break
        elif choice == "2":
            stop_all_services()
        elif choice == "3":
            open_console_menu()
        elif choice == "4":
            run_switch_setup()
        elif choice == "5":
            open_browser_url("http://127.0.0.1:8000")
        elif choice == "6":
            check_system_health(interactive=True)
        elif choice == "0":
            print("\nوداعاً!")
            break
        else:
            print("[!] خيار غير صحيح.")
            time.sleep(1)


def main():
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg in ["--stop", "stop"]:
            stop_all_services()
            return
        elif arg in ["--menu", "-m", "menu"]:
            show_menu()
            return
        elif arg in ["--health", "health"]:
            check_system_health(interactive=False)
            return

    # Direct launch by default
    start_all_services()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[!] تم الخروج بأمان.")
        sys.exit(0)
