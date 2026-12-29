from authlib.integrations.starlette_client import OAuth
from dotenv import load_dotenv

import os

load_dotenv()

oauth = OAuth()
oauth.register(
    name = "cie",
    server_metadata_url = f"{os.environ['OIDC_ISSUER']}/.well-known/openid-configuration",
    client_id = os.environ["OIDC_CLIENT_ID"],
    client_secret = os.environ["OIDC_CLIENT_SECRET"],
    client_kwargs = {"scope": "openid profile", "code_challenge_method": "S256"},
)