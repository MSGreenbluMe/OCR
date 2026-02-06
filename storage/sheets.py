"""Google Sheets append — writes parsed receipt data."""

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

import config

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

_service = None


def _get_service():
    global _service
    if _service is None:
        creds = Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_PATH, scopes=SCOPES
        )
        _service = build("sheets", "v4", credentials=creds)
    return _service


def append_row(row: list[str]) -> None:
    """Append a single row to the configured Google Sheet.

    Args:
        row: List of string values matching the sheet columns.
    """
    service = _get_service()
    service.spreadsheets().values().append(
        spreadsheetId=config.GOOGLE_SHEET_ID,
        range="A:J",
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body={"values": [row]},
    ).execute()
