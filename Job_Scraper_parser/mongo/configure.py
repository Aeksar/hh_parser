from pymongo import MongoClient

from config import mongo_cfg, logger


def connect_to_mongo():
    try:
        client = MongoClient(
            f"mongodb://{mongo_cfg.MONGO_USERNAME}:{mongo_cfg.MONGO_PASSWORD}@{mongo_cfg.MONGO_HOST}:{mongo_cfg.MONGO_PORT}/"
        )
        logger.info("Successful connect to mongo")
        return client
    except Exception as e:
        logger.info(f"Error connecting to mongo: {e}")
        return None


mongo_client = connect_to_mongo()