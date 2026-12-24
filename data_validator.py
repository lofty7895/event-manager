from pydantic import BaseModel,Field,ConfigDict
from typing import Optional
from datetime import date,time

class OrganisersCreate(BaseModel):
    organiser_name: str
    email_id: str

class OrganisersOut(BaseModel):
    id: int
    organiser_name: str
    email_id: str

class OrganisersRegister(OrganisersCreate):
    id: int=Field(strict=True,ge=10_000,le=99_999)

class EventIn(BaseModel):
    event_id: int= Field(strict=True,ge=10_000,le=99_999)
    name: str=Field(max_length=100)
    description: Optional[str]=None
    event_date: Optional[date]=None
    venue: Optional[str]=Field(default=None,max_length=100)
    contacts: str
    event_time: Optional[time]=None
    organiser: str
    type: str

class EventOut(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    event_id: int
    name: str=Field(max_length=100)
    description: Optional[str]=None
    event_date: Optional[date]=None
    venue: Optional[str]=Field(default=None,max_length=100)
    contacts: str
    event_time: Optional[time]=None
    organiser_id: int
    organiser: str
    type: str
    image_paths: list[str]=Field(default_factory=list)

class EventUpdate(BaseModel):
    name: Optional[str]=Field(default=None,min_length=1,max_length=100)
    description: Optional[str]=None
    event_date: Optional[date]=None
    venue: Optional[str]=Field(default=None,max_length=100)
    contacts: Optional[str]=None
    event_time: Optional[time]=None
    organiser: Optional[str]=None
    type: Optional[str]=None
    remove_image_paths: list[str] = Field(default_factory=list)

