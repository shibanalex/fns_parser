import asyncio
import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
import uvicorn

from app.infrastructure.proxy_provider import StubProxyProvider
from app.infrastructure.parsers.fns_parser import FNSParser
from app.application.search_service import SearchService
from app.infrastructure.message_brokers.brokers import MessageBrokerAdapter
from app.infrastructure.message_brokers.consumer import RMQConsumer
from app.infrastructure.api.endpoints import router, get_search_service

logging.basicConfig(level=logging.INFO)


RMQ_URL = os.getenv("RMQ_URL", "amqp://guest:guest@localhost/")
KAFKA_URL = os.getenv("KAFKA_URL", "localhost:9092")


proxy_provider = StubProxyProvider()
parser = FNSParser(proxy_provider=proxy_provider)
search_service = SearchService(parser=parser)
broker_adapter = MessageBrokerAdapter(rmq_url=RMQ_URL, kafka_url=KAFKA_URL)
rmq_consumer = RMQConsumer(rmq_url=RMQ_URL, service=search_service, broker_adapter=broker_adapter)

@asynccontextmanager
async def lifespan(app: FastAPI):
    
    async def init_brokers():
        try:
            await broker_adapter.connect()
            asyncio.create_task(rmq_consumer.start_consuming())
        except Exception as e:
            logging.error(f"Не удалось подключиться к брокерам (работаем без них): {e}")

    broker_task = asyncio.create_task(init_brokers())
    
    yield 
    
    await broker_adapter.close()

app = FastAPI(title="Сервис извлечения данных ФНС", lifespan=lifespan)


app.dependency_overrides[get_search_service] = lambda: search_service
app.include_router(router)

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000)