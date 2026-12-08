from pika.adapters.blocking_connection import BlockingChannel
from pika.spec import BasicProperties
from bson.objectid import ObjectId
import json

from config import rabbit_cfg
from rabbit.configure import get_rmq_conn
from config import logger

def publish(
    channel: BlockingChannel,
    routing_key: str, 
    body: bytes,
    properties: BasicProperties = None, 
    exchange: str = "", 
):
    try:
        channel.basic_publish(
                exchange=exchange,
                routing_key=routing_key,
                properties=properties,
                body=body
            )
    except Exception as e:
        logger.error(f"Error with send message: {e}")
    
def send_notification(new_job_ids: list[ObjectId], url_params: dict):
    logger.error("Send notification message")
    data = []
    for id in new_job_ids:
        data.append(str(id))
    with get_rmq_conn() as conn:
        with conn.channel() as ch:
            print(url_params)
            publish(
                channel=ch,
                routing_key=rabbit_cfg.MQ_PUBLISH_QUEUE,
                body=json.dumps({
                    "title": "new",
                    "data": data, 
                    "params": url_params,
                })
            )