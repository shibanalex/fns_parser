import asyncio
import time
from datetime import datetime
import logging

from app.domain.interfaces import IParser
from app.domain.entities import FullSearchResponse, RequestDTO, ResponseDTO

logger = logging.getLogger(__name__)

class SearchService:
    def __init__(self, parser: IParser):
        self.parser = parser
        self.timeout_seconds = 28.0  

    async def execute_search(self, search_string: str) -> FullSearchResponse:
        """Оркестрирует процесс поиска: замеряет время, контролирует таймауты."""
        start_time = time.time()
        
        try:
            
            results = await asyncio.wait_for(
                self.parser.fetch_data(search_string),
                timeout=self.timeout_seconds
            )
            
            duration = time.time() - start_time
            collect_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
            
            
            total_objects = len(results) + sum(len(r.organizations) for r in results)

            return FullSearchResponse(
                request=RequestDTO(search_string=search_string),
                response=ResponseDTO(
                    success=True,
                    error=None,
                    duration=duration,
                    collect_time=collect_time,
                    total=total_objects,
                    entities=results
                )
            )

        except asyncio.TimeoutError:
            logger.error(f"Таймаут при поиске по строке: {search_string}")
            duration = time.time() - start_time
            return FullSearchResponse(
                request=RequestDTO(search_string=search_string),
                response=ResponseDTO(
                    success=False,
                    error="Timeout: Не удалось собрать данные за 30 секунд",
                    duration=duration,
                    collect_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f"),
                    total=0,
                    entities=[]
                )
            )
        except Exception as e:
            logger.error(f"Ошибка при поиске '{search_string}': {str(e)}")
            duration = time.time() - start_time
            return FullSearchResponse(
                request=RequestDTO(search_string=search_string),
                response=ResponseDTO(
                    success=False,
                    error=str(e),
                    duration=duration,
                    collect_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f"),
                    total=0,
                    entities=[]
                )
            )
        
        
    def flatten_results(self, response: FullSearchResponse) -> list:
        """Превращает список директоров с массивами компаний в плоский список пар."""
        flat_list = []
        if not response.response.entities:
            return flat_list
            
        for entity in response.response.entities:
            person_dict = {"name": entity.person.name, "inn": entity.person.inn}
            if not entity.organizations:
                flat_list.append({"person": person_dict, "organization": None})
                continue
                
            for org in entity.organizations:
                org_dict = {
                    "name": org.name,
                    "inn": org.inn,
                    "ogrn": org.ogrn,
                    "okved": org.okved,
                    "status": org.status
                }
                flat_list.append({"person": person_dict, "organization": org_dict})
        return flat_list