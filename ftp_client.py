from helper import*
import operations
import updownload
import subprocess

class FTPClient:
    def __init__(self, server_ip='127.0.0.1', port=21):
        self.server_ip = server_ip
        self.port = port
        self.control_socket = None
        self.ssl_context = None
        self.current_dir = None
        self.is_connected = False
        self.active_mode = True  # Default to active mode
        
        self.clamav_process = subprocess.Popen(['python3', 'clamav_agent.py'])
        time.sleep(0.5)
        if self.clamav_process.poll() is not None:
            raise RuntimeError("[Client] Failed to start ClamAV agent.")

    def connect(self, username=None, password=None):
        if not username:
            username = input("Enter username: ")
        if not password:
            password = input("Enter password: ")

        if not username:
            username = 'anonymous'
            password = 'anonymous@'

        self.control_socket, self.ssl_context = establish_ftp_connection(self.server_ip, self.port, username, password)
        if not self.control_socket:
            print("[Client] Failed to connect to FTP server.")
            return False
        
        operations.cd_command(self.control_socket, '/')
        self.current_dir = operations.pwd_command(self.control_socket)
        self.is_connected = True
        return True
    
    def disconnect(self):
        if self.is_connected and self.control_socket:
            try:
                # Send QUIT command and wait for response
                self.control_socket.sendall(b'QUIT\r\n')
                
                # Wait for server response to QUIT command
                try:
                    response = self.control_socket.recv(1024)
                    print(f"[Client] Server response to QUIT: {response.decode().strip()}")
                except:
                    pass  # Server might close connection immediately
                
                # If this is a TLS socket, properly close the TLS session
                if hasattr(self.control_socket, 'unwrap'):
                    try:
                        # Properly terminate TLS session
                        self.control_socket.unwrap()
                    except:
                        pass  # Ignore errors during TLS unwrap
                        
            except Exception as e:
                print(f"[Client] Error during disconnect: {e}")
            finally:
                # Close the underlying socket
                try:
                    self.control_socket.close()
                except:
                    pass
   
        self.is_connected = False
        self.control_socket = None
        if self.clamav_process:
            try:
                self.clamav_process.terminate()
                self.clamav_process.wait(timeout=5)  # Wait for clean shutdown
            except:
                try:
                    self.clamav_process.kill()  # Force kill if needed
                except:
                    pass
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()

    def ls_command(self):
        if not self.is_connected:
            print("[Client] Not connected to FTP server.")
            return None
        
        list = operations.ls_command(self.control_socket, self.current_dir, self.ssl_context)
        if list is None:
            print("[Client] Failed to retrieve directory listing.")
            return None
        print("[Client] Directory listing:")
        for item in list:
            print(f"  {item}")
        return list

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
    
    def put_command(self, local_file, remote_filename=None):
        if not self.is_connected:
            print("[Client] Not connected to FTP server.")
            return None
        return updownload.put_command(self.control_socket, local_file, remote_filename, self.ssl_context, active= self.active_mode)

    def get_command(self, filename, local_path=None):
        if not self.is_connected:
            print("[Client] Not connected to FTP server.")
            return None
        return updownload.get_command(self.control_socket, filename, local_path, self.ssl_context, active= self.active_mode)
    
    def mput_command(self, local_files):
        if not self.is_connected:
            print("[Client] Not connected to FTP server.")
            return None
        return updownload.mput_command(self.control_socket, local_files, context = self.ssl_context, active= self.active_mode)
    
    def mget_command(self, filenames, local_path=None):
        if not self.is_connected:
            print("[Client] Not connected to FTP server.")
            return None
        return updownload.mget_command(self.control_socket, filenames, local_path, context = self.ssl_context, active= self.active_mode)
    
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
    
    ftp = FTPClient(server_ip, port)
    if ftp.connect():
        print(f"[Client] Successfully connected to FTP server at {server_ip}:{port}")
        #ftp.put_command('send/teet.txt', 'downloaded_tete.txt')
        #ftp.get_command('tete.txt', 'downloaded_tete.txt')
        #ftp.mput_command(['send/teet.txt', 'downloaded_tete.txt'])
        ftp.mget_command(['tete.txt', 'downloaded_tete.txt'])
    else:
        print(f"[Client] Failed to establish FTP connection to {server_ip}:{port}")

if __name__ == "__main__":
    main()