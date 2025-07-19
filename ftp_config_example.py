# FTP Server Configuration Examples
# Copy this file to ftp_config.py and modify as needed

# Example configurations for different FTP servers
FTP_SERVERS = {
    "local": {
        "host": "127.0.0.1",
        "port": 21,
        "username": "anonymous",
        "password": "anonymous"
    },
    
    "remote_server": {
        "host": "192.168.1.100",  # Replace with your server's IP
        "port": 21,
        "username": "your_username",
        "password": "your_password"
    },
    
    "secure_server": {
        "host": "ftp.example.com",  # Replace with your server's domain/IP
        "port": 990,  # FTPS port
        "username": "your_username", 
        "password": "your_password"
    }
}

# Network configuration
NETWORK_SETTINGS = {
    "timeout": 30,  # Connection timeout in seconds
    "active_mode": True,  # Use active mode by default (False for passive mode)
    "buffer_size": 4096  # Buffer size for file transfers
}

# Usage example:
# from ftp_config import FTP_SERVERS
# from ftp_client import FTPClient
# 
# config = FTP_SERVERS["remote_server"]
# with FTPClient(config["host"], config["port"]) as ftp:
#     if ftp.connect(config["username"], config["password"]):
#         # Your FTP operations here
#         pass
