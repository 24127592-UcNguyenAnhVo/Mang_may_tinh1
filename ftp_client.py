import socket
import os
import ssl

def send_to_scan(file_path, server_ip='127.0.0.1', port=9000):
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
    print("[Client] Server says:", reply.decode())

    client.close()

def check_ftp_auth_required(server_ip, port=21, username = 'anonymous'):
    client = socket.socket()
    client.connect((server_ip, port))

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

def connect_to_server(server_ip, port, username = 'anonymous', password = 'anonymous'):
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
                print("[Client] Login successful.")
                #send_to_scan('test.txt', server_ip, 9000)
        conn.sendall(b'QUIT\r\n')
        conn.close()
    else: 
        print("[Client] No authentication required, sending file...")
        csocket.sendall(b'PASS anonymous\r\n')
        print("[Client] Already authenticated, sending file...")
        #send_to_scan('test.txt', server_ip, 9000)
        csocket.sendall(b'QUIT\r\n')
        csocket.close()
        

    
connect_to_server('127.0.0.1', 21, 'nth', '0942430253')