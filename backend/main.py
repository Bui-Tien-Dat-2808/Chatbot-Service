import json
import os
from urllib import error as urllib_error
from urllib import request as urllib_request

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import and_, desc, or_
from sqlalchemy.orm import Session
from sqlalchemy.orm import selectinload
from jose import jwt, JWTError
from database import engine, Base, SessionLocal
import models
import schemas
import security


def load_env_file(env_path: str) -> None:
    if not os.path.exists(env_path):
        return

    with open(env_path, "r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")

            if key and key not in os.environ:
                os.environ[key] = value


ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_env_file(os.path.join(ROOT_DIR, ".env"))

# Auto-create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Chatbot Service API", version="1.0.0")

# Configure CORS for NuxtJS frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3030",
        "http://127.0.0.1:3030",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# OAuth2 scheme for extracting the token from the Authorization header
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.5").strip() or "gpt-5.5"
OPENAI_API_URL = os.getenv(
    "OPENAI_API_URL",
    "https://api.openai.com/v1/chat/completions",
).strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
GEMINI_API_URL = os.getenv(
    "GEMINI_API_URL",
    "https://generativelanguage.googleapis.com/v1beta",
).strip().rstrip("/")
SYSTEM_PROMPT = os.getenv(
    "OPENAI_SYSTEM_PROMPT",
    "You are a helpful, concise Vietnamese chatbot for a fullstack chatbot service.",
).strip()

# Dependency to get the database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Dependency to get the current authenticated user
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Decode the JWT token to get the username
        payload = jwt.decode(token, security.SECRET_KEY, algorithms=[security.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    # Fetch the user from the database
    user = db.query(models.User).filter(models.User.username == username).first()
    if user is None:
        raise credentials_exception
    return user


def build_conversation_title(content: str) -> str:
    title = " ".join(content.strip().split())
    if not title:
        return "New Chat"
    if len(title) > 48:
        return f"{title[:48].rstrip()}..."
    return title


def get_owned_conversation(db: Session, conversation_id: int, user_id: int) -> models.Conversation:
    conversation = db.query(models.Conversation).filter(
        models.Conversation.id == conversation_id,
        models.Conversation.user_id == user_id,
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


def get_owned_message(db: Session, message_id: int, user_id: int) -> models.Message:
    message = (
        db.query(models.Message)
        .join(models.Conversation)
        .filter(
            models.Message.id == message_id,
            models.Conversation.user_id == user_id,
        )
        .first()
    )
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return message


def delete_messages_after(db: Session, conversation_id: int, pivot_message: models.Message) -> None:
    trailing_messages = (
        db.query(models.Message)
        .filter(
            models.Message.conversation_id == conversation_id,
            or_(
                models.Message.created_at > pivot_message.created_at,
                and_(
                    models.Message.created_at == pivot_message.created_at,
                    models.Message.id > pivot_message.id,
                ),
            ),
        )
        .all()
    )

    for trailing_message in trailing_messages:
        db.delete(trailing_message)


def call_openai_chat(messages: list[dict[str, str]]) -> str:
    if not OPENAI_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="OPENAI_API_KEY is not configured. Put a real key in the project .env file and restart the backend.",
        )

    payload = json.dumps({
        "model": OPENAI_MODEL,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *messages],
        "temperature": 0.7,
    }).encode("utf-8")

    request = urllib_request.Request(
        OPENAI_API_URL,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {OPENAI_API_KEY}",
        },
    )

    try:
        with urllib_request.urlopen(request, timeout=90) as response:
            response_body = response.read().decode("utf-8")
    except urllib_error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace") if exc.fp else str(exc)
        if exc.code == 429:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    "OpenAI quota/billing error: your project has no available quota. "
                    "Add billing or credits in the OpenAI dashboard, then restart the backend."
                ),
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"OpenAI API error ({exc.code}): {error_body}",
        ) from exc
    except urllib_error.URLError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"OpenAI network error: {exc.reason}",
        ) from exc

    try:
        data = json.loads(response_body)
        choice = data["choices"][0]
        message = choice["message"]["content"]
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="OpenAI returned an unexpected response shape",
        ) from exc

    if isinstance(message, list):
        return "".join(
            part.get("text", "")
            for part in message
            if isinstance(part, dict)
        ).strip()

    return str(message).strip()


def call_gemini_chat(messages: list[dict[str, str]]) -> str:
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="GEMINI_API_KEY is not configured. Put a real key in the project .env file and restart the backend.",
        )

    contents = []
    for message in messages:
        role = "model" if message["role"] == "assistant" else "user"
        contents.append({
            "role": role,
            "parts": [{"text": message["content"]}],
        })

    payload = json.dumps({
        "systemInstruction": {
            "parts": [{"text": SYSTEM_PROMPT}],
        },
        "contents": contents,
    }).encode("utf-8")

    request = urllib_request.Request(
        f"{GEMINI_API_URL}/models/{GEMINI_MODEL}:generateContent",
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_API_KEY,
        },
    )

    try:
        with urllib_request.urlopen(request, timeout=90) as response:
            response_body = response.read().decode("utf-8")
    except urllib_error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace") if exc.fp else str(exc)
        if exc.code == 429:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Gemini quota/billing error: your project has exceeded its rate limit or quota."
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gemini API error ({exc.code}): {error_body}",
        ) from exc
    except urllib_error.URLError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gemini network error: {exc.reason}",
        ) from exc

    try:
        data = json.loads(response_body)
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini returned an unexpected response shape",
        ) from exc

    return "".join(
        part.get("text", "")
        for part in parts
        if isinstance(part, dict)
    ).strip()


def refresh_conversation_title_from_messages(
    db: Session,
    conversation_id: int,
    previous_message_content: str | None = None,
) -> None:
    first_user_message = (
        db.query(models.Message)
        .filter(
            models.Message.conversation_id == conversation_id,
            models.Message.role == "user",
        )
        .order_by(models.Message.created_at.asc(), models.Message.id.asc())
        .first()
    )

    conversation = db.query(models.Conversation).filter(models.Conversation.id == conversation_id).first()
    if not conversation:
        return

    if previous_message_content is not None:
        previous_title = build_conversation_title(previous_message_content)
        if conversation.title not in {previous_title, "New Chat"}:
            return

    conversation.title = (
        build_conversation_title(first_user_message.content)
        if first_user_message
        else "New Chat"
    )
    db.add(conversation)
    db.commit()



@app.get("/")
def read_root():
    return {
        "message": "Xin chào! Backend FastAPI đã hoạt động thành công."
    }

@app.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    # Check if user already exists by email or username
    existing_user = db.query(models.User).filter(
        (models.User.email == user.email) | (models.User.username == user.username)
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email or username already registered"
        )
    
    # Create new user and hash the password
    hashed_password = security.get_password_hash(user.password)
    db_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return db_user

@app.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # Find user by username
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    
    # Verify user existence and password
    if not user or not security.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Generate and return JWT token
    access_token = security.create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

# Get current user information (Protected Route)
@app.get("/users/me", response_model=schemas.UserResponse)
def read_users_me(current_user: models.User = Depends(get_current_user)):
    return current_user

# --- Chat Routes ---

@app.post("/conversations", response_model=schemas.ConversationResponse)
def create_conversation(conversation: schemas.ConversationCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    db_conversation = models.Conversation(title=conversation.title, user_id=current_user.id)
    db.add(db_conversation)
    db.commit()
    db.refresh(db_conversation)
    return db_conversation


@app.patch("/conversations/{conversation_id}", response_model=schemas.ConversationResponse)
def update_conversation(
    conversation_id: int,
    payload: schemas.ConversationUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    conversation = get_owned_conversation(db, conversation_id, current_user.id)
    conversation.title = payload.title.strip()
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


@app.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    conversation = get_owned_conversation(db, conversation_id, current_user.id)

    db.query(models.Message).filter(models.Message.conversation_id == conversation.id).delete(synchronize_session=False)
    db.delete(conversation)
    db.commit()
    return None

@app.get("/conversations", response_model=list[schemas.ConversationResponse])
def get_conversations(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return (
        db.query(models.Conversation)
        .options(selectinload(models.Conversation.messages))
        .filter(models.Conversation.user_id == current_user.id)
        .order_by(desc(models.Conversation.created_at))
        .all()
    )

@app.post("/conversations/{conversation_id}/messages", response_model=schemas.MessageResponse)
def create_message(conversation_id: int, message: schemas.MessageCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Kiểm tra xem conversation này có thuộc về user hiện tại không
    conversation = db.query(models.Conversation).filter(models.Conversation.id == conversation_id, models.Conversation.user_id == current_user.id).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    db_message = models.Message(
        conversation_id=conversation_id,
        role=message.role,
        content=message.content
    )
    db.add(db_message)
    db.commit()
    db.refresh(db_message)
    return db_message


@app.patch("/messages/{message_id}", response_model=schemas.MessageResponse)
def update_message(
    message_id: int,
    payload: schemas.MessageUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    message = get_owned_message(db, message_id, current_user.id)
    if message.role != "user":
        raise HTTPException(status_code=400, detail="Only user messages can be edited")

    original_content = message.content
    message.content = payload.content.strip()
    db.add(message)
    db.commit()
    db.refresh(message)

    delete_messages_after(db, message.conversation_id, message)
    refresh_conversation_title_from_messages(db, message.conversation_id, original_content)

    return message


@app.delete("/messages/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_message(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    message = get_owned_message(db, message_id, current_user.id)
    if message.role != "user":
        raise HTTPException(status_code=400, detail="Only user messages can be deleted")

    original_content = message.content
    conversation_id = message.conversation_id
    delete_messages_after(db, conversation_id, message)
    db.delete(message)
    db.commit()
    refresh_conversation_title_from_messages(db, conversation_id, original_content)
    return None


@app.post("/conversations/{conversation_id}/chat", response_model=schemas.ChatResponse)
def chat(
    conversation_id: int,
    payload: schemas.ChatRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    conversation = db.query(models.Conversation).filter(
        models.Conversation.id == conversation_id,
        models.Conversation.user_id == current_user.id
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    ordered_messages = (
        db.query(models.Message)
        .filter(models.Message.conversation_id == conversation_id)
        .order_by(models.Message.created_at.asc(), models.Message.id.asc())
        .all()
    )

    chat_messages = [
        {"role": msg.role, "content": msg.content}
        for msg in ordered_messages
        if msg.role in {"user", "assistant"}
    ]
    
    # Add current user message to context before calling AI
    chat_messages.append({"role": "user", "content": payload.content})

    # Call AI provider (HTTPExceptions will propagate automatically)
    if payload.provider == "gemini":
        assistant_content = call_gemini_chat(chat_messages)
    else:
        assistant_content = call_openai_chat(chat_messages)

    # AI succeeded, now save both messages to DB
    user_message = models.Message(
        conversation_id=conversation_id,
        role="user",
        content=payload.content
    )
    db.add(user_message)

    assistant_message = models.Message(
        conversation_id=conversation_id,
        role="assistant",
        content=assistant_content
    )
    db.add(assistant_message)

    if conversation.title == "New Chat":
        conversation.title = build_conversation_title(payload.content)
        db.add(conversation)

    db.commit()
    db.refresh(user_message)
    db.refresh(assistant_message)

    return {
        "conversation_id": conversation_id,
        "user_message": user_message,
        "assistant_message": assistant_message,
    }

@app.get("/conversations/{conversation_id}/messages", response_model=list[schemas.MessageResponse])
def get_messages(conversation_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Kiểm tra xem conversation này có thuộc về user hiện tại không
    conversation = db.query(models.Conversation).filter(models.Conversation.id == conversation_id, models.Conversation.user_id == current_user.id).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return (
        db.query(models.Message)
        .filter(models.Message.conversation_id == conversation_id)
        .order_by(models.Message.created_at.asc(), models.Message.id.asc())
        .all()
    )
