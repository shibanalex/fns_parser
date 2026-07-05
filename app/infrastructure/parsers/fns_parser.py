import os
import time
import asyncio
import logging
from typing import List

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium_stealth import stealth

from app.domain.interfaces import IParser, IProxyProvider
from app.domain.entities import Person, Organization, PersonWithOrganizations

logger = logging.getLogger(__name__)

class FNSParser(IParser):
    def __init__(self, proxy_provider: IProxyProvider):
        self.proxy_provider = proxy_provider

    def _init_driver(self) -> webdriver.Chrome:
        """Инициализация Chrome с гарантированным отображением окна"""
        options = webdriver.ChromeOptions()
        
        
        
        options.add_argument("--start-maximized")  
        
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)

        proxy = self.proxy_provider.get_proxy()
        if proxy:
            options.add_argument(f'--proxy-server={proxy}')

        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)

        
        stealth(driver,
            languages=["ru-RU", "ru"],
            vendor="Google Inc.",
            platform="Win32",
            webgl_vendor="Intel Inc.",
            renderer="Intel Iris OpenGL Engine",
            fix_hairline=True,
        )
        return driver

    def _check_and_wait_for_captcha(self, driver: webdriver.Chrome):
        """Если вылезла капча, останавливает скрипт и ждет решения пользователем"""
        captcha_elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'Введите цифры с картинки') or contains(@class, 'captcha')]")
        if captcha_elements and any(el.is_displayed() for el in captcha_elements):
            logger.warning("⚠️ ОБНАРУЖЕНА КАПЧА!")
            
            print("\n" + "!"*50)
            print("ВНИМАНИЕ: Пожалуйста, введите капчу в открывшемся окне браузера!")
            print("Скрипт автоматически продолжит работу, как только капча исчезнет.")
            print("!"*50 + "\n")
            
            
            while True:
                time.sleep(2)
                captcha_elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'Введите цифры с картинки') or contains(@class, 'captcha')]")
                if not captcha_elements or not any(el.is_displayed() for el in captcha_elements):
                    print("✅ Капча успешно пройдена! Продолжаем сбор данных...")
                    break

    def _sync_fetch_data(self, search_string: str) -> List[PersonWithOrganizations]:
        """Синхронный сценарий Selenium (клики, ввод, сбор DOM)"""
        driver = self._init_driver()
        results = []
        
        try:
            driver.get("https://pb.nalog.ru/search.html")
            wait = WebDriverWait(driver, 15)

            
            tab_upr = wait.until(EC.element_to_be_clickable((By.XPATH, "//label[@for='m_search-upr-uchr']")))
            tab_upr.click()
            time.sleep(0.5)

            
            try:
                uncheck_uchr = driver.find_element(By.XPATH, "//label[@for='uprType2']")
                uncheck_uchr.click()
            except Exception:
                pass

            
            input_box = driver.find_element(By.ID, "queryUpr")
            input_box.clear()
            input_box.send_keys(search_string)
            input_box.send_keys(Keys.ENTER)

            time.sleep(2)
            self._check_and_wait_for_captcha(driver)

            
            wait.until(EC.presence_of_element_located((By.CLASS_NAME, "pb-card__body")))

            
            try:
                size_100_btn = driver.find_element(By.XPATH, "//ul[@class='page-size mt-3 mt-lg-0 col-12 col-lg-6 d-flex justify-content-start justify-content-lg-end']//a[@data-page-size='100']")
                driver.execute_script("arguments[0].scrollIntoView(true);", size_100_btn)
                time.sleep(0.5)
                size_100_btn.click()
                time.sleep(2)  
            except Exception as e:
                logger.warning(f"Не удалось переключить страницу на 100 элементов: {e}")

            
            
            director_cards = driver.find_elements(By.XPATH, "//div[@id='resultupr']//div[contains(@class, 'pb-card')]")
            total_directors = min(len(director_cards), 100)
            logger.info(f"Найдено директоров для обработки: {total_directors}")

            for i in range(total_directors):
                
                director_cards = driver.find_elements(By.XPATH, "//div[@id='resultupr']//div[contains(@class, 'pb-card')]")
                card = director_cards[i]

                
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", card)
                time.sleep(0.3)

                
                name = card.find_element(By.CLASS_NAME, "pb-card__title").text.strip()
                try:
                    inn = card.find_element(By.XPATH, ".//dt[text()='ИНН:']/following-sibling::dd").text.strip()
                except Exception:
                    inn = None

                logger.info(f"Обработка директора [{i+1}/{total_directors}]: {name} (ИНН: {inn})")

                
                card.click()
                time.sleep(1.5)  

                
                organizations = []
                try:
                    
                    wait.until(EC.presence_of_element_located((By.ID, "resultul")))
                    org_cards = driver.find_elements(By.XPATH, "//div[@id='resultul']//div[contains(@class, 'pb-card')]")
                    
                    for org_card in org_cards[:100]: 
                        try:
                            org_name = org_card.find_element(By.CLASS_NAME, "pb-card__title").text.strip()
                            org_inn = org_card.find_element(By.XPATH, ".//dt[text()='ИНН:']/following-sibling::dd").text.strip()
                            org_ogrn = org_card.find_element(By.XPATH, ".//dt[text()='ОГРН:']/following-sibling::dd").text.strip()
                            
                            
                            try:
                                okved_el = org_card.find_element(By.CLASS_NAME, "pb-okved")
                                okved_code = okved_el.find_element(By.TAG_NAME, "dt").text.strip()
                                okved_name = okved_el.find_element(By.TAG_NAME, "dd").text.strip()
                                okved = f"{okved_code} {okved_name}"
                            except Exception:
                                okved = None

                            
                            try:
                                status = org_card.find_element(By.CLASS_NAME, "pb-subject-status").text.strip()
                            except Exception:
                                status = None

                            organizations.append(
                                Organization(
                                    name=org_name,
                                    inn=org_inn,
                                    ogrn=org_ogrn,
                                    okved=okved,
                                    status=status
                                )
                            )
                        except Exception as e:
                            logger.warning(f"Ошибка при парсинге карточки организации: {e}")
                            continue
                except Exception as e:
                    logger.warning(f"Организации для директора {name} не найдены или не загрузились: {e}")

                person = Person(name=name, inn=inn)
                results.append(PersonWithOrganizations(person=person, organizations=organizations))

            return results

        finally:
            driver.quit()

    async def fetch_data(self, search_string: str) -> List[PersonWithOrganizations]:
        """Запуск синхронного Selenium в асинхронном неблокирующем потоке"""
        return await asyncio.to_thread(self._sync_fetch_data, search_string)