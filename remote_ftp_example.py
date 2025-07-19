#!/usr/bin/env python3
"""
Example script for connecting to an FTP server on a remote device.

Usage examples:
1. Connect to a remote server: python remote_ftp_example.py
2. Connect to localhost: python remote_ftp_example.py --host 127.0.0.1
"""

from ftp_client import FTPClient
import argparse

def main():
    parser = argparse.ArgumentParser(description='Connect to FTP server on remote device')
    parser.add_argument('--host', default=None, help='FTP server IP address')
    parser.add_argument('--port', type=int, default=21, help='FTP server port (default: 21)')
    parser.add_argument('--username', default=None, help='Username for authentication')
    parser.add_argument('--password', default=None, help='Password for authentication')
    
    args = parser.parse_args()
    
    # Get server details if not provided
    if args.host is None:
        args.host = input("Enter FTP server IP address: ").strip()
        if not args.host:
            print("Error: Server IP address is required")
            return
    
    print(f"Connecting to FTP server at {args.host}:{args.port}")
    
    # Create FTP client and connect
    with FTPClient(args.host, args.port) as ftp:
        if ftp.connect(args.username, args.password):
            print(f"✓ Successfully connected to FTP server at {args.host}:{args.port}")
            
            # Show current directory
            current_dir = ftp.pwd_command()
            if current_dir:
                print(f"Current directory: {current_dir}")
            
            # List files in current directory
            print("\nFiles and directories:")
            files = ftp.ls_command()
            if files:
                for file_info in files:
                    print(f"  {file_info}")
            
            # Interactive command loop
            print("\nInteractive FTP client. Available commands:")
            print("  ls - List files")
            print("  cd <directory> - Change directory")
            print("  pwd - Show current directory")
            print("  get <filename> - Download file")
            print("  put <local_file> - Upload file")
            print("  quit - Exit")
            
            while True:
                try:
                    command = input("\nftp> ").strip().split()
                    if not command:
                        continue
                    
                    cmd = command[0].lower()
                    
                    if cmd == 'quit' or cmd == 'exit':
                        break
                    elif cmd == 'ls':
                        files = ftp.ls_command()
                        if files:
                            for file_info in files:
                                print(file_info)
                    elif cmd == 'pwd':
                        current_dir = ftp.pwd_command()
                        if current_dir:
                            print(f"Current directory: {current_dir}")
                    elif cmd == 'cd' and len(command) > 1:
                        ftp.cd_command(command[1])
                    elif cmd == 'get' and len(command) > 1:
                        ftp.get_command(command[1])
                    elif cmd == 'put' and len(command) > 1:
                        ftp.put_command(command[1])
                    else:
                        print("Invalid command or missing arguments")
                        
                except KeyboardInterrupt:
                    print("\nExiting...")
                    break
                except Exception as e:
                    print(f"Error: {e}")
        else:
            print(f"✗ Failed to establish FTP connection to {args.host}:{args.port}")

if __name__ == "__main__":
    main()
