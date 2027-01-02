import re

from src.constants import *


def split_kalinago_text(service, doc_name, doc_id):
    print(f"Splitting Kalinago text for {doc_name}")

    doc = service.documents().get(documentId=doc_id).execute()
    body_content = doc.get("body", {}).get("content", [])

    rows = []
    rows = extract_bold_entries(body_content, rows)

    print("Done.")



def extract_bold_entries(content, rows):
    for item in content:
        if "paragraph" in item:
            bold = []
            unbold = []
            is_first_bold = True

            for elem in item["paragraph"].get("elements", []):
                text_run = elem.get("textRun")

                if not text_run:
                    continue

                content = text_run.get("content", "")
                is_bold = text_run.get("textStyle", {}).get("bold", False)

                if is_first_bold and is_bold:
                    bold.append(content)
                elif is_first_bold and not is_bold:
                    is_first_bold = False
                    unbold.append(content)
                else:
                    unbold.append(content)

            if not bold:
                continue

            bold_text = "".join(bold).strip()
            first_segment = bold_text.split(",", 1)[0].strip()

            one_word_pattern = re.compile(r"^[^\s,;:.!?]+$", re.UNICODE)
            if not one_word_pattern.match(first_segment):
                continue

            definition = "".join(unbold).lstrip(" ,;\t").strip()

            rows.append([first_segment, first_segment, definition])

    return rows
