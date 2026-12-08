import pika

from config import rabbit_cfg


rmq_params = pika.ConnectionParameters(
    host=rabbit_cfg.RMQ_HOST,
    port=rabbit_cfg.RMG_PORT,
    credentials=pika.PlainCredentials(rabbit_cfg.RMQ_USER, rabbit_cfg.RMQ_PWD)
)

def get_rmq_conn() -> pika.BlockingConnection:
    return pika.BlockingConnection(parameters=rmq_params)


