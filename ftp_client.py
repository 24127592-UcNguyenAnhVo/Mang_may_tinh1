import socket
import os
import ssl
import time
import threading

def send_to_scan(file_path, server_ip='127.0.0.1', port=9000):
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

def check_ftp_auth_required(server_ip, port=21, username = 'anonymous'):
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
    
def authenticate_ftp(csocket):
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
        return csocket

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

def get_control_socket(server_ip, port, username, password = 'anonymous'):
    auth_required = check_ftp_auth_required(server_ip, port, username)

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
        
        conn = authenticate_ftp(csocket)
        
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
        
def get_data_socket(server_ip, port):
    dsocket = socket.socket()
    try:
        dsocket.connect((server_ip, port))
        print("[Client] Data socket connected.")
    except socket.error as e:
        print(f"[Client] Failed to connect to data socket: {e}")
        return None
    
    return dsocket

def connect_to_ftp(server_ip='127.0.0.1'):
    username = input("Enter username: ")
    password = input("Enter password: ")
    control_socket = get_control_socket(server_ip, 21, username, password)
    if not control_socket:
        print("[Client] Failed to connect to FTP server.")
        return None
    
    control_socket.sendall(b'PASV\r\n')
    response = control_socket.recv(1024).decode()
    print("[Client] PASV response:", response)

    if not response.startswith("227"):
        print("[Client] Failed to enter passive mode.")
        control_socket.close()

    data_port = int(response.split('(')[1].split(',')[-2]) * 256 + int(response.split('(')[1].split(',')[-1].split(')')[0])
    print(f"[Client] Data port: {data_port}")
    data_socket = get_data_socket(server_ip, data_port)
    if not data_socket:
        print("[Client] Failed to connect to data socket.")
        control_socket.close()

    control_socket.sendall(b'QUIT\r\n')

    control_socket.close()
    data_socket.close()


connect_to_ftp()

    
