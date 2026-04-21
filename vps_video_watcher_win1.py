import os
import time
import shutil
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import paramiko

# ===== CONFIG =====
WATCH_FOLDER = r"C:\LTX-2-OPTIMIZED"
ARCHIVE_FOLDER = os.path.join(WATCH_FOLDER, "oldervideos")

VPS_HOST = "173.212.252.7"
VPS_PORT = 22
VPS_USER = "root"
VPS_PASSWORD = "yScZN8gEFbkzGzxV"
REMOTE_FOLDER = "/var/www/bitvid/wwwroot/ltxvideo"

CHECK_INTERVAL = 1  # seconds to check file size stability
# ==================

# Ensure archive folder exists
os.makedirs(ARCHIVE_FOLDER, exist_ok=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

class MP4Handler(FileSystemEventHandler):
    def __init__(self, sftp):
        self.sftp = sftp

    def on_created(self, event):
        if event.is_directory:
            logging.info(f"Skipping directory: {event.src_path}")
            return

        filename = os.path.basename(event.src_path)
        # Only process actual files ending with .mp4 OR starting with "output_"
        if not (filename.lower().endswith(".mp4") or filename.startswith("output_")):
            logging.info(f"Skipping non-MP4 file: {filename}")
            return

        logging.info(f"Detected new file: {filename}")
        self.process_file(event.src_path)

    def process_file(self, path):
        self.wait_for_complete(path)
        if self.upload_file(path):
            self.archive_file(path)

    def wait_for_complete(self, path):
        """Wait until file size stops changing (fully written)."""
        previous_size = -1
        while True:
            if not os.path.exists(path):
                logging.warning(f"File no longer exists: {path}")
                return
            current_size = os.path.getsize(path)
            if current_size == previous_size:
                break
            previous_size = current_size
            time.sleep(CHECK_INTERVAL)

    def upload_file(self, local_path):
        if not os.path.exists(local_path):
            logging.error(f"File not found for upload: {local_path}")
            return False
        try:
            filename = os.path.basename(local_path)
            remote_path = f"{REMOTE_FOLDER}/{filename}"
            logging.info(f"Uploading {filename} to VPS...")
            self.sftp.put(local_path, remote_path)
            logging.info(f"Uploaded {filename} successfully!")
            return True
        except Exception as e:
            logging.error(f"Upload failed for {local_path}: {e}")
            return False

    def archive_file(self, local_path):
        filename = os.path.basename(local_path)
        archive_path = os.path.join(ARCHIVE_FOLDER, filename)
        shutil.move(local_path, archive_path)
        logging.info(f"Moved {filename} to archive.")

def upload_existing_files(handler):
    """Upload all existing files in WATCH_FOLDER that are actual MP4s."""
    for filename in os.listdir(WATCH_FOLDER):
        local_path = os.path.join(WATCH_FOLDER, filename)
        if os.path.isdir(local_path):
            logging.info(f"Skipping directory: {filename}")
            continue
        if filename.lower().endswith(".mp4") or filename.startswith("output_"):
            logging.info(f"Processing existing file: {filename}")
            handler.process_file(local_path)
        else:
            logging.info(f"Skipping non-MP4 file: {filename}")

def main():
    observer = None
    transport = None
    sftp = None

    try:
        # Connect to VPS once and keep the SFTP session open
        transport = paramiko.Transport((VPS_HOST, VPS_PORT))
        transport.connect(username=VPS_USER, password=VPS_PASSWORD)
        sftp = paramiko.SFTPClient.from_transport(transport)
        logging.info("Connected to VPS.")

        handler = MP4Handler(sftp)

        # Upload existing files first
        upload_existing_files(handler)

        # Start watching folder for new files
        observer = Observer()
        observer.schedule(handler, WATCH_FOLDER, recursive=False)
        observer.start()
        logging.info(f"Watching '{WATCH_FOLDER}' for new MP4 files...")

        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logging.info("Stopping watcher...")

    except Exception as e:
        logging.error(f"Fatal error: {e}")

    finally:
        if observer:
            observer.stop()
            observer.join()
        if sftp:
            sftp.close()
        if transport:
            transport.close()
        logging.info("Disconnected from VPS. Exiting.")

if __name__ == "__main__":
    main()