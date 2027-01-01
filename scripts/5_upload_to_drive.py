from google.cloud import storage

from src.constants import *
from src.drive_uploading import *


def main():
    storage_client = storage.Client(project=PROJ_ID)
    parent_id = get_folder_id(PARENT_FOLDER_ID)

    service = authenticate()

    upload_files_from_bucket(
        storage_client,
        BUCKET, BUCKET_RECON_FOLDER,
        service,
        GDRIVE_UPLOAD_FOLDER, parent_id
        )


if __name__ == "__main__":
    main()
