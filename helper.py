import socket
import os
import ssl
import time
import threading
from tqdm import tqdm
class ProcessTracker:
    def __init__(self, total, description="Processing", unit='B'):
        self.pbar = tqdm(total=total, desc=description, unit=unit, dynamic_ncols=True)
    def update(self, delta):
        self.pbar.update(delta)
    def close(self):
        if not self.pbar.disable:
            self.pbar.close()
            time.sleep(0.1)  

def scan_file(file_path, server_ip='127.0.0.1', port=9001):    
    client = socket.socket()
    try:
        client.settimeout(30)  
        client.connect((server_ip, port))
        client.settimeout(None) 
    except socket.timeout:
        print(f"[Client] Connection timeout to clamav agent {server_ip}:{port}")
        client.close()
        return None
    except socket.error as e:
        print(f"[Client] Failed to connect to clamav agent: {e}")
        client.close()
        return None

    print("[Client] Connected to clamav agent.")

    if file_path is None or not os.path.isfile(file_path):
        print(f"[Client] File does not exist: {file_path}")
        client.close()
        return None

    # Send filename length and name
    filename = os.path.basename(file_path)
    client.sendall(len(filename).to_bytes(4, 'big'))  
    client.sendall(filename.encode('utf-8')) 
    print("[Client] Sent filename:", filename)

    # Send file size
    file_size = os.path.getsize(file_path)
    client.sendall(file_size.to_bytes(8, 'big'))  

    # Send file content
    with open(file_path, 'rb') as f:
        while chunk := f.read(4096):
            client.sendall(chunk)
    
    # Wait for OK response
    time.sleep(0.5)  # Give server time to process
    reply = client.recv(1024)
    if reply != b'OK':
        print(f"[Client] Failed to send file {filename} to ClamAV agent.")
        client.close()
        return None
    print(f"[ClamAV Agent] Received file: {filename}")

    # Start scanning animation
    scanning, animation_thread = wait_for_scan()
    
    # Wait for scan result
    scan_result = client.recv(1024)
    
    # Close the client socket
    client.close()
    scanning[0] = False
    animation_thread.join(timeout=0.5)
    
    return scan_result.decode('utf-8')

def wait_for_scan():
    scanning = [True]  # Use list for mutable reference
    
    def animate_scan():
        chars = "|/-\\"
        idx = 0
        while scanning[0]:
            print(f'\r[ClamAV Agent] Scanning {chars[idx % len(chars)]} Please wait...', end='', flush=True)
            idx += 1
            time.sleep(0.2)           

    # Start animation in background
    animation_thread = threading.Thread(target=animate_scan)
    animation_thread.daemon = True
    animation_thread.start()
    
    return scanning, animation_thread

def probe_ftp_auth_requirements(server_ip, port=21, username = 'anonymous'):
    client = socket.socket()
    try:
        client.settimeout(30)  # 30 second timeout
        client.connect((server_ip, port))
        print("[Client] Connected to FTP server.")
    except socket.timeout:
        print(f"[Client] Connection timeout to FTP server {server_ip}:{port}")
        client.close()
        return None
    except socket.error as e:
        print(f"[Client] Failed to connect to FTP server: {e}")
        client.close()
        return None

    welcome_message = client.recv(1024).decode()

    if "220" in welcome_message:
        client.sendall(f'USER {username}\r\n'.encode())
        response = client.recv(1024).decode()

        client.sendall(b'QUIT\r\n')  # Close the connection gracefully
        client.close()
        if response.startswith("503"):
            return True
        elif response.startswith("331"):
            return False
        else:
            return None
    else:
        return None
    
def upgrade_to_tls(csocket):
    server_ip = csocket.getpeername()[0]  # Extract server IP from socket
    csocket.sendall(b'AUTH TLS\r\n')
    response = csocket.recv(1024).decode()
    print("[Client] Authentication response:", response)
    
    if response.startswith("234"):
        print("[Client] Starting TLS handshake...")
        context = ssl.create_default_context()
        # I don't have a valid domain name and only use IPs :/
        context.check_hostname = False 
        context.verify_mode = ssl.CERT_NONE
        
        tls_socket = context.wrap_socket(csocket, server_hostname=server_ip)
        print("[Client] TLS connection established")
        
        tls_socket.sendall(b'PROT P\r\n')
        prot_response = tls_socket.recv(1024).decode()
        print("[Client] PROT response:", prot_response)
        if not prot_response.startswith("200"):
            print("[Client] Failed to set data channel protection.")
            tls_socket.close()
            return None
        
        return tls_socket, context
    else:
        print("[Client] TLS not supported or failed")
        return None, None

# Returns a connected control socket and TLS context if applicable
def establish_ftp_connection(server_ip, port, username = 'anonymous', password = 'anonymous'):
    auth_required = probe_ftp_auth_requirements(server_ip, port, username)

    if auth_required is None:
        print("[Client] Unable to determine authentication status.")
        return None, None
    
    csocket = socket.socket()
    try:
        csocket.settimeout(30)  # 30 second timeout
        csocket.connect((server_ip, port))
    except socket.timeout:
        print(f"[Client] Connection timeout to FTP server {server_ip}:{port}")
        csocket.close()
        return None, None
    except socket.error as e:
        print(f"[Client] Failed to connect to FTP server: {e}")
        csocket.close()
        return None, None
    
    welcome_message = csocket.recv(1024).decode()    
    if not welcome_message.startswith("220"):
        print("[Client] Failed to connect to server.")
        csocket.close()
        return None, None

    if auth_required is True:
        print("[Client] Authentication required. Attempting to log in...")
        
        conn, context = upgrade_to_tls(csocket)
        if conn is None:
            print("[Client] Failed to upgrade to TLS.")
            csocket.close()
            return None, None
        
        conn.sendall(f'USER {username}\r\n'.encode())
        response = conn.recv(1024).decode()
        if response.startswith("331"):
            conn.sendall(f'PASS {password}\r\n'.encode())
            response = conn.recv(1024).decode()
            
            if response.startswith("230"):
                print(f"[Client] Logged in as {username}.")
                return conn, context
            elif response.startswith("530"):
                print("[Client] Login failed. Incorrect username or password.")
                conn.sendall(b'QUIT\r\n')
                conn.close()
                return None, None
        else:
            print("[Client] Failed to send username.")
            conn.sendall(b'QUIT\r\n')
            conn.close()
            return None, None
        
    else: 
        print("[Client] No authentication required")
        csocket.sendall(f'USER {username}\r\n'.encode())
        response = csocket.recv(1024).decode()
        if not response.startswith("331"):
            print("[Client] Failed to send username.")
            csocket.close()
            return None, None
        
        csocket.sendall(f'PASS {password}\r\n'.encode())
        response = csocket.recv(1024).decode()
        if not response.startswith("230"):
            print("[Client] Failed to log in. Incorrect username or password.")
            csocket.close()
            return None, None
        
        print(f"[Client] Logged in as {username}.")
        return csocket, None
        
def open_connection_to_server(server_ip, port):
    conn = socket.socket()
    try:
        conn.settimeout(30)  # 30 second timeout
        conn.connect((server_ip, port))
        print("[Client] Data socket connected.")
    except socket.timeout:
        print(f"[Client] Connection timeout to {server_ip}:{port}")
        conn.close()
        return None
    except socket.error as e:
        print(f"[Client] Failed to connect to data socket: {e}")
        conn.close()
        return None
    
    return conn

# Return data socket for passive mode 
def establish_pasv_connection(csocket, context = None):
    server_ip = csocket.getpeername()[0]  # Extract server IP from socket
    csocket.sendall(b'PASV\r\n')
    response = csocket.recv(1024).decode()
    print("[Client] PASV response:", response)

    if not response.startswith("227"):
        print("[Client] Failed to enter passive mode.")
        return None

    pasv_info = parse_pasv_response(response)
    if not pasv_info:
        print("[Client] Invalid PASV response.")
        return None
    
    data_ip, data_port = pasv_info
    dsocket = open_connection_to_server(data_ip, data_port)

    # Resume TLS session if applicable
    if context:
        session = csocket.session
        dsocket = context.wrap_socket(dsocket, server_hostname=server_ip, session=session)
    
    return dsocket
    
def parse_pasv_response(response):
    if not response.startswith("227"):
        return None
    try:
        parts = response.split('(')[1].split(')')[0].split(',')
        ip = '.'.join(parts[:4])
        port = int(parts[4]) * 256 + int(parts[5])
        return ip, port
    except (IndexError, ValueError):
        return None

# Return the listening socket for active mode
# Call accept() on this socket after sending a transfer command
def establish_active_connection(csocket):
    # Create a socket to listen for incoming data connections from the server
    listen_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listen_socket.bind(('', 0))  
    listen_socket.listen(1)

    # Get the local IP and port for the data connection
    local_ip = csocket.getsockname()[0]
    local_port = listen_socket.getsockname()[1]

    # Format the PORT command with the local IP and port
    ip_parts = local_ip.split('.')
    p1 = local_port // 256
    p2 = local_port % 256
    port_command = ','.join(ip_parts + [str(p1), str(p2)])

    # Send the PORT command to the server
    command = f'PORT {port_command}\r\n'
    csocket.sendall(command.encode())
    response = csocket.recv(1024).decode()

    if not response.startswith("200"):
        print("[Client] Failed to enter active mode.")
        listen_socket.close()
        return None

    return listen_socket

def size_command(csocket, filename):
    csocket.sendall(f'SIZE {filename}\r\n'.encode())
    response = csocket.recv(1024).decode()
    if response.startswith("213"):
        size = int(response.split()[1])
        return size
    else:
        print("[Client] Failed to get file size:", response)
        return None