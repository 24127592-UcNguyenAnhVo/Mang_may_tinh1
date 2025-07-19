from helper import*
import operations

class FTPClient:
    def __init__(self, server_ip='127.0.0.1', port=21):
        self.server_ip = server_ip
        self.port = port
        self.control_socket = None
        self.ssl_context = None
        self.current_dir = None
        self.is_connected = False
        self.mode = 0  # Default to active mode
    
    def connect(self, username=None, password=None):
        if not username:
            username = input("Enter username: ")
        if not password:
            password = input("Enter password: ")

        self.control_socket, self.ssl_context = establish_ftp_connection(self.server_ip, self.port, username, password)
        if not self.control_socket:
            print("[Client] Failed to connect to FTP server.")
            return False
        
        self.current_dir = operations.pwd_command(self.control_socket)
        self.is_connected = True
        return True
    
    def disconnect(self):
        if self.is_connected and self.control_socket:
            self.control_socket.sendall(b'QUIT\r\n')
            self.control_socket.close()
       
        self.is_connected = False
        self.control_socket = None
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()

    def ls_command(self):
        if not self.is_connected:
            print("[Client] Not connected to FTP server.")
            return None
        
        return operations.ls_command(self.control_socket, self.current_dir, self.ssl_context, self.server_ip)

    def cd_command(self, directory):
        if not self.is_connected:
            print("[Client] Not connected to FTP server.")
            return None
        result = operations.cd_command(self.control_socket, directory)
        if result:
            self.current_dir = directory
        return result

    def get_command(self, filename, local_path=None):
        if not self.is_connected:
            print("[Client] Not connected to FTP server.")
            return None
        return operations.get_command(self.control_socket, filename, local_path, self.server_ip)

    def put_command(self, local_file, remote_filename=None):
        if not self.is_connected:
            print("[Client] Not connected to FTP server.")
            return None
        return operations.put_command(self.control_socket, local_file, remote_filename, self.server_ip)

    def pwd_command(self):
        if not self.is_connected:
            print("[Client] Not connected to FTP server.")
            return None
        return operations.get_current_directory(self.control_socket)

def main():
    # Example: Connect to a remote FTP server
    # Replace '192.168.1.100' with the actual IP of your FTP server
    server_ip = input("Enter FTP server IP address (or press Enter for localhost): ").strip()
    if not server_ip:
        server_ip = '127.0.0.1'
    
    port = input("Enter FTP server port (or press Enter for default 21): ").strip()
    if not port:
        port = 21
    else:
        port = int(port)
    
    with FTPClient(server_ip, port) as ftp:
        if ftp.connect():
            print(f"[Client] Successfully connected to FTP server at {server_ip}:{port}")
            ftp.ls_command()
            # Add your FTP operations here
        else:
            print(f"[Client] Failed to establish FTP connection to {server_ip}:{port}")

if __name__ == "__main__":
    main()