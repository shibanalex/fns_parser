from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime


@dataclass
class Person:
    name: str
    inn: Optional[str] = None

@dataclass
class Organization:
    name: str
    inn: Optional[str] = None
    ogrn: Optional[str] = None
    okved: Optional[str] = None
    status: Optional[str] = None

@dataclass
class PersonWithOrganizations:
    person: Person
    organizations: List[Organization]

@dataclass
class RequestDTO:
    search_string: str

@dataclass
class ResponseDTO:
    success: bool
    error: Optional[str]
    duration: float
    collect_time: str
    total: int
    entities: List[PersonWithOrganizations] = None  
    
    
    def to_dict(self):
        base = {
            "success": self.success,
            "error": self.error,
            "duration": round(self.duration, 2),
            "collect_time": self.collect_time,
            "total": self.total
        }
        if self.entities is not None:
            base["entities"] = [
                {
                    "person": {"name": e.person.name, "inn": e.person.inn},
                    "organizations": [
                        {
                            "name": org.name, 
                            "inn": org.inn, 
                            "ogrn": org.ogrn, 
                            "okved": org.okved, 
                            "status": org.status
                        } for org in e.organizations
                    ]
                }
                for e in self.entities
            ]
        return base

@dataclass
class FullSearchResponse:
    request: RequestDTO
    response: ResponseDTO
    
    def to_dict(self):
        return {
            "request": {"search_string": self.request.search_string},
            "response": self.response.to_dict()
        }