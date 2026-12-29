from fastapi import APIRouter, Query
from pydantic import BaseModel

from .. import places

router = APIRouter(prefix="/places", tags=["places"])


class CityResult(BaseModel):
    id: int
    name: str
    province: str


@router.get("/countries", response_model=list[str])
def list_countries():
    return places.countries()


@router.get("/cities", response_model=list[CityResult])
def find_cities(country: str = Query(max_length=100), q: str = Query(max_length=100)):
    return [city._asdict() for city in places.search_cities(country, q)]
