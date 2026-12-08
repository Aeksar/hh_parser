from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as ec

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import MessagesPlaceholder, ChatPromptTemplate
from pydantic import BaseModel, Field
from langchain_ollama import ChatOllama

from bs4 import BeautifulSoup
from bs4.element import Tag
import re

from config import logger


def get_page_data(browser: webdriver.Chrome) -> list[dict]:
    WebDriverWait(browser, 3).until(
        ec.visibility_of_element_located((By.CSS_SELECTOR, 'div[data-qa="vacancy-serp__vacancy"]'))
    )
    html_src = browser.page_source
    soup = BeautifulSoup(html_src, "html.parser")

    jobs_place = soup.find("main", {"class": "vacancy-serp-content"})
    if not jobs_place:
        logger.error("Не удалось найти main с классом vacancy-serp-content")
        return

    jobs = jobs_place.find_all("div", {"class": "magritte-redesign"})
    page_data = []
    for job in jobs:
        item_data = get_job_data(job)
        page_data.append(item_data)
        
    
    return page_data


def get_job_data(job: Tag):

    def clean_string(raw_string: str):
        res = re.sub(r"[^\S ]", "", raw_string)
        return res

    salary = job.find("span", class_=lambda x: x and 'magritte-text___pbpft_' in x and 'magritte-text_style-primary___AQ7MW_' in x and 'magritte-text_typography-label-1-regular___pi3R-_' in x)
    company = job.find("span", {"data-qa": "vacancy-serp__vacancy-employer-text"})
    city = job.find("span", {"data-qa": "vacancy-serp__vacancy-address"})
    
    header = job.find("a")
    if header:
        link = header.get(key="href")
        
    item_data = {}
    item_data["company"] = clean_string(company.text) if company else None
    item_data["job_name"] = clean_string(header.text) if header else None
    item_data["city"] = clean_string(city.text) if city else None
    item_data["link"] = link.split("?")[0]
    item_data["salary"] = clean_string(salary.text) if salary else None
    logger.debug(f"Scraped job with title: {header.text}")
    return item_data


def get_job_data_ai(job_description: str):
    class ParserOutput(BaseModel):
        name: str = Field(description="The name of vacancy")
        salary: str = Field(description="The salary of vacancy not include whitespace, example 10 000 ₽; 100 000 ₽ - 200 000 ₽", default=None)
        expirience: str = Field(description="The expirience of vacancy, example: Опыт 1-3 года")
        company: str = Field(description="The company which publishes the vacancy")
        rating: str = Field(description="The rating of company, example: 4.5")
        city: str = Field(description="The city of vacancy like Воронеж, Москва, Санкт-Петербург, Екатеринбург")
        other_data: str = Field(description="The other data of vacancy, which dont included in other fields or repitable fields")
    
    llm = ChatOllama(
        model="qwen3:8b",
        temperature=0.3,
        reasoning=False
    )

    parser = PydanticOutputParser(pydantic_object=ParserOutput)

    messages = [
        ("system", "Handle the user query.\n{format_instructions}"),
        ("human", "{user_query}")
    ]
    prompt_template = ChatPromptTemplate(messages)
    chain = prompt_template | llm | parser

    data: ParserOutput = chain.invoke({
            "format_instructions": parser.get_format_instructions(),
            "user_query": job_description
        })
    return data.model_dump()

