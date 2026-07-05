
import json
import logging
import asyncio
from aio_pika import connect_robust

from app.application.search_service import SearchService
from app.infrastructure.message_brokers.brokers import MessageBrokerAdapter

logger = logging.getLogger(__name__)

class RMQConsumer:
    def __init__(self, rmq_url: str, service: SearchService, broker_adapter: MessageBrokerAdapter):
        self.rmq_url = rmq_url
        self.service = service
        self.broker = broker_adapter
        self.in_queue = "pb.nalog.search.request"
        self.out_status_queue = "pb.nalog.search.status"
        self.out_kafka_topic = "pb.nalog.search.response"

    async def start_consuming(self):
        connection = await connect_robust(self.rmq_url)
        channel = await connection.channel()
        queue = await channel.declare_queue(self.in_queue, durable=True)
        
        
        await channel.declare_queue(self.out_status_queue, durable=True)

        logger.info(f"Начато прослушивание очереди {self.in_queue}")

        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                async with message.process():
                    payload = json.loads(message.body.decode("utf-8"))
                    search_string = payload.get("search_string")
                    
                    if not search_string:
                        continue
                        
                    logger.info(f"RMQ: Получена задача на поиск: {search_string}")
                    
                    
                    result = await self.service.execute_search(search_string)
                    
                    
                    rmq_response = result.to_dict()
                    rmq_response["response"].pop("entities", None)
                    await self.broker.send_status_to_rmq(self.out_status_queue, rmq_response)
                    
                    
                    flat_entities = self.service.flatten_results(result)
                    
                    base_kafka_resp = result.to_dict()
                    base_kafka_resp["response"].pop("entities", None)
                    
                    for entity_pair in flat_entities:
                        kafka_msg = base_kafka_resp.copy()
                        
                        kafka_msg["response"]["person"] = entity_pair.get("person")
                        kafka_msg["response"]["organization"] = entity_pair.get("organization")
                        
                        await self.broker.send_to_kafka(self.out_kafka_topic, kafka_msg)