from fastapi import Header, HTTPException
import secrets

import service_config as cfg


API_KEY = cfg.API_KEY


def verify_api_key(x_api_key: str = Header(None)):
    """
    Verify API Key from request header.

    Header:

        X-API-Key: your_secret_key
    """

    if x_api_key is None:
        raise HTTPException(
            status_code=401,
            detail="Missing API Key",
        )

    if not secrets.compare_digest(
        x_api_key,
        API_KEY,
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid API Key",
        )

    return True

