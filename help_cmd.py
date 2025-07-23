#Write guide for the FTP client commands

def cwd_command():
    print("Change working directory to a specified subdirectory on the FTP server.") 
    print("Write the name of the subdirectory you want to change to.")
    print("Type: [directory_name]")

def ls_command():
    print("Leave the input empty to list the files in the current directory on the FTP server.")
    print("Specify a directory in current directory to list its contents.")
    print("Type: [directory_name]")

def get_command():
    print("Download a file from the FTP server to the local machine.")
    print("Specify the filename in working directory on the server and optionally a local path to save it.")
    print("If no local path is specified, the file will be saved in a 'downloads' directory.")
    print("Type: <filename> [local_path]")

def put_command():
    print("Upload a file from the local machine to the FTP server.")
    print("Specify the local file path and optionally a filename to save it as on the server.")
    print("If no filename is specified, the original name will be used.")
    print("Type: <local_file_path> [remote_filename]")

def delete_command():
    print("Delete a file from the FTP server.")
    print("Specify the filename in the current directory on the server.")
    print("Type: [filename]")

def rmdir_command():
    print("Remove a directory from the FTP server.")
    print("Specify the directory name in the current directory on the server.")
    print("Type: [directory_name]")

def mkdir_command():
    print("Create a new directory on the FTP server.")
    print("Specify the name of the new directory.")
    print("Type: [directory_name]")

def mput_command():
    print("Upload multiple files from the local machine to the FTP server.")
    print("You will be prompted to confirm the upload operation.")
    print("Specify the local file paths to upload.")
    print("Type: <local_file_path1> <local_file_path2> ...")

def mget_command():
    print("Download multiple files from the FTP server to the local machine.")
    print("You will be prompted to confirm the download operation.")
    print("Specify the remote file paths to download.")
    print("Type: <remote_file_path1> <remote_file_path2> ...")

def transfer_mode():
    print("Set the transfer mode for file transfers.")
    print("Type 'I' for binary mode or 'A' for ASCII mode.")
    print("Type: [mode]")
