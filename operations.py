import socket


def get_current_directory(csocket):
    csocket.sendall(b'PWD\r\n')
    response = csocket.recv(1024).decode()
    if response.startswith("257"):
        directory = response.split('"')[1]
        print("[Client] Current directory:", directory)
        return directory
    else:
        print("[Client] Failed to get current directory.")
        return None
    
def ls_command(csocket, directory=None):
    if directory:
        csocket.sendall(f'list {directory}\r\n'.encode())
    else:
        csocket.sendall(b'list\r\n')
    
    response = csocket.recv(4096).decode()
    if response.startswith("150"):
        print("[client] directory listing received.")
        return response.split('\r\n')[1:-1]  # return the list of files and directories
    else:
        print("[client] failed to retrieve directory listing.")
        return none

def cd_command(csocket, directory):
    if not directory:
        print("[Client] No directory specified.")
        return False

    try:
        csocket.sendall(f'CWD {directory}\r\n'.encode())
        response = csocket.recv(1024).decode()
        print("[Client] Server response:", response)

        if response.startswith("250"):
            print(f"[Client] Changed to directory: {directory}")
            return True
        elif response.startswith("550"):
            print(f"[Client] Failed to change directory: {directory} (Not found or no permission)")
            return False
        else:
            print(f"[Client] Unexpected response: {response.strip()}")
            return False

    except socket.error as e:
        print(f"[Client] Socket error while changing directory: {e}")
        return False

def pwd_command(csocket):
    try:
        csocket.sendall(b'PWD\r\n')
        response = csocket.recv(1024).decode()
        print("[Client] Server response:", response)

        if response.startswith("257"):
            start = response.find('"')
            end = response.rfind('"')
            if start != -1 and end != -1 and end > start:
                current_directory = response[start+1:end]
                print(f"[Client] Current directory: {current_directory}")
                return current_directory
            else:
                print("[Client] Could not parse directory path.")
                return None
        else:
            print("[Client] Unexpected response.")
            return None

    except socket.error as e:
        print(f"[Client] Socket error while getting current directory: {e}")
        return None

def mkdir_command(csocket, directory):
    if not directory:
        print("[Client] No directory specified.")
        return False
    try:
        csocket.sendall(f'MKD {directory}\r\n'.encode())
        response = csocket.recv(1024).decode()
        print("[Client] Server response:", response)
        if response.startswith("257"):
            print(f"[Client] Directory created: {directory}")
            return True
        elif response.startswith("550"):
            print(f"[Client] Failed to create directory: {directory} (Already exists or no permission)")
            return False
        else:
            print(f"[Client] Unexpected response: {response.strip()}")
            return False
    except socket.error as e:
        print(f"[Client] Socket error while creating directory: {e}")
        return False

def rmdir_command(csocket, directory):
    if not directory:
        print("[Client] No directory specified.")
        return False
    try:
        csocket.sendall(f'RMD {directory}\r\n'.encode())
        response = csocket.recv(1024).decode()
        print("[Client] Server response:", response)

        if response.startswith("250"):
            print(f"[Client] Directory removed: {directory}")
            return True
        elif response.startswith("550"):
            print(f"[Client] Failed to remove directory: {directory} (Not empty or no permission)")
            return False
        else:
            print(f"[Client] Unexpected response: {response.strip()}")
            return False
    except socket.error as e:
        print(f"[Client] Socket error while removing directory: {e}")
        return False

def delete_command(csocket, filename):
    if not filename:
        print("[Client] No filename specified.")
        return False
    try:
        csocket.sendall(f'DELE {filename}\r\n'.encode())
        response = csocket.recv(1024).decode()
        print("[Client] Server response:", response)
        if response.startswith("250"):
            print(f"[Client] File deleted: {filename}")
            return True
        elif response.startswith("550"):
            print(f"[Client] Failed to delete file: {filename} (Not found or no permission)")
            return False
        else:
            print(f"[Client] Unexpected response: {response.strip()}")
            return False
    except socket.error as e:
        print(f"[Client] Socket error while deleting file: {e}")
        return False

def rename_command(csocket, old_name, new_name):
    if not old_name or not new_name:
        print("[Client] Old or new filename not specified.")
        return False
    try:
        csocket.sendall(f'RNFR {old_name}\r\n'.encode())
        response = csocket.recv(1024).decode()
        print("[Client] Server response:", response)
        
        if response.startswith("350"):
            csocket.sendall(f'RNTO {new_name}\r\n'.encode())
            response = csocket.recv(1024).decode()
            print("[Client] Server response:", response)
            
            if response.startswith("250"):
                print(f"[Client] File renamed from {old_name} to {new_name}")
                return True
            else:
                print(f"[Client] Failed to rename file: {response.strip()}")
                return False
        else:
            print("[Client] Rename failed: source not accepted.")
            return False
    except socket.error as e:
        print(f"[Client] Socket error while renaming file: {e}")
        return False
