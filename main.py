
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime, timezone
import httpx
import uuid
import asyncio
import database
import archive

app = FastAPI(
    title="Local AI Bridge",
    description="A local-first AI conversation bridge",
    version="0.2.0"
)

LM_STUDIO_URL = "http://127.0.0.1:1234/v1/chat/completions"
LOCAL_MODEL = "google/gemma-4-26b-a4b"

## Temporary in-memory conversation storage
## conversations = {}

# Initialize persistent SQLite database
database.initialize_database()

# Prevent overlapping message operations within one conversation
conversation_locks = {}
def get_conversation_lock(conversation_id):

    if conversation_id not in conversation_locks:
        conversation_locks[conversation_id] = asyncio.Lock()

    return conversation_locks[conversation_id]

class ChatRequest(BaseModel):
    message: str = Field(min_length=1)

class ConversationRequest(BaseModel):
    provider: str = "lm_studio"
    model: str = LOCAL_MODEL


def current_time():
    return datetime.now(timezone.utc).isoformat()


async def call_lm_studio(messages, model):

    payload = {
        "model": model,
        "messages": messages,
        "stream": False
    }

    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(
                LM_STUDIO_URL,
                json=payload
            )

            response.raise_for_status()
            result = response.json()

        return result

    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to LM Studio."
        )

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="LM Studio inference timed out."
        )

    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=502,
            detail=f"LM Studio returned HTTP {error.response.status_code}."
        )


@app.get("/")
async def root():
    return {
        "application": "Local AI Bridge",
        "status": "running",
        "version": "0.2.0"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


# Create a new conversation
@app.post("/conversations")
async def create_conversation(request: ConversationRequest):

    conversation_id = str(uuid.uuid4())
    timestamp = current_time()

    if request.provider != "lm_studio":
        raise HTTPException(
            status_code=400,
            detail="Unsupported provider. Currently supported: lm_studio."
        )

    database.create_conversation(
        conversation_id,
        "New conversation",
        request.provider,
        request.model,
        timestamp
    )

    conversation_locks[conversation_id] = asyncio.Lock()

    return {
        "conversation_id": conversation_id,
        "status": "created"
    }


# List all conversations
@app.get("/conversations")
async def list_conversations():

    return database.list_conversations()


# Retrieve a conversation and its history
@app.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):

    conversation = database.get_conversation(conversation_id)

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    return conversation


# Send a message within a conversation
@app.post("/conversations/{conversation_id}/messages")
async def send_message(
    conversation_id: str,
    request: ChatRequest
):

    async with get_conversation_lock(conversation_id):

        conversation = database.get_conversation(conversation_id)

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )
        if conversation["provider"] != "lm_studio":
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported provider: {conversation['provider']}"
            )

        message = request.message.strip()

        if not message:
            raise HTTPException(
                status_code=422,
                detail="Message cannot be empty."
            )

        # Reconstruct conversation history for LM Studio
        history = [
            {
                "role": item["role"],
                "content": item["content"]
            }
            for item in conversation["messages"]
        ]

        # Add the current user message temporarily
        history.append({
            "role": "user",
            "content": message
        })

        # Request inference from LM Studio

        result = await call_lm_studio(
            history,
            conversation["model"]
        )

        try:
            assistant_content = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise HTTPException(
                status_code=502,
                detail="Unexpected response from LM Studio."
            )

        timestamp = current_time()

        # Set title only for the first exchange
        title = None

        if len(conversation["messages"]) == 0:
            title = message[:60]

        # Persist the complete exchange atomically
        database.add_exchange(
            conversation_id,
            message,
            assistant_content,
            timestamp,
            title
        )
        # Update Markdown archive after successful database commit
        try:
            archive.export_conversation(conversation_id)
        except Exception as error:
            print(
                f"Markdown archive update failed "
                f"for {conversation_id}: {error}"
            )
        return {
            "conversation_id": conversation_id,
            "model": result.get("model", LOCAL_MODEL),
            "response": assistant_content,
            "usage": result.get("usage", {})
        }
# Recover all Markdown conversation archives
@app.post("/archives/recover")
async def recover_archives():

    result = archive.export_all_conversations()

    return {
        "status": "completed",
        **result
    }
# Delete a conversation and its Markdown archive
@app.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):

    deleted = database.delete_conversation(conversation_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    archive_path = archive.ARCHIVE_DIR / f"{conversation_id}.md"

    try:
        if archive_path.exists():
            archive_path.unlink()
    except OSError as error:
        print(
            f"Markdown archive deletion failed "
            f"for {conversation_id}: {error}"
        )

    conversation_locks.pop(conversation_id, None)

    return {
        "conversation_id": conversation_id,
        "status": "deleted"
    }