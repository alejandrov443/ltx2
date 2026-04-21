import os
import shutil
import paramiko

WATCH_FOLDER = r"C:\LTX-2-OPTIMIZED"
ARCHIVE_FOLDER = os.path.join(WATCH_FOLDER, "oldervideos")

VPS_HOST = "173.212.252.7"
VPS_PORT = 22
VPS_USER = "root"
VPS_PASSWORD = "yScZN8gEFbkzGzxV"
REMOTE_FOLDER = "/var/"


def ensure_archive_folder():
    if not os.path.exists(ARCHIVE_FOLDER):
        os.makedirs(ARCHIVE_FOLDER)


def connect_sftp():
    transport = paramiko.Transport((VPS_HOST, VPS_PORT))
    transport.connect(username=VPS_USER, password=VPS_PASSWORD)
    sftp = paramiko.SFTPClient.from_transport(transport)
    return transport, sftp


def upload_videos():
    ensure_archive_folder()

    transport, sftp = connect_sftp()

    try:
        for file in os.listdir(WATCH_FOLDER):

            if not file.lower().endswith(".mp4"):
                continue

            local_path = os.path.join(WATCH_FOLDER, file)

            if not os.path.isfile(local_path):
                continue

            remote_path = f"{REMOTE_FOLDER}/{file}"

            print(f"Uploading {file}...")

            sftp.put(local_path, remote_path)

            print(f"Uploaded {file}")

            archive_path = os.path.join(ARCHIVE_FOLDER, file)

            shutil.move(local_path, archive_path)

            print(f"Moved {file} to archive")

    finally:
        sftp.close()
        transport.close()


if __name__ == "__main__":
    upload_videos()