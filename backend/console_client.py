import sys
import socket
import threading
import time

def telnet_client(host, port, name):
    print(f"Connecting to {name} on {host}:{port}...")
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.connect((host, port))
    except Exception as e:
        print(f"Connection failed: {e}")
        input("Press Enter to exit...")
        return

    print(f"Connected to {name}!\nPress ENTER to get the Cisco IOS prompt.\nTo exit, close this window.\n" + "="*50 + "\n")
    
    stop_event = threading.Event()

    def receive():
        while not stop_event.is_set():
            try:
                data = s.recv(4096)
                if not data:
                    print("\nConnection closed by host.")
                    stop_event.set()
                    break
                # Filter basic IAC if present
                clean = bytearray()
                i = 0
                while i < len(data):
                    if data[i] == 255:  # IAC
                        i += 3
                    else:
                        clean.append(data[i])
                        i += 1
                sys.stdout.write(clean.decode('ascii', errors='ignore'))
                sys.stdout.flush()
            except Exception:
                break

    t = threading.Thread(target=receive, daemon=True)
    t.start()

    # Initial wakeup
    time.sleep(0.2)
    s.sendall(b"\r\n")

    try:
        while not stop_event.is_set():
            line = sys.stdin.readline()
            if not line:
                break
            cmd = line.rstrip("\r\n") + "\r\n"
            s.sendall(cmd.encode('ascii', errors='ignore'))
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        s.close()

if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "SW1"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 5002
    host = sys.argv[3] if len(sys.argv) > 3 else "127.0.0.1"
    telnet_client(host, port, name)
