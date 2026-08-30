import json
import asyncio
from loguru import logger
from aiokafka import AIOKafkaProducer
from app.config import settings
from app.events.schemas import UsageEvent

class UsageEventProducer:
    def __init__(self):
        self.producer = None
        self.topic = "usage.events.v1"
        # In a real environment, this comes from settings.
        self.bootstrap_servers = getattr(settings, "KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        # For local dev, we default to mock mode so the app doesn't crash without Kafka
        self.mock_mode = getattr(settings, "KAFKA_MOCK_MODE", True)

    async def start(self):
        if self.mock_mode:
            logger.info("Kafka Producer starting in MOCK mode (No real broker connection).")
            return

        try:
            self.producer = AIOKafkaProducer(
                bootstrap_servers=self.bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode('utf-8')
            )
            await self.producer.start()
            logger.info(f"Kafka Producer successfully connected to {self.bootstrap_servers}")
        except Exception as e:
            logger.error(f"Failed to connect to Kafka, falling back to MOCK mode. Error: {e}")
            self.mock_mode = True

    async def stop(self):
        if self.producer and not self.mock_mode:
            await self.producer.stop()
            logger.info("Kafka Producer stopped.")

    async def emit_usage_event(self, event: UsageEvent):
        """
        Emits a validated billable action event to the Kafka usage topic.
        The event must strictly conform to the UsageEvent schema.
        """
        # Pydantic automatically serializes UUIDs and Datetimes if we use model_dump(mode='json')
        event_dict = event.model_dump(mode='json')
        
        if self.mock_mode:
            logger.info(f"[MOCK KAFKA] Emitted to {self.topic}: {event.meter_name} | Qty: {event.quantity} | Tenant: {event.tenant_id}")
            logger.debug(f"[MOCK KAFKA PAYLOAD]: {json.dumps(event_dict, indent=2)}")
            return

        try:
            # We use idempotency_key as the Kafka message key to ensure all events for the same action go to the same partition
            key_bytes = event.idempotency_key.encode('utf-8')
            await self.producer.send_and_wait(
                topic=self.topic, 
                value=event_dict,
                key=key_bytes
            )
            logger.debug(f"Successfully emitted usage event {event.event_id} to {self.topic}")
        except Exception as e:
            logger.error(f"Failed to emit usage event to Kafka: {e}")
            # In a resilient enterprise system, we would push this to a local dead-letter queue (DLQ) or Postgres outbox table here!

usage_producer = UsageEventProducer()
