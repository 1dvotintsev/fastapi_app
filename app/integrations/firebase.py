import logging
from pathlib import Path

logger = logging.getLogger(__name__)

_firebase_app = None


def init_firebase(credentials_path: str) -> None:
    """Initialize Firebase Admin SDK from a service account credentials file.

    Skips initialization silently if the file is not found (useful in dev/test).
    """
    global _firebase_app

    if _firebase_app is not None:
        return

    path = Path(credentials_path)
    if not path.exists():
        logger.warning(
            "Firebase credentials not found at '%s'. "
            "Authentication endpoints will return 401.",
            credentials_path,
        )
        return

    import firebase_admin
    from firebase_admin import credentials

    cred = credentials.Certificate(str(path))
    _firebase_app = firebase_admin.initialize_app(cred)
    logger.info("Firebase Admin SDK initialized.")


def verify_firebase_token(token: str) -> dict:
    """Verify a Firebase ID token.

    Returns a dict with 'uid' and 'email' on success.
    Raises ValueError if Firebase is not initialized.
    Raises firebase_admin.auth.InvalidIdTokenError (or similar) on bad token.
    """
    if _firebase_app is None:
        raise ValueError(
            "Firebase is not initialized — set FIREBASE_CREDENTIALS_PATH to a valid file."
        )

    from firebase_admin import auth

    decoded = auth.verify_id_token(token)
    return {
        "uid": decoded["uid"],
        "email": decoded.get("email", ""),
    }


def send_push(device_token: str, title: str, body: str) -> None:
    """Send a push notification via Firebase Cloud Messaging.

    Logs and silently skips on any error (invalid token, Firebase not initialized, etc.)
    so that a failing push never crashes the notification job.
    """
    if _firebase_app is None:
        logger.warning("Firebase not initialized — skipping push notification.")
        return

    try:
        from firebase_admin import messaging

        message = messaging.Message(
            notification=messaging.Notification(title=title, body=body),
            token=device_token,
        )
        messaging.send(message)
        logger.debug("Push sent to token %s…", device_token[:8])
    except Exception as exc:
        logger.error("Failed to send push to token %s…: %s", device_token[:8], exc)
