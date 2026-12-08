from pymongo import MongoClient
from pymongo.database import Database
from pymongo import ReturnDocument
from datetime import datetime
from bson.datetime_ms import DatetimeMS
from bson.objectid import ObjectId
from pymongo import ASCENDING
from pymongo.operations import IndexModel
from typing import Optional, overload

from config import logger
from mongo.configure import connect_to_mongo
from urls.hash import hash_url

class HhCollection:
    def __init__(self, db: Database):
        self.collection = db["hh"]
    
    def create_index(self):
        self.collection.create_indexes([
            IndexModel("company"), 
            IndexModel("job_name"),
        ])
        
    def upsert(self, docs: list[dict]) -> tuple[list[ObjectId], list[ObjectId]]:
        ids, new_ids = [], []
        for doc in docs:
            filter = {"company": doc["company"], "job_name": doc["job_name"]}
            update = {"$set": doc}
            exist = self.collection.find_one(filter)
            res = self.collection.find_one_and_update(
                filter, 
                update, 
                upsert=True,
                return_document=ReturnDocument.AFTER
            )
            if exist is None:
                new_ids.append(res["_id"])
            ids.append(res["_id"])

        logger.info(f"Saved {len(ids)} documents in hh collection")
        return ids, new_ids

    def find_by_ids(self, ids: list[ObjectId]):
        return self.collection.find({"_id": {"$in": ids}}, {"_id": 0}).to_list()
    
    
class SearchRasultCollection:
    def __init__(self, client: MongoClient):
        self.db = client["job_name"]
        self.collection = self.db["search_result"]
    
    def create_index(self):
        self.collection.create_index([("hashed_url", ASCENDING)], expireAfterSeconds=86_400)
       
    def save(self, id: str, url: str, job_ids: list[ObjectId]) -> ObjectId:
        hashed_url = hash_url(url)
        filter = {"_id": ObjectId(id)}
        update = {
            "$set": {
            "status": "completed",
            "url": url,
            "hashed_url": hashed_url,
            "jobs": job_ids,
            "updated_at": DatetimeMS(datetime.now())
            }
        }
        self.collection.update_one(filter, update)
        logger.info(f"Search results was updated: {url}")
        return id
    
    def find_by_url(self, url: str) -> Optional[dict]:
        hashed_url = hash_url(url)
        res = self.collection.find_one({"hashed_url": hashed_url})
        return res if res else None
    
    def find_by_id(self, id: str):
        res = self.collection.find_one({"_id": ObjectId(id)})
        return res    
    
       
class Mongo:
    def __init__(self, client: MongoClient):
        self.client = client
        self.db = self.client["job_name"]
        self.hh = HhCollection(self.db)
        self.cache = SearchRasultCollection(self.client)
        
    def create_indexes(self):
        self.hh.create_index()
        self.cache.create_index()
        
    def save(self, id: str, url: str, data: list[dict[str, str]]) -> Optional[list]:
        job_ids, new_ids = self.hh.upsert(data)
        res_id = self.cache.save(id, url, job_ids)
        if new_ids:
            return new_ids, res_id
        return None, res_id
        
    
    def find(self, url: str) -> Optional[ObjectId]:
        if search_doc := self.cache.find_by_url(url):
            res_id = search_doc["_id"]
            logger.info(f"Find cached results for {url}")
            return res_id
        return None