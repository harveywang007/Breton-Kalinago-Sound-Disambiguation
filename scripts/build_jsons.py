from google.cloud import documentai
from google.cloud.documentai_toolbox import document

from src.constants import *
from src.splitting import create_folder
from src.building import *


def main():
    mapping = {
        "URI 1": "1654 - Boyer - Véritable relation - Dict",
        "URI 2": "1655 - Pelleprat - Introduction à la langue des galibis",
        "URI 3": "Biet - Voyage de la France equinoxiale en lisle de Cayenne",
        "URI 4": "Carib Grammar - Dict",
        "URI 5": "Dictionaire caraibe-francois - Dict",
        "URI 6": "Dictionaire francois-caraibe - Dict",
        "URI 7": "Grammaire caraibe - Catéchisme",
        "URI 8": "Grammaire caraibe - Chanson",
        "URI 9": "Grammaire caraibe - Grammaire",
        "URI 10": "Grammaire caraibe - Introduction",
        "URI 11": "Grammaire caraibe - Lettre",
        "URI 12": "La langue arawak de Guyane - Lokono",
        "URI 13": "A Carib Dictionary - Dict",
        "URI 14": "Wayuu Dictionary - Wayuu"
    }

    create_folder(JSON_FOLDER)

    for uri in mapping:
        built_json = build_jsons(BUCKET, uri)


        save_to_json(built_json, JSON_FOLDER, mapping[uri] + JSON_SUFFIX)


def build_jsons(bucket, input_folder):
    wrapped_doc = document.Document.from_gcs(
        gcs_bucket_name=bucket,
        gcs_prefix=input_folder
    )

    return wrapped_doc.to_merged_documentai_document()


def save_to_json(merged_document, output_folder, file_name):
    with open(output_folder + file_name, "w") as f:
        f.write(documentai.Document.to_json(merged_document))


if __name__ == "__main__":
    main()
