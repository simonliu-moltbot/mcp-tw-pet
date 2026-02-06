import requests
import time
from typing import List, Dict, Any, Optional

API_URL = "https://data.moa.gov.tw/Service/OpenData/TransService.aspx?UnitId=QcbUEzN6E6DL"
CACHE_DURATION = 3600  # 1 hour
_CACHE: Dict[str, Any] = {"timestamp": 0, "data": []}

def fetch_data() -> List[Dict[str, Any]]:
    """Fetch data from the Open Data API with simple in-memory caching."""
    global _CACHE
    now = time.time()
    if now - _CACHE["timestamp"] < CACHE_DURATION and _CACHE["data"]:
        return _CACHE["data"]

    try:
        response = requests.get(API_URL, timeout=30)
        response.raise_for_status()
        data = response.json()
        _CACHE = {"timestamp": now, "data": data}
        return data
    except Exception as e:
        print(f"Error fetching data: {e}", file=sys.stderr) # Will fix sys import
        if _CACHE["data"]:
            return _CACHE["data"] # Return stale data if fetch fails
        return []

import sys # Import here to be safe

def get_unique_shelters() -> List[str]:
    data = fetch_data()
    shelters = set()
    for item in data:
        place = item.get("animal_place", "").strip()
        if place:
            shelters.add(place)
    return sorted(list(shelters))

def search_animals(
    kind: Optional[str] = None,
    city: Optional[str] = None,
    sex: Optional[str] = None,
    body_type: Optional[str] = None,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """
    Search for animals.
    kind: 狗 (Dog), 貓 (Cat), or others.
    city: Partial match for shelter address/name (e.g., "臺北", "高雄").
    sex: M (Male), F (Female), N (Not Identified).
    body_type: MINI, SMALL, MEDIUM, BIG.
    """
    data = fetch_data()
    results = []
    
    for item in data:
        # Check Kind
        if kind and kind not in item.get("animal_kind", ""):
            continue
            
        # Check City (in animal_place)
        if city:
            # Handle 臺 vs 台
            place = item.get("animal_place", "")
            if city.replace("台", "臺") not in place.replace("台", "臺"):
                continue
        
        # Check Sex
        if sex and item.get("animal_sex", "") != sex:
            continue
            
        # Check Body Type
        if body_type and item.get("animal_bodytype", "") != body_type:
            continue
            
        # Format the item for better readability
        formatted_item = {
            "id": item.get("animal_id"),
            "kind": item.get("animal_kind"),
            "variety": item.get("animal_Variety", "").strip(),
            "sex": item.get("animal_sex"),
            "body_type": item.get("animal_bodytype"),
            "color": item.get("animal_colour"),
            "age": item.get("animal_age"), # CHILD/ADULT
            "place": item.get("animal_place"),
            "photo": item.get("album_file"),
            "status": item.get("animal_status"), # OPEN
            "remark": item.get("animal_remark", "").strip(),
            "open_date": item.get("animal_opendate")
        }
        results.append(formatted_item)
        
        if len(results) >= limit:
            break
            
    return results
