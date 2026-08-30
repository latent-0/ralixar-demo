import json
import logging
from datetime import datetime
from typing import Dict, Any

logger = logging.getLogger(__name__)

class KafkaEventService:
    """
    Mock Kafka Event Service for Epic E0-S4 Usage-Event Backbone.
    Since Docker is not available locally, this falls back to logging
    events to the terminal exactly as they would be sent to the broker.
    """
    
    def __init__(self):
        # In a real environment, this would initialize aiokafka.AIOKafkaProducer
        self.producer_connected = False
        
    async def connect(self):
        self.producer_connected = True
        logger.info("KafkaEventService (Mock): Connected")
        
    async def disconnect(self):
        self.producer_connected = False
        logger.info("KafkaEventService (Mock): Disconnected")
        
    async def emit_event(self, topic: str, event_type: str, tenant_id: str, payload: Dict[str, Any], correlation_id: str = None):
        """
        Emits a structured usage event.
        """
        event = {
            "event_type": event_type,
            "tenant_id": str(tenant_id),
            "correlation_id": correlation_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "payload": payload
        }
        
        # Fallback to logger
        print(f"\n[KAFKA MOCK] Emitted event to topic '{topic}':")
        print(json.dumps(event, indent=2))
        return True

kafka_service = KafkaEventService()
