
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
from app.infrastructure.api.app import create_app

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
    
    try:
        await broker_adapter.connect()
        asyncio.create_task(rmq_consumer.start_consuming())
        logging.info("Приложение и брокеры успешно запущены.")
    except Exception as e:
        logging.warning(f"Не удалось подключиться к брокерам (ожидаемо без Docker): {e}")
    
    yield
    
    
    await broker_adapter.close()


app = create_app(search_service=search_service)
app.router.lifespan_context = lifespan

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)