from pydantic import BaseModel

class CallRequest(BaseModel):
    name: str
    phone: str
