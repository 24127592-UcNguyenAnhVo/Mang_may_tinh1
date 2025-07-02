import socket
import os

def send_file_and_wait_for_reply(file_path, server_ip='127.0.0.1', port=9000):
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

send_file_and_wait_for_reply("D:\meHW\Computer network\socket\send\\test.txt")