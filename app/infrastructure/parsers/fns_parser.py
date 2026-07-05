import asyncio
import logging
from typing import List
from curl_cffi.requests import AsyncSession

from app.domain.interfaces import IParser, IProxyProvider
from app.domain.entities import Person, Organization, PersonWithOrganizations

logger = logging.getLogger(__name__)

class FNSParser(IParser):
    def __init__(self, proxy_provider: IProxyProvider):
        self.proxy_provider = proxy_provider
        self.url = "https://pb.nalog.ru/search-proc.json"
        
        
        self.headers = {
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Origin": "https://pb.nalog.ru",
            "Referer": "https://pb.nalog.ru/search.html",
            "X-Requested-With": "XMLHttpRequest"
        }
        
        self.semaphore = asyncio.Semaphore(3)

    async def _post_and_poll(self, session: AsyncSession, payload: dict) -> dict:
        """Отправляет POST и ждет результат по ID задачи (твой алгоритм)."""
        proxy = self.proxy_provider.get_proxy()
        proxies = {"http": proxy, "https": proxy} if proxy else None

        
        try:
            resp = await session.post(self.url, data=payload, proxies=proxies, timeout=10)
            init_data = resp.json()
        except Exception as e:
            logger.error(f"Ошибка при инициализации запроса: {e}")
            return {}

        task_id = init_data.get("id")
        if not task_id:
            
            if "ERRORS" in init_data:
                logger.error(f"ФНС вернул ошибку/капчу: {init_data}")
            return init_data

        
        poll_payload = {"id": task_id, "method": "get-response"}
        
        for _ in range(15): 
            await asyncio.sleep(0.5) 
            try:
                poll_resp = await session.post(self.url, data=poll_payload, proxies=proxies, timeout=10)
                result = poll_resp.json()
                
                
                if "upr" in result or "ul" in result:
                    return result
            except Exception as e:
                logger.debug(f"Ожидание данных (ID {task_id})...")
                continue
                
        logger.warning(f"Таймаут ожидания данных для ID {task_id}")
        return {}

    async def _fetch_organizations(self, session: AsyncSession, director_data: dict) -> List[Organization]:
        """Получает компании для конкретного директора по токену."""
        token = director_data.get("token")
        name = director_data.get("name")
        if not token:
            return []

        
        payload = {
            "mode": "search-ul",
            "queryUl": name,
            "token": token,
            "page": "1",
            "pageSize": "100"
        }

        
        async with self.semaphore:
            data = await self._post_and_poll(session, payload)
        
        organizations_data = data.get("ul", {}).get("data", [])
        
        organizations = []
        for org in organizations_data:
            organizations.append(
                Organization(
                    name=org.get("namep") or org.get("namec", ""),
                    inn=org.get("inn"),
                    ogrn=org.get("ogrn"),
                    okved=org.get("okved2mainname") or org.get("okved2"),
                    status=org.get("sulst_name_ex")
                )
            )
        return organizations[:100]

    async def fetch_data(self, search_string: str) -> List[PersonWithOrganizations]:
        
        payload = {
            "mode": "search-upr-uchr",
            "queryUpr": search_string,
            "uprType1": "1",
            "page": "1",
            "pageSize": "100",
            "mspUl1": "1", "mspUl2": "1", "mspUl3": "1",
            "mspIp1": "1", "mspIp2": "1", "mspIp3": "1",
            "ogrFl": "1", "ogrUl": "1", "npTypeDoc": "1"
        }

        
        async with AsyncSession(impersonate="chrome120", headers=self.headers) as session:
            
            
            proxy = self.proxy_provider.get_proxy()
            proxies = {"http": proxy, "https": proxy} if proxy else None
            try:
                await session.get("https://pb.nalog.ru/search.html", proxies=proxies, timeout=10)
            except:
                pass

            
            data = await self._post_and_poll(session, payload)
            directors_data = data.get("upr", {}).get("data", [])[:100]

            if not directors_data:
                return []

            
            tasks = [
                self._fetch_organizations(session, d_data)
                for d_data in directors_data
            ]
            
            all_organizations = await asyncio.gather(*tasks)

            
            results = []
            for d_data, orgs in zip(directors_data, all_organizations):
                person = Person(
                    name=d_data.get("name", ""),
                    inn=d_data.get("inn")
                )
                results.append(PersonWithOrganizations(person=person, organizations=orgs))

            return results