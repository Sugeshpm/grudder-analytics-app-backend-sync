"""
This module provides a function to check the status of a Google OAuth2 refresh token."""

from app.config.env import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
import aiohttp

async def refresh_token_status(refresh_token: str):
    if not all([GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, refresh_token]):
        return {"status": "error", "message": "Missing credentials or refresh token"}

    token_url = "https://oauth2.googleapis.com/token"
    payload = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": GOOGLE_CLIENT_ID,  
        "client_secret": GOOGLE_CLIENT_SECRET  
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(token_url, data=payload) as response:
            try:
                response_data = await response.json()

                if response.status == 400 and response_data.get("error") == "invalid_grant":
                    return {
                        "status": "invalid",
                        "error": response_data.get("error"),
                        "description": response_data.get("error_description")
                    }
                elif response.status == 200:
                    return {
                        "status": "valid",
                        "expires_in": response_data.get("expires_in")
                    }
                else:
                    return {
                        "status": "error",
                        "message": response_data
                    }
            except Exception as e:
                return {"status": "error", "message": f"Failed to parse response: {str(e)}"}