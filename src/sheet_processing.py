import os
import re
import time

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from src.constants import *
from src.drive_processing import *


def authenticate_sheets():
    creds = None

    if os.path.exists(TOKEN):
        creds = Credentials.from_authorized_user_file(TOKEN, DOC_SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDS, DOC_SCOPES)
            creds = flow.run_local_server(port=8080)

    with open(TOKEN, "w") as token:
        token.write(creds.to_json())

    service = build("sheets", "v4", credentials=creds)

    return service


def create_disamb_sheet(service, title):
    spreadsheet = (
        service.spreadsheets()
        .create(
            body={
                "properties": {"title": title},
                "sheets": [
                    {"properties": {"title": KAL}},
                    {"properties": {"title": GAR}},
                    {"properties": {"title": LOK}},
                    {"properties": {"title": WAY}}
                    ]
            }
        )
        .execute()
    )

    spreadsheet_id = spreadsheet["spreadsheetId"]

    return spreadsheet_id


def upload_kalinago(service, spreadsheet_id, rows):
    service.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id,
        range=f"{KAL}!A1",
        valueInputOption="RAW",
        body={"values": rows},
    ).execute()

    return spreadsheet_id
