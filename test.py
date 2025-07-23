import ssl
import socket

with socket.socket() as csocket:
    csocket.connect(('127.0.0.1', 21))
    reply = csocket.recv(1024)
    print(reply)
    csocket.sendall(b'AUTH TLS\r\n')
    reply = csocket.recv(1024)
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    csocket = context.wrap_socket(csocket)
    csocket.sendall(b'USER anonymous\r\n')
    reply = csocket.recv(1024)
    csocket.sendall(b'PASS anonymous\r\n')
    reply = csocket.recv(1024)

    csocket.sendall(b'PROT P\r\n')
    reply = csocket.recv(1024)

    listen_socket = socket.socket()
    listen_socket.bind(('',0))
    listen_socket.listen(1)

    local_ip = csocket.getsockname()[0]
    local_port = listen_socket.getsockname()[1]

    ip_part = local_ip.split('.')
    p1 = local_port//256
    p2 = local_port%256

    command = ','.join(ip_part + [str(p1), str(p2)])

    csocket.sendall(f'PORT {command}\r\n'.encode())
    response = csocket.recv(1024).decode()
    csocket.sendall(b'RETR teet.txt\r\n')
    response = csocket.recv(1024).decode()

    server_ip = csocket.getpeername()[0]
    dsocket, add = listen_socket.accept()
    session = csocket.session
    dsocket = context.wrap_socket(dsocket, server_hostname=server_ip, session = session)
    while True:
        data = dsocket.recv(4096)
        if not data:
            break
        print(data.decode(), end='')

    listen_socket.close()
    dsocket.close()
    csocket.sendall(b'QUIT\r\n')
    csocket.close()
