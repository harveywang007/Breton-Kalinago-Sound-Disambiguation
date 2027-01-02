from src.constants import *
from src.drive_uploading import save_id
from src.drive_preprocessing import authenticate
from src.drive_processing import *
from src.sheet_processing import *


def main():
    docs_service = authenticate()
    sheets_service = authenticate_sheets()

    rows = split_kalinago_text(docs_service, doc_name, doc_id) # The document name and ID are added in later.

    spreadsheet_id = create_disamb_sheet(sheets_service, DISAMB_SHEET)
    upload_kalinago(sheets_service, spreadsheet_id, rows)

    save_id(spreadsheet_id)


if __name__ == "__main__":
    main()
