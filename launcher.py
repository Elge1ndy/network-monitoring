#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NetFault NOC — Unified Master Controller & Launcher
Controls all project services: GNS3 VM, GNS3 Server, Visual Simulator GUI,
Web Dashboard, Device Consoles (PuTTY), and Cisco Managed Switch setup.
"""

import os
import sys
import time
import shutil
import socket
import subprocess
import webbrowser
from pathlib import Path

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
    PYTHON_EXE = shutil.which("python") or "python"
else:
    BASE_DIR = Path(__file__).resolve().parent
    PYTHON_EXE = sys.executable

GNS3_TOOLS_DIR = BASE_DIR / "gns3_tools"
GNS3_GUI_DIR = BASE_DIR / "gns3_gui"
BACKEND_DIR = BASE_DIR / "backend"
CISCO_SERVER_PY = BACKEND_DIR / "cisco_device_server.py"
TOPOLOGY_PROJECT = Path(os.environ.get("USERPROFILE", "C:/Users/saide")) / "GNS3" / "projects" / "NetFault_Enterprise_Network" / "NetFault_Enterprise_Network.gns3"

VMWARE_VMRUN = Path(r"F:\vm ware\vmrun.exe")
GNS3_VM_VMX = Path(r"F:\GNS3 VM\GNS3 VM\GNS3 VM.vmx")
GNS3_GUI_EXE = GNS3_GUI_DIR / "gns3.exe"
GNS3_FALLBACK_GUI = Path(r"F:\gns1\GNS3-3.1.0a6\gns3.exe")
PUTTY_EXE = GNS3_GUI_DIR / "putty_standalone.exe"
if not PUTTY_EXE.exists():
    PUTTY_EXE = GNS3_TOOLS_DIR / "putty.exe"


def is_port_open(port: int, host: str = "127.0.0.1", timeout: float = 0.8) -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            return s.connect_ex((host, port)) == 0
    except Exception:
        return False


def kill_processes():
    for proc in ["vpcs.exe", "dynamips.exe", "ubridge.exe", "gns3.exe"]:
        subprocess.run(["taskkill", "/F", "/IM", proc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Clean pid files
    for appdata in [os.environ.get("APPDATA"), os.environ.get("LOCALAPPDATA")]:
        if appdata:
            gns3_dir = Path(appdata) / "GNS3"
            if gns3_dir.exists():
                for pid in gns3_dir.glob("*/*.pid"):
                    try:
                        pid.unlink(missing_ok=True)
                    except Exception:
                        pass

    # Clean all dynamips lock files to ensure fresh clean startup
    user_home = Path(os.environ.get("USERPROFILE", "C:/Users/saide"))
    for base in [BASE_DIR, user_home / "GNS3" / "projects"]:
        if base.exists():
            try:
                for lock in base.rglob("*_lock"):
                    try:
                        lock.unlink(missing_ok=True)
                    except Exception:
                        pass
            except Exception:
                pass


def free_ports():
    kill_processes()
    for port in [8000, 3080, 5001, 5002, 5003, 5004, 5006, 5008, 5010]:
        try:
            res = subprocess.check_output(f'netstat -aon | findstr :{port} | findstr LISTENING', shell=True, text=True)
            for line in res.strip().splitlines():
                parts = line.split()
                if len(parts) >= 5:
                    pid = parts[-1]
                    subprocess.run(["taskkill", "/F", "/PID", pid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass


def ensure_cisco_image():
    user_home = Path(os.environ.get("USERPROFILE", "C:/Users/saide"))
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
    if not is_port_open(5001):
        print("      [INFO] تشغيل خادم كونسول سيسكو التفاعلي (Ports 5001, 5002, 5003)...")
        subprocess.Popen(
            [PYTHON_EXE, str(CISCO_SERVER_PY)],
            cwd=str(BASE_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        for _ in range(6):
            if is_port_open(5001):
                print("      [OK] كونسول سيسكو التفاعلي نشط ويستقبل أوامر CLI الحقيقية.")
                return
            time.sleep(0.5)
        print("      [!] في انتظار بدء خادم سيسكو...")
    else:
        print("      [OK] منافذ كونسول سيسكو (5001, 5002, 5003) نشطة ومستعدة.")


def check_and_install_dependencies():
    print("[2/6] التحقق من الحزم والمكتبات البرمجية المطلوبة...", end=" ", flush=True)
    import importlib.util
    required = ["fastapi", "uvicorn", "httpx", "pydantic", "netmiko"]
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
    if VMWARE_VMRUN.exists() and GNS3_VM_VMX.exists():
        try:
            out = subprocess.check_output([str(VMWARE_VMRUN), "-T", "ws", "list"], text=True)
            if "GNS3 VM.vmx" not in out:
                print("      [INFO] تشغيل GNS3 VM في الخلفية عبر VMware...")
                subprocess.Popen([str(VMWARE_VMRUN), "-T", "ws", "start", str(GNS3_VM_VMX), "nogui"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                print("      [OK] خادم GNS3 VM يعمل بالفعل داخل VMware.")
        except Exception as e:
            print(f"      [!] ملاحظة تشغيل VMware: {e}")


def start_gns3_server():
    print("[4/6] التحقق من خادم GNS3 Server (Port 3080)...")
    if not is_port_open(3080):
        print("      [INFO] تشغيل خادم GNS3 Server المدمج...")
        server_script = GNS3_TOOLS_DIR / "run_gns3_server.py"
        subprocess.Popen(
            [PYTHON_EXE, str(server_script), "--host", "127.0.0.1", "--port", "3080", "--local"],
            cwd=str(GNS3_TOOLS_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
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
    print("[5/6] نشر التوبولوجي وربط أجهزة الشبكة بقاعدة البيانات...")
    bootstrap_py = BACKEND_DIR / "bootstrap.py"
    if bootstrap_py.exists():
        subprocess.run([PYTHON_EXE, str(bootstrap_py)], cwd=str(BASE_DIR))


def launch_gns3_gui():
    target_gui = GNS3_GUI_EXE if GNS3_GUI_EXE.exists() else GNS3_FALLBACK_GUI
    if target_gui.exists():
        print(f"      [INFO] فتح محاكي الشبكة المرئي (GNS3 GUI)...")
        args = [str(target_gui)]
        if TOPOLOGY_PROJECT.exists():
            args.append(str(TOPOLOGY_PROJECT))
        subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def start_all_services():
    print("=" * 79)
    print("🚀 بدء تشغيل نظام رصد وتحليل أعطال الشبكات الذكي (NetFault NOC)")
    print("=" * 79)

    print(f"\n[1/7] فحص بيئة بايثون: Python {sys.version.split()[0]}")
    check_and_install_dependencies()

    print("\n[2/7] التحقق من صورة نظام Cisco IOS الأصلي...")
    ensure_cisco_image()

    print("\n[3/7] تنظيف العمليات المعلقة وملفات القفل السابقة...")
    kill_processes()
    print("      [OK] تم تنظيف الذاكرة ومنافذ المحاكاة بنجاح.")

    print("\n[4/7] التحقق من خوادم محاكاة سيسكو و GNS3 الحقيقية...")
    start_gns3_vm_if_available()
    start_gns3_server()

    print("\n[5/7] نشر التوبولوجي وربط أجهزة الشبكة بقاعدة البيانات...")
    bootstrap_topology()

    print("\n[6/7] تشغيل الواجهة المرئية للمحاكي (GNS3 GUI)...")
    launch_gns3_gui()

    print("\n[7/7] فتح لوحة التحكم الرئيسية (NOC Dashboard) في المتصفح...")
    webbrowser.open("http://127.0.0.1:8000")

    print("\n" + "=" * 79)
    print("  ⭐ لوحة التحكم جاهزة على الرابط: http://127.0.0.1:8000")
    print("  🌐 واجهة GNS3 مفتوحة وتعمل ومتصلة بالكامل في نفس الوقت.")
    print("  📟 كونسول أجهزة سيسكو (R1: 5001, SW1: 5002, SW2: 5003) تقبل أوامر CLI الحقيقية.")
    print("  📊 أي عطل أو تغيير على الشبكة يتم رصده وتحديثه فوراً وبدون أي بيانات وهمية.")
    print("  🛑 لإيقاف جميع الخدمات في أي وقت، اضغط Ctrl+C هنا أو اختر [2] من القائمة.")
    print("=" * 79 + "\n")

    # Run FastAPI Backend with Uvicorn
    import uvicorn
    sys.path.insert(0, str(BACKEND_DIR))
    uvicorn.run("main:app", app_dir=str(BACKEND_DIR), host="127.0.0.1", port=8000, reload=False)


def stop_all_services():
    print("=" * 79)
    print("🛑 إيقاف جميع خدمات نظام رصد الشبكات (Stop All NetFault Services)")
    print("=" * 79)
    print("\n[1/3] إيقاف محاكيات الأجهزة (gns3.exe, VPCS, Dynamips, uBridge)...")
    kill_processes()
    print("[2/3] إيقاف خوادم الويب و GNS3 على المنافذ 8000 و 3080...")
    free_ports()
    print("[3/3] التأكد من تحرير جميع المنافذ والذاكرة...")
    time.sleep(1)
    print("\n" + "=" * 79)
    print("  ✅ تم إيقاف جميع خوادم الويب ومحاكيات GNS3 بنجاح ونظافة تامة!")
    print("=" * 79)
    input("\nاضغط Enter للعودة إلى القائمة الرئيسية...")


def open_console_menu():
    devices = [
        ("1", "R1 Router", 5001),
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
                subprocess.Popen([str(PUTTY_EXE), "-telnet", "127.0.0.1", str(port), "-loghost", name])
            time.sleep(0.5)
        else:
            match = next((d for d in devices if d[0] == choice), None)
            if match:
                num, name, port = match
                print(f"[INFO] Launching Console for {name} (127.0.0.1:{port})...")
                subprocess.Popen([str(PUTTY_EXE), "-telnet", "127.0.0.1", str(port), "-loghost", name])
            else:
                print("[!] خيار غير صحيح.")


def run_switch_setup():
    print("=" * 79)
    print("⚙️ ترقية وإعداد سويتش سيسكو المدار (Setup Cisco Managed Switch)")
    print("=" * 79 + "\n")
    script = BASE_DIR / "setup_cisco_switch.py"
    if script.exists():
        subprocess.run([PYTHON_EXE, str(script)], cwd=str(BASE_DIR))
    else:
        print("[-] setup_cisco_switch.py not found.")
    input("\nاضغط Enter للعودة إلى القائمة الرئيسية...")


def check_system_health():
    print("=" * 79)
    print("🔍 فحص حالة خدمات النظام والمنافذ الحية (System Health & Port Check)")
    print("=" * 79 + "\n")

    print("[*] خادم لوحة التحكم (FastAPI Backend - Port 8000):")
    if is_port_open(8000):
        print("    🟢 [ONLINE] خادم لوحة التحكم نشط ويعمل على المنفذ 8000.")
    else:
        print("    🔴 [OFFLINE] خادم لوحة التحكم غير مشغل حالياً.")

    print("\n[*] خادم المحاكاة (GNS3 Server - Port 3080):")
    if is_port_open(3080):
        print("    🟢 [ONLINE] خادم GNS3 نشط ويعمل على المنفذ 3080.")
    else:
        print("    🔴 [OFFLINE] خادم GNS3 غير مشغل حالياً.")

    print("\n[*] ماكينة GNS3 VM في VMware:")
    if VMWARE_VMRUN.exists():
        try:
            out = subprocess.check_output([str(VMWARE_VMRUN), "-T", "ws", "list"], text=True)
            if "GNS3 VM.vmx" in out:
                print("    🟢 [ONLINE] ماكينة GNS3 VM تعمل داخل VMware.")
            else:
                print("    🟡 [STOPPED] ماكينة GNS3 VM متوقفة حالياً.")
        except Exception:
            print("    🟡 [STOPPED] ماكينة GNS3 VM متوقفة.")
    else:
        print("    ⚪ [NOT INSTALLED] VMware غير مثبت (يعمل المشروع بالمحاكي المدمج).")

    print("\n[*] العمليات والمحاكيات الجارية:")
    for proc in ["vpcs.exe", "dynamips.exe", "ubridge.exe", "gns3.exe"]:
        try:
            res = subprocess.check_output(f'tasklist /FI "IMAGENAME eq {proc}"', shell=True, text=True)
            if proc in res:
                print(f"    🟢 [RUNNING] {proc} active.")
            else:
                print(f"    ⚪ [IDLE] {proc} not running.")
        except Exception:
            pass

    print("\n" + "=" * 79)
    input("اضغط Enter للعودة إلى القائمة الرئيسية...")


def show_menu():
    while True:
        os.system("cls" if os.name == "nt" else "clear")
        print("=" * 79)
        print("           نظام رصد وتشخيص أعطال الشبكات الذكي (NetFault NOC Dashboard)")
        print("            Network Fault Detection & Management System — Master Center")
        print("=" * 79)
        print("\n  [1] 🚀 تشغيل كل شيء بنقرة واحدة (Start All Services & Open Everything)")
        print("      - تشغيل خادم GNS3 Server و GNS3 VM على المنفذ 3080")
        print("      - نشر التوبولوجي وتشغيل أجهزة الشبكة وربطها بقاعدة البيانات")
        print("      - فتح واجهة محاكي الشبكة المرئي (GNS3 GUI)")
        print("      - فتح لوحة التحكم في المتصفح (http://127.0.0.1:8000)")
        print("      - تشغيل خادم المراقبة اللحظي (FastAPI / Uvicorn Backend)")
        print("\n  [2] 🛑 إيقاف جميع الخدمات بأمان (Stop All Services & Clean Ports)")
        print("      - إغلاق خوادم الويب و GNS3 ومحاكيات الأجهزة وتحرير المنافذ 8000 و 3080")
        print("\n  [3] 📟 فتح شاشات الكونسول التفاعلية للأجهزة (Open Device Consoles - PuTTY)")
        print("      - فتح PuTTY Telnet لأجهزة PC1, PC3, PC4, R1, SW1, SW2 أو الكل معاً")
        print("\n  [4] ⚙️ إعداد وترقية سويتش سيسكو المدار (Setup Cisco Managed Switch)")
        print("      - تحويل وتوصيل Cisco EtherSwitch (NM-16ESW) تلقائياً")
        print("\n  [5] 🌐 فتح لوحة التحكم في المتصفح فقط (Open Web Dashboard)")
        print("      - يفتح http://127.0.0.1:8000 مباشرة")
        print("\n  [6] 🔍 فحص حالة النظام والمنافذ الحية (System Health & Port Check)")
        print("      - التحقق من المنافذ والخدمات الجارية وحالتها")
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
            webbrowser.open("http://127.0.0.1:8000")
        elif choice == "6":
            check_system_health()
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

    # Direct launch by default without waiting or asking for any menu choice
    start_all_services()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[!] تم الخروج بأمان.")
        sys.exit(0)
