import json
import logging
from aio_pika import connect_robust, Message, DeliveryMode
from aiokafka import AIOKafkaProducer
from tenacity import retry, stop_after_attempt, wait_fixed

from app.domain.interfaces import IMessageBroker

logger = logging.getLogger(__name__)

class MessageBrokerAdapter(IMessageBroker):
    def __init__(self, rmq_url: str, kafka_url: str):
        self.rmq_url = rmq_url
        self.kafka_url = kafka_url
        self.kafka_producer = None
        self.rmq_connection = None
        self.rmq_channel = None

    
    @retry(stop=stop_after_attempt(10), wait=wait_fixed(3), reraise=True)
    async def connect(self):
        logger.info(f"Попытка подключения к RabbitMQ и Kafka...")
        
        
        self.kafka_producer = AIOKafkaProducer(bootstrap_servers=self.kafka_url)
        await self.kafka_producer.start()
        
        
        self.rmq_connection = await connect_robust(self.rmq_url)
        self.rmq_channel = await self.rmq_connection.channel()
        
        logger.info("Успешное подключение к RabbitMQ и Kafka!")

    async def close(self):
        if self.kafka_producer:
            await self.kafka_producer.stop()
        if self.rmq_connection:
            await self.rmq_connection.close()

    async def send_to_kafka(self, topic: str, data: dict) -> None:
        if not self.kafka_producer: 
            logger.warning("Kafka producer не инициализирован. Сообщение не отправлено.")
            return
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        await self.kafka_producer.send_and_wait(topic, payload)

    async def send_status_to_rmq(self, queue_name: str, data: dict) -> None:
        if not self.rmq_channel:
            logger.warning("RabbitMQ channel не инициализирован. Статус не отправлен.")
            return
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        await self.rmq_channel.default_exchange.publish(
            Message(body=payload, delivery_mode=DeliveryMode.PERSISTENT),
            routing_key=queue_name
        )