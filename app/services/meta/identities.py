
"""
Meta service to fetch active identities."""

from app.services.common.integration_services import IntegrationServices
from app.services.common.entity_services import EntityServices
from app.config.env import META_BASE_URL, META_VERSION
import httpx
import logging
from typing import Optional
from datetime import datetime, timedelta
from fastapi import HTTPException

logger = logging.getLogger(__name__)

class IdentityServices:
    def __init__(self):
        self.integration_services = IntegrationServices()
        self.entity_services = EntityServices()

    async def get_active_identities(
        self,
        entity_id: str,
        integrationId: str,
        access_token: str,
        onboarded_date: Optional[str] = None,
        current_date: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        last_sync_date: Optional[str] = None
    ): 
        """
        Function to fetch all active identities.
        """
        try:
            entity_details = await self.entity_services.get_by_id(entity_id)
            integration_details = await self.integration_services.get_by_id(integrationId)

            entity_name = entity_details['name']
            account_id = integration_details["accountId"]

            entity_mapping = {
                "campaign": ("campaign", "campaign_id"),
                "adset": ("adset", "adset_id"),
                "ad": ("ad", "ad_id")
            }

            level, fields = entity_mapping.get(entity_name, (None, None))

            if not level or not fields:
                logger.error(f"Unknown entity name: {entity_name}")
                raise ValueError(f"Unknown entity name: {entity_name}")

            if last_sync_date:
                last_sync_date_dt = datetime.strptime(last_sync_date, '%Y-%m-%d')
                last24h = (last_sync_date_dt - timedelta(days=1)).strftime('%Y-%m-%d')
                time_range = f'{{"since":"{last24h}","until":"{current_date}"}}'
            elif start_date and end_date:
                time_range = f'{{"since":"{start_date}","until":"{end_date}"}}'
            else:
                time_range = f'{{"since":"{onboarded_date}","until":"{current_date}"}}'

            base_url = f"{META_BASE_URL}/{META_VERSION}/act_{account_id}/insights"
            params = {
                "access_token": access_token,
                "level": level,
                "fields": fields,
                "limit": 1000,
                "time_range": time_range,
                "filtering": '[{"field":"spend","operator":"GREATER_THAN", "value":0}, {"field":"impressions","operator":"GREATER_THAN", "value":0}]'
            }

            all_data = []
            async with httpx.AsyncClient(timeout=300.0) as client:
                while True:
                    response = await client.get(base_url, params=params)
                    response.raise_for_status()
                    data = response.json()
                    all_data.extend(data.get('data', []))

                    next_url = data.get('paging', {}).get('next')
                    if not next_url:
                        break

                    base_url, params = next_url, {}  

            active_identities = [item[fields] for item in all_data if fields in item]
            logger.info(f"✅ Retrieved {len(all_data)} records for {entity_name} ({integrationId})") 
            return active_identities

        except httpx.HTTPStatusError as e:
            try:
                error_details = e.response.json()
                error_message = error_details.get("error", {}).get("message", "Unknown error")
                error_code = error_details.get("error", {}).get("code", "Unknown code")
            except ValueError:
                error_message = e.response.text
                error_code = e.response.status_code

            logger.error(f"HTTP error occurred: Code {error_code} - {error_message}")
            raise HTTPException(status_code=e.response.status_code, detail=error_message)

        except httpx.RequestError as e:
            logger.error(f"Request error occurred: {str(e)}")
            raise HTTPException(status_code=500, detail="Request to Meta API failed")

        except Exception as e:
            logger.error(f"An unexpected error occurred: {str(e)}")
            raise HTTPException(status_code=500, detail="Internal Server Error")