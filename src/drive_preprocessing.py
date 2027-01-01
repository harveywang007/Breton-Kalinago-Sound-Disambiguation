import os
import re
import time

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from src.constants import *


def authenticate():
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

    service = build("docs", "v1", credentials=creds)

    return service


def preprocess_old(service, doc_name, doc_id):
    print(f"Processing {doc_name}")

    doc = service.documents().get(documentId=doc_id).execute()

    requests = build_requests_old(doc)

    if requests:
        run_batch_in_chunks(service, doc_id, requests)
    else:
        raise ValueError("There are no requests!")

    print("Done.")


def build_requests_old(doc):
    chars_to_remove = "[0-9⁰¹²³⁴⁵⁶⁷⁸⁹*°]"

    body_content = doc.get("body", {}).get("content", [])

    paragraphs = get_paragraphs(body_content)
    last_ind = get_last_ind(body_content)

    paragraph_info = simulate_cleaned_text(chars_to_remove, paragraphs)
    delete_intervals, kept_lines = make_decisions(paragraph_info, last_ind, chars_to_remove)

    requests = merge_kept_lines(kept_lines, last_ind)

    merged_deletes = merge_intervals(delete_intervals)

    timed_requests = []
    for start, end in merged_deletes:
        timed_requests.append({
            "sort_key": start,
            "req": {
                "deleteContentRange": {
                    "range": {"startIndex": start, "endIndex": end}
                }
            },
        })

    timed_requests.extend(requests)

    timed_requests.sort(key=lambda item: item["sort_key"], reverse=True)
    return [item["req"] for item in timed_requests]


def get_paragraphs(body_content):
    paragraphs = []

    for item in body_content:
        if "paragraph" in item:
            paragraphs.append(item["paragraph"])

    if not paragraphs:
        raise ValueError("There aren't any paragraphs in here!")

    return paragraphs


def get_last_ind(body_content):
    last_ind = 0

    for item in body_content:
        if "endIndex" in item:
            last_ind = max(item.get("endIndex", 0), last_ind)

    return last_ind


def simulate_cleaned_text(chars_to_remove, paragraphs):
    para_info = []

    for para in paragraphs:
        parts = extract_paragraph_text(para)

        if not parts:
            continue

        start = parts[0][1]
        end = parts[-1][2]

        full_text = ""
        for part in parts:
            full_text += part[0]

        cleaned = re.sub(chars_to_remove, "", full_text)
        trimmed = cleaned.strip()

        para_info.append({
            "runs": parts,
            "start": start,
            "end": end,
            "raw": full_text,
            "trimmed": trimmed,
            "empty": trimmed == "",
            "all_caps": is_all_caps(trimmed),
        })

    return para_info


def extract_paragraph_text(paragraph_elem):
    parts = []

    for elem in paragraph_elem.get("elements", []):
        text_run = elem.get("textRun")

        if text_run:
            parts.append((text_run.get("content", ""), elem.get("startIndex"), elem.get("endIndex")))

    return parts


def is_all_caps(text):
    has_upper = False
    has_lower = True

    if len(text) > 3:
        has_upper = any(ch.isalpha() and ch.isupper() for ch in text)
        has_lower = any(ch.isalpha() and ch.islower() for ch in text)
    return has_upper and not has_lower


def make_decisions(paragraph_info, last_ind, chars_to_remove):
    delete_intervals = []
    kept_lines = []

    for info in paragraph_info:
        if info["empty"] or info["all_caps"]:
            del_end = min(info["end"], last_ind - 1)

            if del_end > info["start"]:
                delete_intervals.append((info["start"], del_end))
        else:
            kept_lines.append(info)

            for content, run_start, _ in info["runs"]:
                if run_start is None or not content:
                    continue

                for match in re.finditer(chars_to_remove, content):
                    del_start = run_start + match.start()
                    del_end = run_start + match.end()

                    if del_end < last_ind:
                        delete_intervals.append((del_start, del_end))

    return delete_intervals, kept_lines


def merge_kept_lines(kept_lines, last_ind):
    requests = []

    for i in range(len(kept_lines) - 1):
        curr = kept_lines[i]

        if not curr["trimmed"].endswith("."):
            nl_pos = curr["end"] - 1

            if nl_pos > curr["start"] and curr["end"] < last_ind:
                requests.append({
                    "sort_key": nl_pos + 0.1,
                    "req": {
                        "deleteContentRange": {
                            "range": {"startIndex": nl_pos, "endIndex": nl_pos + 1}
                        }
                    },
                })

                requests.append({
                    "sort_key": nl_pos,
                    "req": {
                        "insertText": {
                            "location": {"index": nl_pos},
                            "text": " ",
                        }
                    },
                })

    return requests


def merge_intervals(intervals):
    if not intervals:
        return []

    sorted_ints = sorted(intervals, key=lambda inter: (inter[0], inter[1]))
    merged = [list(sorted_ints[0])]

    for start, end in sorted_ints[1:]:
        _, prev_end = merged[-1]

        if start <= prev_end:
            merged[-1][1] = max(prev_end, end)
        else:
            merged.append([start, end])

    return [(s, e) for s, e in merged]


def run_batch_in_chunks(service, doc_id, requests, chunk_size=50):
    for i in range(0, len(requests), chunk_size):
        chunk = requests[i : i + chunk_size]

        for attempt in range(4):
            try:
                service.documents().batchUpdate(
                    documentId=doc_id,
                    body={"requests": chunk},
                ).execute()
                break
            except HttpError as err:
                status = None
                if err.resp:
                    status = err.resp.status

                if status == 429 and attempt < 3:
                    time.sleep(2 ** attempt)
                else:
                    raise

        time.sleep(0.3)
