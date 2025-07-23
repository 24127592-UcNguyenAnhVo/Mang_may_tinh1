import socket
import helper
import ssl
import updownload


def ls_command(csocket, directory=None, context = None):
    # Step 1: Open data socket in passive mode
    server_ip = csocket.getpeername()[0]

    listen_socket = helper.establish_active_connection(csocket)
    if listen_socket is None:
        print("[Client] Failed to open data socket for listing.")
        return None

    # Step 2: Send LIST command
    if directory:
        csocket.sendall(f'LIST {directory}\r\n'.encode())
    else:
        csocket.sendall(b'LIST\r\n')

    dsocket, addr = listen_socket.accept()
    listen_socket.close()

    if context: 
        session = csocket.session
        dsocket = context.wrap_socket(dsocket, server_hostname=server_ip, session = session)
    # Step 3: Wait for server to start transfer (150 response)
    response = csocket.recv(1024).decode()
    if not response.startswith("150"):
        print("[Client] Failed to retrieve directory listing.")
        print("[Client] Server response:", response) 
        dsocket.close()
        return None

    # Step 4: Read listing from data socket
    listing_data = b""
    while True:
        try:
            dsocket.settimeout(30)  # 30 second timeout
            chunk = dsocket.recv(4096)
            if not chunk:
                break
            listing_data += chunk
        except socket.timeout:
            print("[Client] Timeout while receiving directory listing")
            dsocket.close()
            return None
        except socket.error as e:
            print(f"[Client] Socket error during directory listing: {e}")
            dsocket.close()
            return None
    dsocket.close()

    # Step 5: Wait for transfer complete (226 response)
    response = csocket.recv(1024).decode()
    # Split lines and return as list
    return listing_data.decode().splitlines()

def cd_command(csocket, directory):
    if not directory:
        print("[Client] No directory specified.")
        return False

    try:
        csocket.sendall(f'CWD {directory}\r\n'.encode())
        response = csocket.recv(1024).decode()

        if response.startswith("250"):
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

        if response.startswith("257"):
            start = response.find('"')
            end = response.rfind('"')
            if start != -1 and end != -1 and end > start:
                current_directory = response[start+1:end]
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

def delete_directory_recursive(csocket, path, context = None):
    # Save current directory
    current_dir = pwd_command(csocket)

    # Change to the target directory
    if not cd_command(csocket, path):
        return False

    # List items in current (now target) directory
    items = ls_command(csocket, None, context)
    if items is None:
        return False

    for item in items:
        parts = item.split()
        name = parts[-1]

        if item.lower().startswith("d"):  # Directory (for UNIX-style LIST)
            if not delete_directory_recursive(csocket, name, context):
                return False
        else:
            if not delete_command(csocket, name):
                print(f"[Client] Failed to delete file: {name}")
                return False

    print(pwd_command(csocket))  # Debug: print current directory after deletion))
    cd_command(csocket, current_dir)  # Change back to original directory

    # Now directory is empty, delete it
    csocket.sendall(f'RMD {path}\r\n'.encode())
    response = csocket.recv(1024).decode()

    if response.startswith("250"):
        print(f"[Client] Directory removed: {path}")
        return True
    elif response.startswith("550"):
        print(f"[Client] Failed to remove directory: {path} (Not empty or no permission)")
        return False
    else:
        print(f"[Client] Failed to remove directory: {path}, Response: {response.strip()}")
        return False

def rmdir_command(csocket, directory, context = None):
    if not directory:
        print("[Client] No directory specified.")
        return False
    try:
        return delete_directory_recursive(csocket, directory, context)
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
        
        if response.startswith("350"):
            csocket.sendall(f'RNTO {new_name}\r\n'.encode())
            response = csocket.recv(1024).decode()
            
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

def status_command(csocket):
    try:
        csocket.sendall(b'STAT\r\n')
        response = csocket.recv(1024).decode()
        
        if response.startswith("211"):
            return response[4:].strip()  
        else:
            print("[Client] Unexpected response for status command.")
            return None
    except socket.error as e:
        print(f"[Client] Socket error while getting status: {e}")
        return None
    
def transfer_mode_command(csocket, mode):
    if mode not in ['I', 'A']:
        print("[Client] Invalid transfer mode. Use 'I' for binary or 'A' for ASCII.")
        return False
    
    try:
        csocket.sendall(f'TYPE {mode}\r\n'.encode())
        response = csocket.recv(1024).decode()
        
        if response.startswith("200"):
            return True
        else:
            print(f"[Client] Failed to set transfer mode: {response.strip()}")
            return False
    except socket.error as e:
        print(f"[Client] Socket error while setting transfer mode: {e}")
        return False
