import pytest
import asyncio
from typing import List

from app.domain.interfaces import IParser
from app.domain.entities import Person, Organization, PersonWithOrganizations
from app.application.search_service import SearchService


class MockParser(IParser):
    def __init__(self, delay: float = 0.1, should_fail: bool = False):
        self.delay = delay
        self.should_fail = should_fail

    async def fetch_data(self, search_string: str) -> List[PersonWithOrganizations]:
        await asyncio.sleep(self.delay)
        
        if self.should_fail:
            raise Exception("Mock Network Error")
            
        
        person = Person(name="ТЕСТОВ ТЕСТ", inn="123456789012")
        orgs = [
            Organization(name="ООО РОМАШКА", inn="111"),
            Organization(name="ООО ЛЮТИК", inn="222")
        ]
        return [PersonWithOrganizations(person=person, organizations=orgs)]


@pytest.mark.asyncio
async def test_search_service_success():
    mock_parser = MockParser()
    service = SearchService(parser=mock_parser)
    
    result = await service.execute_search("Тест")
    
    assert result.response.success is True
    assert result.response.error is None
    
    assert result.response.total == 3 
    assert len(result.response.entities) == 1
    assert result.response.entities[0].person.name == "ТЕСТОВ ТЕСТ"


@pytest.mark.asyncio
async def test_search_service_timeout():
    
    mock_parser = MockParser(delay=2.0)
    service = SearchService(parser=mock_parser)
    
    service.timeout_seconds = 0.5 
    
    result = await service.execute_search("Тест")
    
    assert result.response.success is False
    assert "Timeout" in result.response.error
    assert result.response.total == 0


def test_flatten_results():
    mock_parser = MockParser()
    service = SearchService(parser=mock_parser)
    
    
    result = asyncio.run(service.execute_search("Тест"))
    flat_list = service.flatten_results(result)
    
    
    assert len(flat_list) == 2
    assert flat_list[0]["person"]["name"] == "ТЕСТОВ ТЕСТ"
    assert flat_list[0]["organization"]["name"] == "ООО РОМАШКА"
    assert flat_list[1]["organization"]["name"] == "ООО ЛЮТИК"