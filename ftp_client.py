from helper import*
import operations

class FTPClient:
    def __init__(self, server_ip='127.0.0.1', port=21):
        self.server_ip = server_ip
        self.port = port
        self.control_socket = None
        self.current_dir = None
        self.is_connected = False
        self.mode = 0  # Default to active mode
    
    def connect(self, username=None, password=None):
        if not username:
            username = input("Enter username: ")
        if not password:
            password = input("Enter password: ")

        self.control_socket = establish_ftp_connection(self.server_ip, self.port, username, password)
        if not self.control_socket:
            print("[Client] Failed to connect to FTP server.")
            return False
        
        self.current_dir = operations.get_current_directory(self.control_socket)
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
        
        return operations.ls_command(self.control_socket, self.current_dir)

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
        return operations.get_command(self.control_socket, filename, local_path)

    def put_command(self, local_file, remote_filename=None):
        if not self.is_connected:
            print("[Client] Not connected to FTP server.")
            return None
        return operations.put_command(self.control_socket, local_file, remote_filename)

    def pwd_command(self):
        if not self.is_connected:
            print("[Client] Not connected to FTP server.")
            return None
        return operations.get_current_directory(self.control_socket)

def main():
    with FTPClient() as ftp:
        if ftp.connect():
            print("[Client] Successfully connected to FTP server.")
            ftp.ls_command()
            # Add your FTP operations here
        else:
            print("[Client] Failed to establish FTP connection.")

if __name__ == "__main__":
    main()