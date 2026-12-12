from google.cloud import storage

from src.constants import *
from src.drive_uploading import *


def main():
    storage_client = storage.Client(project=PROJ_ID)

    creds = authenticate()

    upload_files_from_bucket(storage_client, BUCKET, BUCKET_RECON_FOLDER, creds)


if __name__ == "__main__":
    main()
