from enum import Enum
import requests
import json


class Experience(Enum):
    NO_EXPERIENCE = "noExperience"
    BETWEEN_1_AND_3 = "between1And3"
    BETWEEN_3_AND_6 = "between3And6"
    MORE_THAN_6 = "moreThan6"
    

class Education(Enum):
    NOT_REQUIRED_OR_NOT_SPECIFIED = "not_required_or_not_specified"
    SPECIAL_SECONDARY = "special_secondary"
    HIGHER = "higher"
   
     
class EmploymentForm(Enum):
    FULL = "FULL"
    PART = "PART"
    SHIFT = "FLY_IN_FLY_OUT"
    PROJECT = "PROJECT"
    
    
def request_areas():
    content = requests.get("https://api.hh.ru/areas").json()[0]["areas"]

    areas = {}
    for item in content:
        areas[item["name"]] = item["id"]
        if i_areas := item["areas"]:
            for i_item in i_areas:
                areas[i_item["name"]] = i_item["id"]
                
    with open("data/areas.json", "w") as f:
        json.dump(areas, f, indent=4)


def load_areas() -> dict[str, str]:
    with open("data/areas.json", "r") as f:
        content = json.load(f)
        return content
    

def set_params(url: str, **params) -> str:
    if city := params.pop("city", None):
        city = city.capitalize()
        areas = load_areas()
        id_city = areas.get(city)
        url += f"&area={id_city}"
    if salary := params.pop("salary", None):
        url += f"&salary={salary}&only_with_salary=true"
    if experience := params.pop("experience", None):
        if experience.isdigit():
            experience = int(experience)
            if experience < 1: url += "&experience=noExperience"
            elif 1 <= experience < 3: url += "&experience=between1And3"
            elif 3 <= experience < 6: url += "&experience=between3And6"
            elif 6 <= experience: url += "&experience=moreThan6"
        
    for k, v in params.items():
        url += f"&{k}={v}"
        
    return url


def get_params(url: str):
    string_data = url.split("?")[1].split("&")
    params = {}
    for el in string_data:
        k, v = el.split("=")
        params[k] = v
    return params

    