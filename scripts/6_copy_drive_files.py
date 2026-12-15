from google.cloud import storage

from src.constants import *
from src.drive_uploading import *


def main():
    parent_id = get_folder_id(PARENT_FOLDER_ID)

    service = authenticate()

    copy_folder(service, GDRIVE_UPLOAD_FOLDER[:-1], GDRIVE_FOLDER_COPY, parent_id)


if __name__ == "__main__":
    main()
