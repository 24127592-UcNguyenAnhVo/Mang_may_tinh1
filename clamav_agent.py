import subprocess
import socket
import os
import time
import threading

HOST = '0.0.0.0'
PORT = 9000

script_dir = os.path.dirname(os.path.abspath(__file__))
uploads_dir = os.path.join(script_dir, 'uploads')

def scan_file(file_path):
    print(f"[ClamAV Agent] Running ClamAV on {file_path}...")
   
    scanning = True
    
    def animate_scan():
        chars = "|/-\\"
        idx = 0
        while scanning:
            print(f'\r[ClamAV Agent] Scanning {chars[idx % len(chars)]} Please wait...', end='', flush=True)
            idx += 1
            time.sleep(0.2)
    
    # Start animation in background
    animation_thread = threading.Thread(target=animate_scan)
    animation_thread.daemon = True
    animation_thread.start()


    result = subprocess.run(['clamscan', file_path], capture_output=True, text=True)
    

    scanning = False
    animation_thread.join(timeout=0.5)

    print('\r[ClamAV Agent] Scan completed')
    if (result.returncode == 2):
        return "Error: ClamAV encountered an error while scanning."
    elif (result.returncode == 1):
        return "INFECTED" 
    else:
        return "OK"

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
    server_socket.bind((HOST, PORT))
    server_socket.listen(1)

    print(f"[ClamAV Agent] Listening on {HOST}:{PORT}...")
    conn, addr = server_socket.accept()

    with conn:
        filename_size = int.from_bytes(conn.recv(4), 'big')
        filename = conn.recv(filename_size).decode('utf-8')

        file_size = int.from_bytes(conn.recv(8), 'big')
        bytes_received = 0

        os.makedirs("uploads", exist_ok=True)

        filepath = os.path.join(uploads_dir, filename)

        with open(filepath, 'wb') as f:
            while bytes_received < file_size:
                remaining = file_size - bytes_received
                chunk_size = min(4096, remaining)
                data = conn.recv(chunk_size)
                
                if not data:
                    break

                f.write(data)
                bytes_received += len(data)

        print(f"[ClamAV Agent] Received file: {filename}")
        result = scan_file(filepath)

        print(f"[ClamAV Agent] Scan result for {filename}: {result}")
        conn.sendall(result.encode('utf-8'))
    

