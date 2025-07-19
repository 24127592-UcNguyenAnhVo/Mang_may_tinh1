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
    
def list_directory(csocket, directory):
    csocket.sendall(b'LIST\r\n')
    response = csocket.recv(4096).decode()
    if response:
        print("[Client] Directory listing:")
        print(response)
    else:
        print("[Client] Failed to list directory.")