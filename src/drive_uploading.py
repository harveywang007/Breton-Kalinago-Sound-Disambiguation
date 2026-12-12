import os
import io

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload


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


def upload_files_from_bucket(storage_client, bucket_name, input_subbucket, creds):
    blobs = storage_client.list_blobs(bucket_name, prefix=input_subbucket)

    for blob in blobs:
        file_name = blob.name[len(input_subbucket):].split("/")[-1]

        blob.reload()
        mime_type = blob.content_type

        file_stream = io.BytesIO()
        blob.download_to_file(file_stream)
        file_stream.seek(0)

        upload_google_drive(creds, file_name, mime_type, file_stream)


def upload_google_drive(drive_creds, file_name, mime_type, file_stream):
    service = build("drive", "v3", credentials=drive_creds)

    folder_id = upload_folder(service)

    file_metadata = {
        "name": file_name,
        "parents": [folder_id],
        "mimeType": DOCS_MIME
    }
    media = MediaIoBaseUpload(fd=file_stream, mimetype=mime_type)

    _ = service.files().create(
        body=file_metadata,
        media_body=media,
        fields='id'
    ).execute()

    print(f"Uploaded {file_name}.txt to Google Drive.")


def upload_folder(service):
    existence, id = check_existence(service, GDRIVE_UPLOAD_FOLDER[:-1])

    if not existence:
        print("The folder doesn't exists. A folder will be created.")

        folder_metadata = {
            "name": GDRIVE_UPLOAD_FOLDER[:-1],
            "mimeType": f"{FOLDER_MIME}",
            "parents": [GDRIVE_PARENT]
        }

        folder = service.files().create(body=folder_metadata, fields='id').execute()

        return folder.get("id")
    else:
        print("The folder already exists. The folder will be used.")

        return id


def check_existence(service, path):
    query = None

    if path == GDRIVE_UPLOAD_FOLDER[:-1]:
        query = f"name = '{path}' and mimeType = '{FOLDER_MIME}' and trashed = false"

    results = service.files().list(q=query, spaces="drive", fields="files(id, name)").execute()
    items = results.get("files", [])

    if not items:
        print("Not found!")

        return False, None
    else:
        print("Found!")

        return True, items[0].get("id")
