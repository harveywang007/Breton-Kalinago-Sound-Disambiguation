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
        creds = Credentials.from_authorized_user_file(TOKEN, DRIVE_SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDS, DRIVE_SCOPES)
            creds = flow.run_local_server(port=8080)

    with open(TOKEN, "w") as token:
        token.write(creds.to_json())

    service = build("drive", "v3", credentials=creds)

    return service


def get_folder_id(id_path):
    with open(id_path, "r", encoding="utf-8") as file:
        return file.read()


def upload_files_from_bucket(
        storage_client,
        bucket_name, input_subbucket,
        service,
        folder_name, parent_id,
    ):
    blobs = storage_client.list_blobs(bucket_name, prefix=input_subbucket)

    for blob in blobs:
        file_name = blob.name[len(input_subbucket):].split("/")[-1]

        blob.reload()
        mime_type = blob.content_type

        file_stream = io.BytesIO()
        blob.download_to_file(file_stream)
        file_stream.seek(0)

        upload_google_drive(
            service,
            file_name, mime_type,
            folder_name, parent_id,
            file_stream
            )


def upload_google_drive(
        service,
        file_name, mime_type,
        folder_name, parent_id,
        file_stream):
    folder_id = upload_folder(service, folder_name, parent_id)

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

    print(f"Uploaded {file_name} to Google Drive.")


def copy_folder(service, folder_path, new_folder, parent_id):
    existence, id_to_copy = check_existence(service, folder_path)
    if not existence:
        raise ValueError("This folder does not exist, so it can't be copied.")

    new_folder_id = upload_folder(service, new_folder, parent_id)
    save_id(new_folder_id)

    page_token = None
    query = f"'{id_to_copy}' in parents and trashed = false"

    while True:
        response = service.files().list(
            q=query,
            fields='nextPageToken, files(id, name, mimeType)',
            pageToken=page_token,
            supportsAllDrives=False,
            includeItemsFromAllDrives=False
        ).execute()

        for item in response.get('files', []):
            file_metadata = {
                'name': item['name'],
                'parents': [new_folder_id]
            }

            service.files().copy(
                fileId=item['id'],
                body=file_metadata,
                supportsAllDrives=False
            ).execute()

        page_token = response.get('nextPageToken')
        if not page_token:
            break

    print("The files have finished copying!")

    return new_folder_id


def upload_folder(service, folder_name, parent_id):
    existence, id = check_existence(service, folder_name[:-1])

    if not existence:
        print("The folder doesn't exists. A folder will be created.")

        folder_metadata = {
            "name": folder_name[:-1],
            "mimeType": FOLDER_MIME,
            "parents": [parent_id]
        }

        folder = service.files().create(body=folder_metadata, fields='id').execute()

        return folder.get("id")
    else:
        print("The folder already exists. The folder will be used.")

        return id


def check_existence(service, path):
    query = f"name = '{path}' and mimeType = '{FOLDER_MIME}' and trashed = false"

    results = service.files().list(q=query, spaces="drive", fields="files(id, name)").execute()
    items = results.get("files", [])

    if not items:
        print("Not found!")

        return False, None
    else:
        print("Found!")

        return True, items[0].get("id")


def save_id(folder_id):
    with open(COPIED_FOLDER_ID, "w", encoding="utf-8") as file:
        file.write(folder_id)
