import socket
import helper
import os

def get(csocket, filename, local_path=None, active = True):
    if local_path is None:
        os.makedirs('downloads', exist_ok=True)
        local_path = os.path.join('downloads', filename)
    
    if not filename:
        print("[Client] No filename specified.")
        return False
    
    if active:
        listen_socket = helper.establish_active_connection(csocket)
        if not listen_socket:
            print("[Client] Failed to establish active connection.")
            return False
        
        csocket.sendall(f'RETR {filename}\r\n'.encode())
        response = csocket.recv(1024).decode()
        if not response.startswith("150"):
            print("[Client] Failed to retrieve file:", response)
            listen_socket.close()
            return False
        
        data_socket, addr = listen_socket.accept()
        print(f"[Client] Connected to server for file transfer: {addr}")
        with open(local_path, 'wb') as f:
            while True:
                data = data_socket.recv(4096)
                if not data:
                    break
                f.write(data)
        data_socket.close()
        listen_socket.close()
    
    else:
        data_socket = helper.establish_pasv_connection(csocket)
        if not data_socket:
            print("[Client] Failed to establish passive connection.")
            return False
        
        csocket.sendall(f'RETR {filename}\r\n'.encode())
        response = csocket.recv(1024).decode()
        if not response.startswith("150"):
            print("[Client] Failed to retrieve file:", response)
            data_socket.close()
            return False
        
        with open(local_path, 'wb') as f:
            while True:
                data = data_socket.recv(4096)
                if not data:
                    break
                f.write(data)
        data_socket.close()
    
    print(f"[Client] File downloaded successfully: {local_path}")
    return True





