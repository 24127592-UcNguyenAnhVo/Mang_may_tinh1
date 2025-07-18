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
    
