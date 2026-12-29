from fastapi import Request, HTTPException

async def require_login(request: Request) -> str:
    voter_hash = request.session.get("voter_hash")
    if not voter_hash:
        raise HTTPException(401, "Not authenticated")
    return voter_hash