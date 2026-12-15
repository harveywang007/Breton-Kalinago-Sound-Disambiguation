from google.cloud import storage

from src.constants import *
from src.drive_uploading import *


def main():
    storage_client = storage.Client(project=PROJ_ID)

    service = authenticate()

    upload_files_from_bucket(
        storage_client,
        BUCKET, BUCKET_RECON_FOLDER,
        service,
        GDRIVE_UPLOAD_FOLDER, GDRIVE_PARENT
        )


if __name__ == "__main__":
    main()
