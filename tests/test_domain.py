import pytest
from app.domain.entities import Person, Organization, PersonWithOrganizations
from app.domain.interfaces import IParser
from app.application.search_service import SearchService

class MockParser(IParser):
    """Мок парсера для тестов"""
    async def fetch_data(self, search_string: str):
        if search_string == "Иванов":
            return [
                PersonWithOrganizations(
                    person=Person(name="ИВАНОВ ИВАН ИВАНОВИЧ", inn="111"),
                    organizations=[Organization(name="ООО КОМПАНИЯ-1", inn="222")]
                )
            ]
        return []

@pytest.mark.asyncio
async def test_search_service_success():
    
    mock_parser = MockParser()
    service = SearchService(parser=mock_parser)
    
    
    result = await service.execute_search("Иванов")
    
    
    assert result.response.success is True
    assert result.response.total == 2 
    assert len(result.response.entities) == 1
    assert result.response.entities[0].person.name == "ИВАНОВ ИВАН ИВАНОВИЧ"

@pytest.mark.asyncio
async def test_search_service_flatten():
    
    mock_parser = MockParser()
    service = SearchService(parser=mock_parser)
    
    
    result = await service.execute_search("Иванов")
    flat_data = service.flatten_results(result)
    
    
    assert len(flat_data) == 1
    assert flat_data[0]["person"]["inn"] == "111"
    assert flat_data[0]["organization"]["inn"] == "222"