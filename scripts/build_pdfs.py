from src.constants import *
from src.building import *


def main():
    documents = get_documents(storage_client, BUCKET, BUCKET_OUTPUT_FOLDER)
    build_documents(documents, download=True)


if __name__ == "__main__":
    main()
