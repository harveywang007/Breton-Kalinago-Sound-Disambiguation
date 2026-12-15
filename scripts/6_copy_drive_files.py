from google.cloud import storage

from src.constants import *
from src.drive_uploading import *


def main():
    service = authenticate()

    copy_folder(service, GDRIVE_UPLOAD_FOLDER[:-1], GDRIVE_FOLDER_COPY, GDRIVE_PARENT)


if __name__ == "__main__":
    main()
