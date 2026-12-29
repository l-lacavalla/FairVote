from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
import os

from dependences.oidc import oauth
from controllers.voter_controller import compute_voter_hash

router = APIRouter(prefix="/auth", tags=["auth"])

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

@router.get("/login") # collega l'utente alla schermata di login della CIE
async def login(request: Request):
    return await oauth.cie.authorize_redirect(request, os.environ["OIDC_REDIRECT_URI"])

@router.get("/callback") # dopo login CIE rimanda l'utente a questa schermata
async def callback(request: Request):
    try:
        token = await oauth.cie.authorize_access_token(request)
    except Exception:
        return RedirectResponse(f"{FRONTEND_URL}/login?error=auth_failed")

    fiscal_code = token["userinfo"].get("fiscal_number")
    if not fiscal_code:
        return RedirectResponse(f"{FRONTEND_URL}/login?error=no_fiscal_code")

    request.session["voter_hash"] = compute_voter_hash(fiscal_code)
    return RedirectResponse(f"{FRONTEND_URL}/home")

@router.get("/me") # il frontend chiede "sono loggato?"
async def me(request: Request):
    return {"authenticated": "voter_hash" in request.session}

@router.post("/logout")
async def logout(request: Request):
    request.session.clear()
    return {"ok": True}