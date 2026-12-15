
import os
import requests

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    ToolMessage
)

# Load environment variables
load_dotenv()


# ---------------- FASTAPI APP ----------------

app = FastAPI(
    title="CryptoAI Backend",
    description="AI-powered Cryptocurrency Price Assistant",
    version="1.0.0"
)



# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "https://crypto-price-ai-2rd3.onrender.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# ---------------- REQUEST MODELS ----------------

class CryptoRequest(BaseModel):
    symbol: str
    currency: str
    session_id: str


class QuestionRequest(BaseModel):
    question: str
    session_id: str


# ---------------- MESSAGE HISTORY ----------------

# Store separate conversation histories for each session
chat_history = {}


# ---------------- 1. THE TOOL ----------------

@tool
def get_crypto_price(symbol: str, currency: str) -> str:
    """
    Get the current price of one coin.
    symbol is BTC, ETH, DOGE, SOL, XRP or BNB.
    currency is USD or INR.
    """

    symbol = symbol.upper()
    currency = currency.upper()

    allowed_coins = ["BTC", "ETH", "DOGE", "SOL", "XRP", "BNB"]
    allowed_currencies = ["USD", "INR"]

    if symbol not in allowed_coins:
        return "Unsupported cryptocurrency."

    if currency not in allowed_currencies:
        return "Unsupported currency."

    url = f"https://api.coinbase.com/v2/prices/{symbol}-{currency}/spot"

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        data = response.json()

        return data["data"]["amount"]

    except requests.exceptions.RequestException:
        return "Unable to fetch cryptocurrency price."

    except (KeyError, ValueError):
        return "Invalid response from Coinbase API."


tools = [get_crypto_price]

tools_by_name = {
    t.name: t for t in tools
}


# ---------------- 2. INITIALIZE LLM ----------------

llm = init_chat_model(
    "groq:openai/gpt-oss-20b",
    temperature=0
)

llm_with_tools = llm.bind_tools(tools)


# ---------------- 3. CRYPTO AI AGENT ----------------

def crypto_agent(question: str, session_id: str):

    # Get existing conversation history
    if session_id not in chat_history:
        chat_history[session_id] = []

    messages = chat_history[session_id]

    # Add user's new question
    messages.append(
        HumanMessage(content=question)
    )

    # Ask model to process the conversation
    ai_message = llm_with_tools.invoke(messages)

    messages.append(ai_message)

    # Execute requested tools
    for tool_call in ai_message.tool_calls:

        selected_tool = tools_by_name[tool_call["name"]]

        tool_output = selected_tool.invoke(
            tool_call["args"]
        )

        messages.append(
            ToolMessage(
                content=str(tool_output),
                tool_call_id=tool_call["id"]
            )
        )

    # Generate final response
    final_response = llm_with_tools.invoke(messages)

    # Save AI response in conversation history
    messages.append(
        AIMessage(content=final_response.content)
    )

    return final_response.content


# ---------------- 4. HOME ENDPOINT ----------------

@app.get("/")
def home():

    return {
        "message": "Welcome to CryptoAI",
        "status": "Backend is running"
    }


# ---------------- 5. CRYPTO PRICE ENDPOINT ----------------

@app.post("/crypto-price")
def crypto_price(request: CryptoRequest):

    try:

        symbol = request.symbol.upper()
        currency = request.currency.upper()

        if symbol not in ["BTC", "ETH", "DOGE", "SOL", "XRP", "BNB"]:
            raise HTTPException(
                status_code=400,
                detail="Unsupported cryptocurrency"
            )

        if currency not in ["INR", "USD"]:
            raise HTTPException(
                status_code=400,
                detail="Unsupported currency"
            )

        question = (
            f"What is the current price of {symbol} "
            f"in {currency}? Use the get_crypto_price tool."
        )

        answer = crypto_agent(
            question,
            request.session_id
        )

        return {
            "symbol": symbol,
            "currency": currency,
            "session_id": request.session_id,
            "answer": answer
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# ---------------- 6. AI ASSISTANT ENDPOINT ----------------

@app.post("/ask")
def ask_ai(request: QuestionRequest):

    try:

        answer = crypto_agent(
            request.question,
            request.session_id
        )

        return {
            "question": request.question,
            "session_id": request.session_id,
            "answer": answer
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# ---------------- 7. VIEW CHAT HISTORY ----------------

@app.get("/history/{session_id}")
def get_history(session_id: str):

    if session_id not in chat_history:
        return {
            "session_id": session_id,
            "history": []
        }

    history = []

    for message in chat_history[session_id]:

        if isinstance(message, HumanMessage):
            history.append({
                "role": "user",
                "content": message.content
            })

        elif isinstance(message, AIMessage):
            history.append({
                "role": "assistant",
                "content": message.content
            })

    return {
        "session_id": session_id,
        "history": history
    }


# ---------------- 8. CLEAR CHAT HISTORY ----------------

@app.delete("/history/{session_id}")
def clear_history(session_id: str):

    chat_history.pop(session_id, None)

    return {
        "message": "Chat history cleared successfully",
        "session_id": session_id
    }

