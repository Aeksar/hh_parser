from pika.adapters.blocking_connection import BlockingChannel
from pika.spec import Basic, BasicProperties
import json

from config import rabbit_cfg, logger
from parsers.hh import HhParser
from rabbit.produce import publish
from mongo import SearchRasultCollection, mongo_client

def process_message(
    ch: BlockingChannel, 
    methods: Basic.Deliver, 
    propeties: BasicProperties,
    body: bytes
):
    try:
        logger.info("Process new message")
        body = body.decode()
        payload: dict = json.loads(body)
        if payload["title"] == "hh":
            options: dict = payload.get("options")
            task_id = payload["task_id"]
            doc = SearchRasultCollection(mongo_client).find_by_id(task_id)
            params: dict = doc["parameters"]
            if options and options.get("only_new"):
                HhParser().parse(task_id, options, **params)
                return
            res_id = HhParser().parse(task_id, **params)
            ch.basic_ack(delivery_tag=methods.delivery_tag)
            publish(
                channel=ch,
                exchange="",
                routing_key=propeties.reply_to,
                properties=BasicProperties(correlation_id=propeties.correlation_id),
                body=json.dumps({"title": "parse", "result_id": res_id})
            )
    except Exception as e:
        logger.error(f"Error with process message: {e}")


def consume_message(channel: BlockingChannel):
    channel.basic_qos(prefetch_count=1)
    args = {"x-message-ttl" : rabbit_cfg.MQ_TTL}
    channel.queue_declare(queue=rabbit_cfg.MQ_CONSUME_QUEUE, arguments=args)
    channel.basic_consume(
        queue=rabbit_cfg.MQ_CONSUME_QUEUE,
        on_message_callback=process_message,
    )
    channel.start_consuming()
    