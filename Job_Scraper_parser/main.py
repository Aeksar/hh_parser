import asyncio

from rabbit import consume_message, get_rmq_conn
from urls.hh.query_params import request_areas
from mongo import Mongo, mongo_client

def main():
    Mongo(mongo_client).create_indexes()
    request_areas()  
    with get_rmq_conn() as conn:
        with conn.channel() as channel:
            consume_message(channel=channel)

if __name__ == "__main__":
    main()
