import helper
import os
import socket
import operations

# Function to download a file from the FTP server in server current directory
# using active or passive mode
def get_command(csocket, filename, local_path=None, active = True, server_ip='127.0.0.1'):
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
        data_socket = helper.establish_pasv_connection(csocket, context=None)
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

    # Get final response from server (226)
    response = csocket.recv(1024).decode()

    print(f"[Client] File downloaded successfully: {local_path}")
    return True

# Function to upload a file to the FTP server in server current directory
def put_command(csocket, local_file, remote_filename=None, active = True, server_ip='127.0.0.1'):
    if local_file is None or os.path.isfile(local_file) is False:
        print(f"[Client] Local file does not exist: {local_file}")
        return False

    if remote_filename is None:
        remote_filename = os.path.basename(local_file)
    
    if active:
        listen_socket = helper.establish_active_connection(csocket)
        if not listen_socket:
            print("[Client] Failed to establish active connection.")
            return False
        
        csocket.sendall(f'STOR {remote_filename}\r\n'.encode())
        response = csocket.recv(1024).decode()
        if not response.startswith("150"):
            print("[Client] Failed to upload file:", response)
            listen_socket.close()
            return False
        
        data_socket, addr = listen_socket.accept()
        print(f"[Client] Connected to server for file upload: {addr}")
        with open(local_file, 'rb') as f:
            while True:
                data = f.read(4096)
                if not data:
                    break
                data_socket.sendall(data)

        data_socket.close()
        listen_socket.close()

    else:
        data_socket = helper.establish_pasv_connection(csocket, context=None)
        if not data_socket:
            print("[Client] Failed to establish passive connection.")
            return False
        
        csocket.sendall(f'STOR {remote_filename}\r\n'.encode())
        response = csocket.recv(1024).decode()
        if not response.startswith("150"):
            print("[Client] Failed to upload file:", response)
            data_socket.close()
            return False
        
        with open(local_file, 'rb') as f:
            while True:
                data = f.read(4096)
                if not data:
                    break
                data_socket.sendall(data)

        data_socket.close()
    
    # Get final response from server (226)
    response = csocket.recv(1024).decode()

    print(f"[Client] File uploaded successfully: {remote_filename}")
    return True

