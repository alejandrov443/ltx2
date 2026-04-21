import os
import time
import shutil
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import paramiko

# ===== CONFIG =====
WATCH_FOLDER = r"C:\LTX-2-OPTIMIZED"
ARCHIVE_FOLDER = r"C:\LTX-2-OPTIMIZED\oldervideos"

VPS_HOST = "173.212.252.7"
VPS_PORT = 22
VPS_USER = "root"
VPS_PASSWORD = "yScZN8gEFbkzGzxV"
REMOTE_FOLDER = "/root/videos"

CHECK_INTERVAL = 1  # seconds to check file size stability
# ==================

os.makedirs(ARCHIVE_FOLDER, exist_ok=True)

class MP4Handler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return

        if not event.src_path.endswith(".mp4"):
            return

        filename = os.path.basename(event.src_path)
        print(f"[+] Detected new file: {filename}")

        self.wait_for_complete(event.src_path)
        if self.upload_file(event.src_path):
            self.archive_file(event.src_path)

    def wait_for_complete(self, path):
        """Wait until file size stops changing (fully written)."""
        previous_size = -1
        while True:
            try:
                current_size = os.path.getsize(path)
            except FileNotFoundError:
                return  # file deleted/moved

            if current_size == previous_size:
                break
            previous_size = current_size
            time.sleep(CHECK_INTERVAL)

    def upload_file(self, local_path):
        try:
            transport = paramiko.Transport((VPS_HOST, VPS_PORT))
            transport.connect(username=VPS_USER, password=VPS_PASSWORD)
            sftp = paramiko.SFTPClient.from_transport(transport)

            filename = os.path.basename(local_path)
            remote_path = f"{REMOTE_FOLDER}/{filename}"

            print(f"[→] Uploading {filename} to VPS...")
            sftp.put(local_path, remote_path)

            sftp.close()
            transport.close()

            print(f"[✔] Uploaded {filename} successfully!")
            return True
        except Exception as e:
            print(f"[✖] Upload failed for {local_path}: {e}")
            return False

    def archive_file(self, local_path):
        filename = os.path.basename(local_path)
        archive_path = os.path.join(ARCHIVE_FOLDER, filename)
        shutil.move(local_path, archive_path)
        print(f"[→] Moved {filename} to archive.")

def main():
    event_handler = MP4Handler()
    observer = Observer()
    observer.schedule(event_handler, WATCH_FOLDER, recursive=False)
    observer.start()
    print(f"[INFO] Watching '{WATCH_FOLDER}' for new MP4 files...")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        print("[INFO] Stopped watching.")

    observer.join()

if __name__ == "__main__":
    main()