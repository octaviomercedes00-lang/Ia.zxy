from pydantic import BaseModel
from typing import Optional, Dict, Any

class MessageIn(BaseModel):
    user_id: Optional[int] = None
    username: Optional[str] = None
    text: str

class MessageOut(BaseModel):
    text: str
    metadata: Optional[Dict[str, Any]] = {}

class FeedbackIn(BaseModel):
    user_id: Optional[int] = None
    message_id: Optional[int] = None
    rating: int  # 1..5
    comment: Optional[str] = None

class PersonalityOut(BaseModel):
    attrs: Dict[str, float]