import json
import logging
import asyncio
from aio_pika import connect_robust
from tenacity import retry, stop_after_attempt, wait_fixed

from app.application.search_service import SearchService
from app.infrastructure.message_brokers.brokers import MessageBrokerAdapter

logger = logging.getLogger(__name__)

class RMQConsumer:
    def __init__(self, rmq_url: str, service: SearchService, broker_adapter: MessageBrokerAdapter):
        self.rmq_url = rmq_url
        self.service = service
        self.broker = broker_adapter

    @retry(stop=stop_after_attempt(10), wait=wait_fixed(3), reraise=True)
    async def start_consuming(self):
        connection = await connect_robust(self.rmq_url)
        channel = await connection.channel()
        
        
        queue = await channel.declare_queue("pb.nalog.search.request", durable=True)
        await channel.declare_queue("pb.nalog.search.status", durable=True)

        logger.info("Начато прослушивание очереди RabbitMQ 'pb.nalog.search.request'")

        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                async with message.process():
                    payload = json.loads(message.body.decode("utf-8"))
                    search_string = payload.get("search_string")
                    if not search_string: 
                        continue
                        
                    logger.info(f"Получена задача из RabbitMQ: {search_string}")
                    
                    
                    result = await self.service.execute_search(search_string)
                    
                    
                    rmq_status = result.to_dict()
                    rmq_status["response"].pop("entities", None)
                    await self.broker.send_status_to_rmq("pb.nalog.search.status", rmq_status)
                    
                    
                    flat_entities = self.service.flatten_results(result)
                    base_kafka_resp = result.to_dict()
                    base_kafka_resp["response"].pop("entities", None)
                    
                    for entity_pair in flat_entities:
                        kafka_msg = base_kafka_resp.copy()
                        kafka_msg["response"]["person"] = entity_pair.get("person")
                        kafka_msg["response"]["organization"] = entity_pair.get("organization")
                        await self.broker.send_to_kafka("pb.nalog.search.response", kafka_msg)