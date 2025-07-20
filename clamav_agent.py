import subprocess
import socket
import os
import sys


HOST = '127.0.0.1'
PORT = 9001

script_dir = os.path.dirname(os.path.abspath(__file__))
uploads_dir = os.path.join(script_dir, 'ClamAV uploads')

def scan_file(file_path):
    result = subprocess.run(['clamscan', file_path], capture_output=True, text=True)
    
    print('[ClamAV Agent] Scan completed')
    if (result.returncode == 2):
        return "Error: ClamAV encountered an error while scanning."
    elif (result.returncode == 1):
        return "INFECTED" 
    else:
        return "OK"

def main():
    try:
        os.makedirs(uploads_dir, exist_ok=True)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind((HOST, PORT))
            server_socket.listen(1)

            while True:
                try:
                    conn, addr = server_socket.accept()
                    print(f"[ClamAV Agent] Connection from {addr}")

                    with conn:
                        filename_size = int.from_bytes(conn.recv(4), 'big')
                        filename = conn.recv(filename_size).decode('utf-8')

                        file_size = int.from_bytes(conn.recv(8), 'big')
                        bytes_received = 0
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

                        # Acknowledge file receipt
                        conn.sendall(b'OK') 
                        
                        result = scan_file(filepath)
                        conn.sendall(result.encode('utf-8'))
                        conn.close()
                        
                except KeyboardInterrupt:
                    print("\n[ClamAV Agent] Cancelled by user.")
                    break
                except Exception as e:
                    print(f"[ClamAV Agent] Error handling connection: {e}")                    
    except OSError as e:
        if e.winerror == 10048:  # Address already in use
            print(f"[ClamAV Agent] Port {PORT} is already in use. Another instance might be running.")
            sys.exit(1)
        else:
            raise

if __name__ == "__main__":
    main()