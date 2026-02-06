"""Google Drive upload — stores receipt originals."""

import os
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

import config

SCOPES = ["https://www.googleapis.com/auth/drive.file"]

_service = None


def _get_service():
    global _service
    if _service is None:
        creds = Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_PATH, scopes=SCOPES
        )
        _service = build("drive", "v3", credentials=creds)
    return _service


def upload_file(file_path: str, filename: str) -> str:
    """Upload a file to Google Drive and return the web view link.

    Args:
        file_path: Local path to the file.
        filename: Desired filename on Drive.

    Returns:
        Web view link to the uploaded file.
    """
    service = _get_service()

    ext = os.path.splitext(file_path)[1].lower()
    mime_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".heic": "image/heic",
    }
    mime_type = mime_map.get(ext, "application/octet-stream")

    file_metadata = {"name": filename}
    if config.GOOGLE_DRIVE_FOLDER_ID:
        file_metadata["parents"] = [config.GOOGLE_DRIVE_FOLDER_ID]

    media = MediaFileUpload(file_path, mimetype=mime_type)
    uploaded = (
        service.files()
        .create(body=file_metadata, media_body=media, fields="id,webViewLink")
        .execute()
    )

    return uploaded.get("webViewLink", "")
