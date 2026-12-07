import json
import re

from src.constants import *
from src.splitting import create_folder


def get_documents(storage_client, bucket_name, bucket_folder):
    bucket = storage_client.bucket(bucket_name)
    blobs = bucket.list_blobs(prefix=bucket_folder)

    documents = {}

    for blob in blobs:
        if blob.name.endswith(JSON_SUFFIX):
            print(f"Fetching {blob.name}...")

            file_names = blob.name.split('/')

            if len(file_names) >= 2:
                doc_name = file_names[-2]

                if doc_name not in documents:
                    documents[doc_name] = []

                documents[doc_name].append(blob)

                print(f"Created {doc_name} with {len(documents[doc_name])} shards.")

    return documents


def build_documents(documents, download=False):
    for doc_id, shards in documents.items():
        print(f"Processing {doc_id} with {len(shards)} shards...")

        shards.sort(key=sort_number)

        full_text = ""
        for shard_blob in shards:
            json_data = json.loads(shard_blob.download_as_text())
            full_text += json_data.get("text", "")

        print(f"{doc_id} reassembled.")

        if download:
            download_text(TRANSCRIPT_FOLDER, doc_id, full_text)

        upload_google_drive(doc_id, full_text)


def sort_number(blob):
    splitted = re.split(r'(\d+)', blob.name)

    return [int(text) if text.isdigit() else text.lower()
            for text in splitted]


def download_text(directory, filename, text):
    create_folder(directory)

    output_path = f"{directory}/{filename}{TXT_SUFFIX}"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"Saved locally to {output_path}.")
