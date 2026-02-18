import requests
from loguru import logger

from src.services.cancel_emx_service import CancelEMXService


def main():
    api_emx = CancelEMXService()

    try:
        result = api_emx.update_emx_flag(
            fid="ABC123456",
            flag="1"
        )
        logger.info(f"Result: {result}")
    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTP Error: {e}")
        if e.response is not None:
            logger.error(f"Status: {e.response.status_code}")
            logger.error(f"Response Body: {e.response.text}")
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__=='__main__':
    main()
