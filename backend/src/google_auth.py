import json
import os

import gspread
from google.oauth2.service_account import Credentials


GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


class GoogleCredentialsError(RuntimeError):
    pass


def get_google_client():
    credentials_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
    credentials_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")

    try:
        if credentials_json:
            try:
                info = json.loads(credentials_json)
            except json.JSONDecodeError as exc:
                raise GoogleCredentialsError(
                    "GOOGLE_SERVICE_ACCOUNT_JSON is not valid JSON."
                ) from exc
            if not isinstance(info, dict):
                raise GoogleCredentialsError(
                    "GOOGLE_SERVICE_ACCOUNT_JSON must contain a JSON object."
                )
            credentials = Credentials.from_service_account_info(
                info,
                scopes=GOOGLE_SCOPES,
            )
        elif credentials_file:
            if not os.path.isfile(credentials_file):
                raise GoogleCredentialsError(
                    "GOOGLE_SERVICE_ACCOUNT_FILE does not point to an existing file."
                )
            credentials = Credentials.from_service_account_file(
                credentials_file,
                scopes=GOOGLE_SCOPES,
            )
        else:
            raise GoogleCredentialsError(
                "Google credentials are not configured. Set "
                "GOOGLE_SERVICE_ACCOUNT_JSON or GOOGLE_SERVICE_ACCOUNT_FILE."
            )
    except GoogleCredentialsError:
        raise
    except (ValueError, TypeError, KeyError) as exc:
        raise GoogleCredentialsError(
            "Google credentials are malformed or incomplete."
        ) from exc

    return gspread.authorize(credentials)
