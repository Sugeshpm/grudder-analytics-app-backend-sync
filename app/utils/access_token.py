"""This module contains the services for fetching access token for Google APIs."""


from app.config.env import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
from app.services.common.integration_services import IntegrationServices
import aiohttp
from datetime import datetime
import pytz
import traceback


class AccessTokenServices:
    def __init__(self):
        self.integration_services = IntegrationServices()

    async def get_access_token(self, integrationId: str):
        try:
            integration = await self.integration_services.get_by_id(integrationId)
        except Exception as e:
            print(f"Error fetching integration details: {e}")
            raise

        if not integration:
            print(f"Configuration not found for integrationId {integrationId}.")
            return None

        refresh_token = integration.get("refreshToken")
        if not refresh_token:
            print("Missing client credentials or refresh token.")
            return None

        token_url = "https://oauth2.googleapis.com/token"
        payload = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(token_url, data=payload) as response:
                    response_data = await response.json()

                    if response.status == 400 and response_data.get("error") == "invalid_grant":
                        print(f"Token refresh failed for integrationId: {integrationId}. Error: {response_data.get('error_description')}")
                        return None

                    response.raise_for_status()
                    access_token = response_data.get('access_token')
                    return access_token

        except aiohttp.ClientError as e:
            print(f"Error refreshing access token: {e}")
            traceback.print_exc()
            raise