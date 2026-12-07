import os

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaInMemoryUpload
from google.cloud import storage

from src.constants import *


def authenticate():
    creds = None

    if os.path.exists(TOKEN):
        creds = Credentials.from_authorized_user_file(TOKEN, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDS, SCOPES)
            creds = flow.run_local_server(port=8080)

    with open(TOKEN, "w") as token:
        token.write(creds.to_json())

    return creds


def check_existence(service, path):
    query = None

    if path == GDRIVE_UPLOAD_FOLDER[:-1]:
        query = f"name = '{path}' and mimeType = '{FOLDER_MIME}' and trashed = false"
    else:
        query = f"name = '{path}' and mimeType = '{PDF_MIME}' and trashed = false"

    results = service.files().list(q=query, spaces="drive", fields="files(id, name)").execute()
    items = results.get("files", [])

    if not items:
        print("Not found!")

        return False, None
    else:
        print("Found!")

        return True, items[0].get("id")


def upload_folder(service):
    existence, id = check_existence(service, GDRIVE_UPLOAD_FOLDER[:-1])

    if not existence:
        print("The folder doesn't exists. A folder will be created.")

        folder_metadata = {
            "name": GDRIVE_UPLOAD_FOLDER[:-1],
            "mimeType": f"{FOLDER_MIME}"
        }

        folder = service.files().create(body=folder_metadata, fields='id').execute()

        return folder.get("id")
    else:
        print("The folder already exists. The folder will be used.")

        return id


def upload_google_drive(filename, text):
    drive_creds = authenticate()
    service = build("drive", "v3", credentials=drive_creds)

    folder_id = upload_folder(service)

    file_metadata = {
        "name": filename,
        "parents": [folder_id],
        "mimeType": DOCS_MIME
    }
    media = MediaInMemoryUpload(text.encode("utf-8"), mimetype=TXT_MIME)

    _ = service.files().create(
        body=file_metadata,
        media_body=media,
        fields='id'
    ).execute()

    print(f"Uploaded {filename}.txt to Google Drive.")


def delete_bucket(bucket_name):
    """Deletes a bucket. The bucket must be empty."""
    # bucket_name = "your-bucket-name"

    storage_client = storage.Client()

    bucket = storage_client.get_bucket(bucket_name)
    bucket.delete()

    print(f"Bucket {bucket.name} deleted")
