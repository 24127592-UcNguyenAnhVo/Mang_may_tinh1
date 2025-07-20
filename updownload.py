import helper
import os
import socket

# Function to download a file from the FTP server in server current directory
# using active or passive mode
def get_command(csocket, filename, local_path=None, context = None, active = True):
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
        
        # In active mode, we act as server so server_side = True
        data_socket, addr = listen_socket.accept()
        if context:
            session = csocket.session
            data_socket = context.wrap_socket(data_socket, server_side = True, session=session)

        print(f"[Client] Connected to server for file transfer: {addr}")
        with open(local_path, 'wb') as f:
            while True:
                try:
                    data_socket.settimeout(60)  # 60 second timeout for data transfer
                    data = data_socket.recv(4096)
                    if not data:
                        break
                    f.write(data)
                except socket.timeout:
                    print("[Client] Data transfer timeout during download")
                    data_socket.close()
                    listen_socket.close()
                    return False
                except socket.error as e:
                    print(f"[Client] Socket error during download: {e}")
                    data_socket.close()
                    listen_socket.close()
                    return False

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
    if helper.scan_file(local_path) != "OK":
        print("[Client] File scan failed. Download aborted.")
        os.remove(local_path)
        return False

    print(f"[Client] File downloaded successfully: {local_path}")
    return True

# Function to upload a file to the FTP server in server current directory
def put_command(csocket, local_file, remote_filename=None, context = None, active = True):
    if local_file is None or os.path.isfile(local_file) is False:
        print(f"[Client] Local file does not exist: {local_file}")
        return False

    if remote_filename is None:
        remote_filename = os.path.basename(local_file)
    
    # if helper.scan_file(local_file) != "OK":
    #     print("[Client] File scan failed. Upload aborted.")
    #     return False
    total_size = os.path.getsize(local_file)
    tracker = helper.ProcessTracker(total=total_size, description="Uploading file")
    data_socket = None
    listen_socket = None

    # Setup data connection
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
        if context:
            session = csocket.session
            data_socket = context.wrap_socket(data_socket, server_side = True, session=session)
    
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

    # Send file data
    with open(local_file, 'rb') as f:
        while True:
            try:
                data_socket.settimeout(60)  # 60 second timeout for data transfer
                data = f.read(4096)
                if not data:
                    break
                data_socket.sendall(data)
                tracker.update(len(data))

            except socket.timeout:
                print("[Client] Data transfer timeout during upload")
                data_socket.close()
                listen_socket.close()
                return False
            except socket.error as e:
                print(f"[Client] Socket error during upload: {e}")
                data_socket.close()
                listen_socket.close()
                return False
    tracker.close()
    data_socket.close()
    if (listen_socket):
        listen_socket.close()
    
    # Get final response from server (226)
    response = csocket.recv(1024).decode()
    if not response.startswith("226"):
        print("[Client] Failed to complete file upload:", response)
        return False
    print(f"[Client] File uploaded successfully: {remote_filename}")
    return True

def mput_command(csocket, local_file_paths, context = None, active=True):
    confirmation = input("[Client] Do you want to upload multiple files? (y/n): ").strip().lower()
    if confirmation != 'y':
        print("[Client] Upload operation cancelled.")
        return False
    
    if not csocket or not local_file_paths:
        print("[Client] No control socket or file paths provided.")
        return False
    
    for local_file in local_file_paths:
        if not os.path.isfile(local_file):
            print(f"[Client] Local file does not exist: {local_file}")
            continue
        
        remote_filename = os.path.basename(local_file)
        print(f"[Client] Uploading file: {remote_filename}")
        
        if not put_command(csocket, local_file, remote_filename, active):
            print(f"[Client] Failed to upload file: {remote_filename}")
            continue
        
        print(f"[Client] Successfully uploaded file: {remote_filename}")

def mget_command(csocket, remote_file_paths, local_dir=None, context=None, active=True):
    confirmation = input("[Client] Do you want to download multiple files? (y/n): ").strip().lower()
    if confirmation != 'y':
        print("[Client] Download operation cancelled.")
        return False
    
    if not csocket or not remote_file_paths:
        print("[Client] No control socket or file paths provided.")
        return False
    
    if local_dir is None:
        local_dir = 'downloads'
    
    os.makedirs(local_dir, exist_ok=True)
    
    for remote_file in remote_file_paths:
        print(f"[Client] Downloading file: {remote_file}")
        
        local_path = os.path.join(local_dir, remote_file)
        if not get_command(csocket, remote_file, local_path, context, active):
            print(f"[Client] Failed to download file: {remote_file}")
            continue
        
        print(f"[Client] Successfully downloaded file: {remote_file}")