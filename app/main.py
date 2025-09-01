from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import status

from app.routers import moderation
from app.services.hmac_api_key_service import HMACAPIKeyService

load_dotenv()

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(moderation.router)
api_key_service = HMACAPIKeyService(secret_key="safe-foxy")


@app.get("/api-key", status_code=status.HTTP_200_OK)
def api_key() -> str:
    """
    Returns a unique API key

    Returns:
        str: Api key
    """
    return api_key_service.generate_api_key()


@app.get("/", status_code=status.HTTP_200_OK)
def health() -> str:
    """
    Healthcheck

    Returns:
        str: Healthy
    """
    return "Healthy"
