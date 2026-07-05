
import json
import logging
from aio_pika import connect_robust, Message, DeliveryMode
from aiokafka import AIOKafkaProducer
from app.domain.interfaces import IMessageBroker

logger = logging.getLogger(__name__)

class MessageBrokerAdapter(IMessageBroker):
    def __init__(self, rmq_url: str, kafka_url: str):
        self.rmq_url = rmq_url
        self.kafka_url = kafka_url
        self.kafka_producer = None
        self.rmq_connection = None
        self.rmq_channel = None

    async def connect(self):
        """Инициализация соединений (вызовем при старте приложения)"""
        
        self.kafka_producer = AIOKafkaProducer(bootstrap_servers=self.kafka_url)
        await self.kafka_producer.start()
        
        
        self.rmq_connection = await connect_robust(self.rmq_url)
        self.rmq_channel = await self.rmq_connection.channel()

    async def close(self):
        if self.kafka_producer:
            await self.kafka_producer.stop()
        if self.rmq_connection:
            await self.rmq_connection.close()

    async def send_to_kafka(self, topic: str, data: dict) -> None:
        if not self.kafka_producer:
            return
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        await self.kafka_producer.send_and_wait(topic, payload)

    async def send_status_to_rmq(self, queue_name: str, data: dict) -> None:
        if not self.rmq_channel:
            return
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        await self.rmq_channel.default_exchange.publish(
            Message(body=payload, delivery_mode=DeliveryMode.PERSISTENT),
            routing_key=queue_name
        )