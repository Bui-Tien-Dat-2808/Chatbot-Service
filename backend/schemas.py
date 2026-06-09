from pydantic import BaseModel, Field
from datetime import datetime

# Base User schema containing common attributes
class UserBase(BaseModel):
    username: str
    email: str

# Schema for user registration request
class UserCreate(UserBase):
    password: str = Field(max_length=72)

# Schema for returning user data (excluding password)
class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# Schema for JWT authentication token
class Token(BaseModel):
    access_token: str
    token_type: str

# --- Chat Schemas ---

class ChatRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    provider: str = Field(default="openai", pattern="^(openai|gemini)$")

class MessageBase(BaseModel):
    role: str
    content: str

class MessageCreate(MessageBase):
    pass

class MessageResponse(MessageBase):
    id: int
    conversation_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class ConversationBase(BaseModel):
    title: str = "New Chat"

class ConversationCreate(ConversationBase):
    pass

class ConversationUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=255)

class ConversationResponse(ConversationBase):
    id: int
    user_id: int
    created_at: datetime
    messages: list[MessageResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    conversation_id: int
    user_message: MessageResponse
    assistant_message: MessageResponse


class MessageUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
