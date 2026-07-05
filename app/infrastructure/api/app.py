
from fastapi import FastAPI, Depends
from app.application.search_service import SearchService

def create_app(search_service: SearchService) -> FastAPI:
    app = FastAPI(title="FNS Parser API")

    @app.get("/api/v1/search")
    async def search(search_string: str):
        
        result = await search_service.execute_search(search_string)
        
        
        response_dict = result.to_dict()
        flat_entities = search_service.flatten_results(result)
        
        
        if "entities" in response_dict["response"]:
            response_dict["response"]["entities"] = flat_entities
            
        return response_dict

    return app