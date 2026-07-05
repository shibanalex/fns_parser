import asyncio
import json
from pprint import pprint

from app.infrastructure.proxy_provider import StubProxyProvider
from app.infrastructure.parsers.fns_parser import FNSParser
from app.application.search_service import SearchService

async def main():
    print("Инициализация парсера...")
    proxy = StubProxyProvider()
    parser = FNSParser(proxy_provider=proxy)
    service = SearchService(parser=parser)

    search_string = "Иванов Иван"
    print(f"Запуск поиска по строке: '{search_string}'")
    print("Ждем данные с сайта ФНС (это может занять 5-15 секунд)...")
    
    
    result = await service.execute_search(search_string)
    
    print("\n=== РЕЗУЛЬТАТ ===")
    if result.response.success:
        print(f"Успешно! Найдено объектов: {result.response.total}")
        print(f"Время выполнения: {result.response.duration} сек.")
        
        
        flat_results = service.flatten_results(result)
        print("\nПервые 3 записи (связки директор-компания):")
        
        
        print(json.dumps(flat_results[:3], indent=2, ensure_ascii=False))
    else:
        print(f"Ошибка: {result.response.error}")

if __name__ == "__main__":
    asyncio.run(main())