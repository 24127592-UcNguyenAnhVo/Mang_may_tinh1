import socket
import os
import ssl
import time
import threading

def scan_file(file_path, server_ip='127.0.0.1', port=9000):
    scanning, animation_thread = wait_for_scan()
    
    client = socket.socket()
    client.connect((server_ip, port))
    print("[Client] Connected.")

    filename = os.path.basename(file_path)
    client.sendall(len(filename).to_bytes(4, 'big'))  
    client.sendall(filename.encode('utf-8'))
    print("[Client] Sent filename:", filename)

    file_size = os.path.getsize(file_path)
    client.sendall(file_size.to_bytes(8, 'big'))  # Send file size

    with open(file_path, 'rb') as f:
        while chunk := f.read(4096):
            client.sendall(chunk)

    client.sendall(b'DONE')  # Tell server we're done

    # Now wait for response
    reply = client.recv(1024)
    client.close()

    scanning[0] = False
    animation_thread.join(timeout=0.5)

    return reply.decode('utf-8')

def probe_ftp_auth_requirements(server_ip, port=21, username = 'anonymous'):
    client = socket.socket()
    try:
        client.connect((server_ip, port))
        print("[Client] Connected to FTP server.")
    except socket.error as e:
        print(f"[Client] Failed to connect to FTP server: {e}")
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
    
def upgrade_to_tls (csocket):
    csocket.sendall(b'AUTH TLS\r\n')
    response = csocket.recv(1024).decode()
    print("[Client] Authentication response:", response)
    
    if response.startswith("234"):
        print("[Client] Starting TLS handshake...")
        # Wrap the socket with SSL/TLS
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        
        tls_socket = context.wrap_socket(csocket, server_hostname='127.0.0.1')
        print("[Client] TLS connection established")
        return tls_socket
    else:
        print("[Client] TLS not supported or failed")
        return None

def wait_for_scan():
    scanning = [True]  # Use list for mutable reference
    
    def animate_scan():
        chars = "|/-\\"
        idx = 0
        while scanning[0]:
            print(f'\r[ClamAV Agent] Scanning {chars[idx % len(chars)]} Please wait...', end='', flush=True)
            idx += 1
            time.sleep(0.2)
        print('\r[ClamAV Agent] Scan completed.                    ')

    # Start animation in background
    animation_thread = threading.Thread(target=animate_scan)
    animation_thread.daemon = True
    animation_thread.start()
    
    return scanning, animation_thread

def establish_ftp_connection(server_ip, port, username, password = 'anonymous'):
    auth_required = probe_ftp_auth_requirements(server_ip, port, username)

    if auth_required is None:
        print("[Client] Unable to determine authentication status.")
        return
    
    csocket = socket.socket()
    csocket.connect((server_ip, port))
    welcome_message = csocket.recv(1024).decode()    
    if not welcome_message.startswith("220"):
        print("[Client] Failed to connect to server.")
        csocket.close()
        return

    if auth_required is True:
        print("[Client] Authentication required. Attempting to log in...")
        
        conn = upgrade_to_tls (csocket)
        
        conn.sendall(f'USER {username}\r\n'.encode())
        response = conn.recv(1024).decode()
        if response.startswith("331"):
            conn.sendall(f'PASS {password}\r\n'.encode())
            response = conn.recv(1024).decode()
            
            if response.startswith("230"):
                print(f"[Client] Logged in as {username}.")
                return conn
            elif response.startswith("530"):
                print("[Client] Login failed. Incorrect username or password.")
                conn.sendall(b'QUIT\r\n')
                conn.close()
                return None
        else:
            print("[Client] Failed to send username.")
            conn.sendall(b'QUIT\r\n')
            conn.close()
            return None
        
    else: 
        print("[Client] No authentication required")
        csocket.sendall(f'USER {username}\r\n'.encode())
        response = csocket.recv(1024).decode()
        if not response.startswith("331"):
            print("[Client] Failed to send username.")
            csocket.close()
            return None
        
        csocket.sendall(f'PASS {password}\r\n'.encode())
        response = csocket.recv(1024).decode()
        if not response.startswith("230"):
            print("[Client] Failed to log in. Incorrect username or password.")
            csocket.close()
            return None
        
        print(f"[Client] Logged in as {username}.")
        return csocket
        
def open_data_connection_to_server(server_ip, port):
    dsocket = socket.socket()
    try:
        dsocket.connect((server_ip, port))
        print("[Client] Data socket connected.")
    except socket.error as e:
        print(f"[Client] Failed to connect to data socket: {e}")
        return None
    
    return dsocket

def establish_pasv_connection(csocket):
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
    return open_data_connection_to_server(data_ip, data_port)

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

def establish_active_connection(csocket, data_port):
    # Create a socket to listen for incoming data connections from the server
    dsocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    dsocket.bind(('', 0))  
    dsocket.listen(1)

    # Get the local IP and port for the data connection
    local_ip = csocket.getsockname()[0]
    local_port = dsocket.getsockname()[1]

    # Format the PORT command with the local IP and port
    ip_parts = local_ip.split('.')
    p1 = data_port // 256
    p2 = data_port % 256
    port_command = ','.join(ip_parts + [str(p1), str(p2)])

    # Send the PORT command to the server
    command = f'PORT {port_command}\r\n'
    csocket.sendall(command.encode())
    response = csocket.recv(1024).decode()
    print("[Client] PORT response:", response)

    if not response.startswith("200"):
        print("[Client] Failed to enter active mode.")
        dsocket.close()
        return None

    # Accept the incoming connection from the server
    try:
        conn, addr = dsocket.accept()
        print(f"[Client] Active data connection established from {addr}.")
        return conn
    except socket.error as e:
        print(f"[Client] Failed to accept active data connection: {e}")
        return None
    finally:
        dsocket.close()


    