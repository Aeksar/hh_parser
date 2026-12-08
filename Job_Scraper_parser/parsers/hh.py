from selenium import webdriver
from selenium.webdriver.common.by import By
from math import ceil
from typing import Optional
from bson.objectid import ObjectId
import re

from urls.hh import set_params, get_params
from vacancy.hh import get_page_data
from mongo import Mongo, mongo_client
from parsers.options import get_driver_options
from config import logger, HH_URL
from rabbit.produce import send_notification


class HhParser:
    def __init__(self):
        self.base_url = HH_URL
        self.driver = webdriver.Chrome(options=get_driver_options())
        self.mongo = Mongo(mongo_client)

    def parse(self, task_id: str, options: Optional[dict]=dict(), **url_params) -> Optional[ObjectId]:
        try:
            url = set_params(self.base_url, **url_params)
            only_new = options.get("only_new")
            if only_new:
                if cached_id := self.mongo.find(url):
                    return cached_id
            res = self._parse(url)
            if res:
                new, res_id = self.mongo.save(task_id, url, res)
                if new and only_new:
                    send_notification(new, url_params)
                    return
                return res_id
            return []
        except Exception as e:
            logger.error(f"Error with parse {url}: {e}")
    
    def _parse(self, url: str) -> Optional[list[dict]]:
        with self.driver as browser:
            try:
                browser.get(url)       
                count_place = browser.find_element(By.CSS_SELECTOR, 'h1[data-qa="title"]')
                logger.debug(count_place.text)
                
                job_count = re.search(r"\d+", count_place.text)
                if job_count:
                    page_count = ceil(int(job_count.group()) / 50)
                    full_data = []
                    for page in range(page_count):
                        url = browser.current_url
                        url = re.sub(r"&page=\d+", "", url)
                        new_url = url + f"&page={page}"
                        browser.get(new_url)
                        logger.info(f"Start scrap {url}")
                        page_data = get_page_data(browser)
                        full_data.extend(page_data)             
      
                    return full_data
                return None
                        
            except Exception as e:
                logger.error(f"Error with parse {url}: {e}")
