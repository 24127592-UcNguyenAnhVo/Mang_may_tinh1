from helper import*
from operations import*

class FTPClient:
    def __init__(self, server_ip='127.0.0.1', port=21):
        self.server_ip = server_ip
        self.port = port
        self.control_socket = None
        self.data_socket = None
        self.current_dir = None
        self.is_connected = False
    
    def connect(self, username=None, password=None):
        if not username:
            username = input("Enter username: ")
        if not password:
            password = input("Enter password: ")

        self.control_socket = establish_ftp_connection(self.server_ip, self.port, username, password)
        if not self.control_socket:
            print("[Client] Failed to connect to FTP server.")
            return False
        
        
        self.data_socket = establish_pasv_connection(self.control_socket)
        if not self.data_socket:
            print("[Client] Failed to connect to data socket.")
            self.control_socket.close()
            return False
        
        self.current_dir = get_current_directory(self.control_socket)
        self.is_connected = True
        return True
    
    def disconnect(self):
        if self.is_connected and self.control_socket:
            self.control_socket.sendall(b'QUIT\r\n')
            self.control_socket.close()
        
        if self.data_socket:
            self.data_socket.close()
        
        self.is_connected = False
        self.control_socket = None
        self.data_socket = None
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()

def main():
    with FTPClient() as ftp:
        if ftp.connect():
            print("[Client] Successfully connected to FTP server.")
            # Add your FTP operations here
        else:
            print("[Client] Failed to establish FTP connection.")

if __name__ == "__main__":
    main()