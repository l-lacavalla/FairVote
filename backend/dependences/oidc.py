import os
from authlib.integrations.starlette_client import OAuth
from dotenv import load_dotenv

load_dotenv()

issuer = os.environ["OIDC_ISSUER"].rstrip("/")
metadata_url = os.getenv("OIDC_METADATA_URL", f"{issuer}/.well-known/openid-configuration")

oauth = OAuth()
oauth.register(
    name = "cie",
    server_metadata_url = f"{os.environ['OIDC_ISSUER']}/.well-known/openid-configuration",
    client_id = os.environ["OIDC_CLIENT_ID"],
    client_secret = os.environ["OIDC_CLIENT_SECRET"],
    client_kwargs = {"scope": "openid profile", "code_challenge_method": "S256"},
    issuer = os.getenv("OIDC_PUBLIC_ISSUER")
)
