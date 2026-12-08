from dotenv import load_dotenv
import os


load_dotenv()

class mongo_cfg:
    MONGO_USERNAME=os.getenv("MONGO_INITDB_ROOT_USERNAME")
    MONGO_PASSWORD=os.getenv("MONGO_INITDB_ROOT_PASSWORD")
    MONGO_DATABASE=os.getenv("MONGO_INITDB_DATABASE")
    MONGO_HOST=os.getenv("MONGO_HOST")
    MONGO_PORT=os.getenv("MONGO_PORT")
    
    
class rabbit_cfg:
    RMQ_HOST = os.getenv("RMQ_HOST")
    RMG_PORT = os.getenv("RMG_PORT")
    RMQ_PWD = os.getenv("RMQ_PWD")
    RMQ_USER = os.getenv("RMQ_USER")
    
    MQ_CONSUME_QUEUE = os.getenv("MQ_CONSUME_QUEUE")
    MQ_PUBLISH_QUEUE = os.getenv("MQ_PUBLISH_QUEUE")
    MQ_TTL = int(os.getenv("MQ_TTL"))

    
HH_URL = "https://voronezh.hh.ru/search/vacancy?&page=0"