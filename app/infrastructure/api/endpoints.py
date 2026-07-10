from fastapi import APIRouter, Depends
from typing import Dict

from app.application.search_service import SearchService

router = APIRouter()

def get_search_service() -> SearchService:
    raise NotImplementedError

@router.get("/api/v1/search")
async def search_endpoint(
    search_string: str,
    service: SearchService = Depends(get_search_service)
) -> Dict:
    """Точка входа API"""
    
    result = await service.execute_search(search_string)
    
    
    return result.to_dict()