from src.constants import *


def main():
    service = authenticate()

    split_doc_text()

    create_dict_sheet()
    create_disamb_sheet()

    upload_to_sheet()


if __name__ == "__main__":
    main()
