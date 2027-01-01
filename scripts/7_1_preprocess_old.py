from src.constants import *
from src.drive_preprocessing import *


def main():
    # The placeholder IDs will be replaced.
    # Due to time contrainsts, the books were preprocessed individually by running the script multiple times.
    seventeenth_cent = {
        "1654 - Boyer - Véritable relation - Dict": "ID 1",
        "1655 - Pelleprat - Introduction à la langue des galibis": "ID 2",
        "Biet - Voyage de la France equinoxiale en lisle de Cayenne": "ID 3",
        "Dictionaire caraibe-francois - Dict": "ID 4",
        "Dictionaire francois-caraibe - Dict": "ID 5" # Because this one kept timing out, this was split into 2 documents and processed separately.
    }

    service = authenticate()

    for book_name, id in seventeenth_cent.items():
        preprocess_old(service, book_name, id)


if __name__ == "__main__":
    main()
