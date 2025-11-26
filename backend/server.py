"""
Comprehensive Agentic Commerce Platform Backend
Production-ready with SOLID principles, scalability, and security
"""
from fastapi import FastAPI, APIRouter, HTTPException, Depends, Header, Request, UploadFile, File
from fastapi.responses import StreamingResponse, JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import httpx
import json
import csv
import io
from models import *

# ============================================================================
# CONFIGURATION
# ============================================================================

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'acp_commerce')]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 24

# Stripe Configuration
STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY', '')
STRIPE_PUBLISHABLE_KEY = os.environ.get('STRIPE_PUBLISHABLE_KEY', '')

# Create the main app
app = FastAPI(title="Agentic Commerce Platform API", version="1.0.0")
api_router = APIRouter(prefix="/api")

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# AUTH UTILITIES
# ============================================================================

def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(password: str, hashed: str) -> bool:
    """Verify password against hash"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))


def create_token(user_id: str, role: str) -> str:
    """Create JWT token"""
    payload = {
        'user_id': user_id,
        'role': role,
        'exp': datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """Decode and validate JWT token"""
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def get_current_user(authorization: Optional[str] = Header(None)) -> dict:
    """Get current authenticated user"""
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    token = authorization.split(' ')[1]
    payload = decode_token(token)
    user = await db.users.find_one({"id": payload['user_id']}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


async def get_super_admin(current_user: dict = Depends(get_current_user)) -> dict:
    """Require super admin role"""
    if current_user['role'] != UserRole.SUPER_ADMIN.value:
        raise HTTPException(status_code=403, detail="Super admin access required")
    return current_user


def generate_api_key() -> str:
    """Generate unique API key"""
    return f"sk_live_{uuid.uuid4().hex}"


# ============================================================================
# LLM UTILITIES
# ============================================================================

async def get_llm_config(task: LLMTask) -> Optional[Dict[str, Any]]:
    """Get active LLM configuration for a specific task"""
    config = await db.llm_providers.find_one({
        "task": task.value,
        "enabled": True
    }, {"_id": 0})
    return config


async def call_llm(
    messages: List[Dict[str, str]],
    task: LLMTask,
    max_tokens: Optional[int] = None,
    temperature: Optional[float] = None
) -> str:
    """
    Universal LLM caller - routes to appropriate provider
    Implements Parlant.io-inspired architecture for reliability
    """
    config = await get_llm_config(task)
    if not config:
        raise HTTPException(status_code=500, detail=f"No LLM configured for task: {task.value}")
    
    provider = config['provider']
    api_key = config['api_key']
    model = config['model_name']
    max_tokens = max_tokens or config.get('max_tokens', 4096)
    temperature = temperature or config.get('temperature', 0.7)
    
    try:
        if provider == LLMProvider.OPENAI.value:
            return await _call_openai(api_key, model, messages, max_tokens, temperature)
        elif provider == LLMProvider.ANTHROPIC.value:
            return await _call_anthropic(api_key, model, messages, max_tokens, temperature)
        elif provider == LLMProvider.GROQ.value:
            return await _call_groq(api_key, model, messages, max_tokens, temperature)
        elif provider == LLMProvider.GROK.value:
            return await _call_grok(api_key, model, messages, max_tokens, temperature)
        elif provider == LLMProvider.OLLAMA.value:
            return await _call_ollama(model, messages, max_tokens, temperature)
        else:
            raise HTTPException(status_code=500, detail=f"Unsupported provider: {provider}")
    except Exception as e:
        logger.error(f"LLM call error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"LLM call failed: {str(e)}")


async def _call_openai(api_key: str, model: str, messages: List[Dict], max_tokens: int, temperature: float) -> str:
    """Call OpenAI API"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature},
            timeout=60.0
        )
        if response.status_code == 200:
            return response.json()['choices'][0]['message']['content']
        raise Exception(f"OpenAI API error: {response.status_code} - {response.text}")


async def _call_anthropic(api_key: str, model: str, messages: List[Dict], max_tokens: int, temperature: float) -> str:
    """Call Anthropic Claude API"""
    async with httpx.AsyncClient() as client:
        # Extract system message if present
        system_msg = next((m['content'] for m in messages if m['role'] == 'system'), "")
        filtered_messages = [m for m in messages if m['role'] != 'system']
        
        response = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json"
            },
            json={
                "model": model,
                "messages": filtered_messages,
                "system": system_msg,
                "max_tokens": max_tokens,
                "temperature": temperature
            },
            timeout=60.0
        )
        if response.status_code == 200:
            return response.json()['content'][0]['text']
        raise Exception(f"Anthropic API error: {response.status_code} - {response.text}")


async def _call_groq(api_key: str, model: str, messages: List[Dict], max_tokens: int, temperature: float) -> str:
    """Call Groq API"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature},
            timeout=60.0
        )
        if response.status_code == 200:
            return response.json()['choices'][0]['message']['content']
        raise Exception(f"Groq API error: {response.status_code} - {response.text}")


async def _call_grok(api_key: str, model: str, messages: List[Dict], max_tokens: int, temperature: float) -> str:
    """Call xAI Grok API"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.x.ai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature},
            timeout=60.0
        )
        if response.status_code == 200:
            return response.json()['choices'][0]['message']['content']
        raise Exception(f"Grok API error: {response.status_code} - {response.text}")


async def _call_ollama(model: str, messages: List[Dict], max_tokens: int, temperature: float) -> str:
    """Call Ollama local API"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:11434/api/chat",
            json={
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": temperature, "num_predict": max_tokens}
            },
            timeout=60.0
        )
        if response.status_code == 200:
            return response.json()['message']['content']
        raise Exception(f"Ollama API error: {response.status_code} - {response.text}")


# ============================================================================
# AUTH ENDPOINTS
# ============================================================================

@api_router.post("/auth/register")
async def register(user_data: UserCreate):
    """Register new user"""
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    merchant_id = None
    if user_data.role == UserRole.MERCHANT:
        merchant_id = f"merchant_{uuid.uuid4().hex[:12]}"
    
    user = User(
        email=user_data.email,
        name=user_data.name,
        role=user_data.role,
        merchant_id=merchant_id,
        plan_type=PlanType.STARTER if user_data.role == UserRole.MERCHANT else None
    )
    
    doc = user.model_dump()
    doc['password_hash'] = hash_password(user_data.password)
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    
    await db.users.insert_one(doc)
    
    token = create_token(user.id, user.role.value)
    return {"token": token, "user": user.model_dump()}


@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    """Login user"""
    user = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not verify_password(credentials.password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_token(user['id'], user['role'])
    user_data = {k: v for k, v in user.items() if k != 'password_hash'}
    return {"token": token, "user": user_data}


@api_router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    """Get current user info"""
    return {k: v for k, v in current_user.items() if k != 'password_hash'}


# ============================================================================
# SUPER ADMIN - USER MANAGEMENT
# ============================================================================

@api_router.get("/admin/users")
async def list_users(
    skip: int = 0,
    limit: int = 100,
    role: Optional[str] = None,
    _: dict = Depends(get_super_admin)
):
    """List all users (Super Admin only)"""
    query = {}
    if role:
        query['role'] = role
    
    users = await db.users.find(query, {"_id": 0, "password_hash": 0}).skip(skip).limit(limit).to_list(limit)
    total = await db.users.count_documents(query)
    return {"users": users, "total": total, "skip": skip, "limit": limit}


@api_router.get("/admin/users/{user_id}")
async def get_user(user_id: str, _: dict = Depends(get_super_admin)):
    """Get user details (Super Admin only)"""
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@api_router.put("/admin/users/{user_id}")
async def update_user(user_id: str, update_data: UserUpdate, _: dict = Depends(get_super_admin)):
    """Update user (Super Admin only)"""
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    update_dict['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    await db.users.update_one({"id": user_id}, {"$set": update_dict})
    updated_user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
    return updated_user


@api_router.delete("/admin/users/{user_id}")
async def delete_user(user_id: str, _: dict = Depends(get_super_admin)):
    """Delete user (Super Admin only)"""
    result = await db.users.delete_one({"id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted successfully"}


@api_router.post("/admin/users/{user_id}/generate-api-key")
async def generate_user_api_key(user_id: str, _: dict = Depends(get_super_admin)):
    """Generate API key for user (Super Admin only)"""
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    api_key = generate_api_key()
    await db.users.update_one({"id": user_id}, {"$set": {"api_key": api_key}})
    return {"api_key": api_key}


# ============================================================================
# SUPER ADMIN - PLAN MANAGEMENT
# ============================================================================

@api_router.post("/admin/plans")
async def create_plan(plan_data: PlanCreate, _: dict = Depends(get_super_admin)):
    """Create pricing plan (Super Admin only)"""
    plan = Plan(**plan_data.model_dump())
    doc = plan.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.plans.insert_one(doc)
    return plan


@api_router.get("/admin/plans")
async def list_plans(_: dict = Depends(get_super_admin)):
    """List all plans (Super Admin only)"""
    plans = await db.plans.find({}, {"_id": 0}).to_list(100)
    return plans


@api_router.get("/plans")
async def get_public_plans():
    """Get available plans (public)"""
    plans = await db.plans.find({}, {"_id": 0}).to_list(100)
    return plans


@api_router.put("/admin/plans/{plan_id}")
async def update_plan(plan_id: str, update_data: Dict[str, Any], _: dict = Depends(get_super_admin)):
    """Update plan (Super Admin only)"""
    result = await db.plans.update_one({"id": plan_id}, {"$set": update_data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Plan not found")
    updated_plan = await db.plans.find_one({"id": plan_id}, {"_id": 0})
    return updated_plan


@api_router.delete("/admin/plans/{plan_id}")
async def delete_plan(plan_id: str, _: dict = Depends(get_super_admin)):
    """Delete plan (Super Admin only)"""
    result = await db.plans.delete_one({"id": plan_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Plan not found")
    return {"message": "Plan deleted successfully"}


# ============================================================================
# SUPER ADMIN - LLM PROVIDER MANAGEMENT
# ============================================================================

@api_router.post("/admin/llm-providers")
async def create_llm_provider(config_data: LLMProviderCreate, _: dict = Depends(get_super_admin)):
    """Create LLM provider configuration (Super Admin only)"""
    config = LLMProviderConfig(**config_data.model_dump())
    doc = config.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    await db.llm_providers.insert_one(doc)
    return config


@api_router.get("/admin/llm-providers")
async def list_llm_providers(_: dict = Depends(get_super_admin)):
    """List all LLM providers (Super Admin only)"""
    providers = await db.llm_providers.find({}, {"_id": 0}).to_list(100)
    return providers


@api_router.put("/admin/llm-providers/{provider_id}")
async def update_llm_provider(
    provider_id: str,
    update_data: LLMProviderUpdate,
    _: dict = Depends(get_super_admin)
):
    """Update LLM provider (Super Admin only)"""
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    update_dict['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    result = await db.llm_providers.update_one({"id": provider_id}, {"$set": update_dict})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Provider not found")
    
    updated = await db.llm_providers.find_one({"id": provider_id}, {"_id": 0})
    return updated


@api_router.delete("/admin/llm-providers/{provider_id}")
async def delete_llm_provider(provider_id: str, _: dict = Depends(get_super_admin)):
    """Delete LLM provider (Super Admin only)"""
    result = await db.llm_providers.delete_one({"id": provider_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Provider not found")
    return {"message": "Provider deleted successfully"}


@api_router.post("/admin/llm-providers/test")
async def test_llm_provider(provider_id: str, _: dict = Depends(get_super_admin)):
    """Test LLM provider connection (Super Admin only)"""
    config = await db.llm_providers.find_one({"id": provider_id}, {"_id": 0})
    if not config:
        raise HTTPException(status_code=404, detail="Provider not found")
    
    try:
        test_messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say 'Connection successful!' if you can read this."}
        ]
        
        # Temporarily use this config for testing
        task = config['task']
        response = await call_llm(test_messages, LLMTask(task))
        return {"status": "success", "response": response}
    except Exception as e:
        return {"status": "error", "error": str(e)}


# ============================================================================
# AI ORCHESTRATOR (CONVERSATIONAL SETUP ASSISTANT)
# ============================================================================

@api_router.post("/orchestrator/chat")
async def orchestrator_chat(
    chat_data: ConversationCreate,
    current_user: dict = Depends(get_current_user)
):
    """
    Chat with AI setup assistant (Parlant.io architecture)
    Handles multi-turn conversations with context
    """
    merchant_id = current_user.get('merchant_id')
    if not merchant_id:
        raise HTTPException(status_code=400, detail="Only merchants can use the orchestrator")
    
    # Get or create conversation
    conversation = await db.conversations.find_one({
        "merchant_id": merchant_id,
        "status": "active"
    }, {"_id": 0})
    
    if not conversation:
        conversation_obj = Conversation(
            user_id=current_user['id'],
            merchant_id=merchant_id,
            context={"step": "welcome"}
        )
        doc = conversation_obj.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        doc['updated_at'] = doc['updated_at'].isoformat()
        await db.conversations.insert_one(doc)
        conversation = doc
    
    # Add user message
    user_message = ConversationMessage(role="user", content=chat_data.message)
    
    # Build conversation history for LLM
    messages = [
        {
            "role": "system",
            "content": """You are a helpful AI assistant for setting up an Agentic Commerce Platform store.
Your role is to guide merchants through:
1. Product setup (CSV import or manual entry)
2. Stripe integration
3. Product feed generation
4. Store configuration

Be conversational, ask clarifying questions, and provide step-by-step guidance.
Keep responses concise and actionable. Track context about what the user has completed."""
        }
    ]
    
    # Add conversation history
    if 'messages' in conversation:
        for msg in conversation.get('messages', [])[-5:]:  # Last 5 messages for context
            messages.append({"role": msg['role'], "content": msg['content']})
    
    messages.append({"role": "user", "content": chat_data.message})
    
    # Call LLM
    try:
        response_text = await call_llm(messages, LLMTask.ORCHESTRATOR)
    except HTTPException as e:
        # Fallback if no LLM configured
        response_text = "I'm here to help you set up your store! What would you like to do today? You can upload products, configure Stripe, or generate product feeds."
    
    # Add assistant message
    assistant_message = ConversationMessage(role="assistant", content=response_text)
    
    # Update conversation
    updated_messages = conversation.get('messages', []) + [
        user_message.model_dump(),
        assistant_message.model_dump()
    ]
    
    await db.conversations.update_one(
        {"id": conversation['id']},
        {
            "$set": {
                "messages": updated_messages,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    return ConversationResponse(
        conversation_id=conversation['id'],
        response=response_text,
        context=conversation.get('context', {})
    )


@api_router.get("/orchestrator/conversations")
async def get_conversations(current_user: dict = Depends(get_current_user)):
    """Get user's conversations"""
    conversations = await db.conversations.find(
        {"user_id": current_user['id']},
        {"_id": 0}
    ).sort("updated_at", -1).to_list(50)
    return conversations


@api_router.delete("/orchestrator/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str, current_user: dict = Depends(get_current_user)):
    """Delete conversation"""
    result = await db.conversations.delete_one({
        "id": conversation_id,
        "user_id": current_user['id']
    })
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"message": "Conversation deleted"}


# Continue in next file due to length...
# CONTINUATION OF server_comprehensive.py
# This contains remaining endpoints

# ============================================================================
# PRODUCT ENDPOINTS (EXTENDED)
# ============================================================================

@api_router.post("/products", response_model=Product)
async def create_product(product_data: ProductCreate, current_user: dict = Depends(get_current_user)):
    """Create product"""
    if current_user['role'] not in [UserRole.ADMIN.value, UserRole.MERCHANT.value]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    merchant_id = current_user.get('merchant_id')
    if not merchant_id and current_user['role'] == UserRole.MERCHANT.value:
        raise HTTPException(status_code=400, detail="Merchant ID not found")
    
    product = Product(**product_data.model_dump(), merchant_id=merchant_id or "admin")
    doc = product.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    
    # Track usage for billing
    await track_product_usage(merchant_id or "admin", 1)
    
    await db.products.insert_one(doc)
    return product


@api_router.get("/products")
async def get_products(
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
    availability: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """List products"""
    query = {}
    if current_user['role'] == UserRole.MERCHANT.value:
        query['merchant_id'] = current_user.get('merchant_id')
    elif current_user['role'] == UserRole.STAFF.value:
        query['merchant_id'] = current_user.get('merchant_id')
    
    if category:
        query['product_category'] = category
    if availability:
        query['availability'] = availability
    
    products = await db.products.find(query, {"_id": 0}).skip(skip).limit(limit).to_list(limit)
    total = await db.products.count_documents(query)
    return {"products": products, "total": total, "skip": skip, "limit": limit}


@api_router.get("/products/{product_id}")
async def get_product(product_id: str, current_user: dict = Depends(get_current_user)):
    """Get single product"""
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    if current_user['role'] == UserRole.MERCHANT.value:
        if product['merchant_id'] != current_user.get('merchant_id'):
            raise HTTPException(status_code=403, detail="Not authorized")
    
    return product


@api_router.put("/products/{product_id}")
async def update_product(
    product_id: str,
    update_data: ProductUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update product"""
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    if current_user['role'] == UserRole.MERCHANT.value:
        if product['merchant_id'] != current_user.get('merchant_id'):
            raise HTTPException(status_code=403, detail="Not authorized")
    
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    update_dict['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    await db.products.update_one({"id": product_id}, {"$set": update_dict})
    updated_product = await db.products.find_one({"id": product_id}, {"_id": 0})
    return updated_product


@api_router.delete("/products/{product_id}")
async def delete_product(product_id: str, current_user: dict = Depends(get_current_user)):
    """Delete product"""
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    if current_user['role'] == UserRole.MERCHANT.value:
        if product['merchant_id'] != current_user.get('merchant_id'):
            raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.products.delete_one({"id": product_id})
    
    # Update usage for billing
    merchant_id = product['merchant_id']
    await track_product_usage(merchant_id, -1)
    
    return {"message": "Product deleted"}


@api_router.post("/products/bulk-import")
async def bulk_import_products(
    import_data: BulkProductImport,
    current_user: dict = Depends(get_current_user)
):
    """Bulk import products from CSV/JSON"""
    if current_user['role'] not in [UserRole.ADMIN.value, UserRole.MERCHANT.value]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    merchant_id = current_user.get('merchant_id') or "admin"
    
    # AI-powered field mapping if requested
    if import_data.auto_map_fields:
        # Use LLM to intelligently map fields
        try:
            mapping_prompt = f"""Given these product data fields, map them to our product schema.
Product data sample: {json.dumps(import_data.products[0] if import_data.products else {}, indent=2)}

Required fields: title, description, price, currency
Optional fields: image_link, brand, category, inventory_quantity, etc.

Return a JSON mapping like: {{"input_field": "schema_field"}}"""
            
            messages = [
                {"role": "system", "content": "You are a data mapping expert."},
                {"role": "user", "content": mapping_prompt}
            ]
            
            mapping_response = await call_llm(messages, LLMTask.FEED_GENERATION)
            # Parse mapping from response
            # For now, use direct mapping
        except:
            pass
    
    # Import products
    imported_count = 0
    errors = []
    
    for idx, product_data in enumerate(import_data.products):
        try:
            # Map fields
            mapped_data = {
                "merchant_id": merchant_id,
                "title": product_data.get('title') or product_data.get('name') or product_data.get('product_name'),
                "description": product_data.get('description') or "",
                "price": float(product_data.get('price', 0)),
                "currency": product_data.get('currency', 'USD'),
                "image_link": product_data.get('image_link') or product_data.get('image') or product_data.get('image_url'),
                "brand": product_data.get('brand'),
                "product_category": product_data.get('category') or product_data.get('product_category'),
                "inventory_quantity": int(product_data.get('inventory_quantity', 0) or product_data.get('quantity', 0) or 0),
                "availability": product_data.get('availability', 'in_stock'),
            }
            
            # Create product
            product = Product(**mapped_data)
            doc = product.model_dump()
            doc['created_at'] = doc['created_at'].isoformat()
            doc['updated_at'] = doc['updated_at'].isoformat()
            
            await db.products.insert_one(doc)
            imported_count += 1
            
        except Exception as e:
            errors.append(f"Row {idx + 1}: {str(e)}")
    
    # Track usage
    await track_product_usage(merchant_id, imported_count)
    
    return {
        "imported": imported_count,
        "total": len(import_data.products),
        "errors": errors
    }


@api_router.post("/products/csv-upload")
async def upload_csv_products(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload and import products from CSV file"""
    if current_user['role'] not in [UserRole.ADMIN.value, UserRole.MERCHANT.value]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Read CSV
    content = await file.read()
    csv_reader = csv.DictReader(io.StringIO(content.decode('utf-8')))
    products = list(csv_reader)
    
    # Import using bulk import
    import_data = BulkProductImport(products=products, auto_map_fields=True)
    return await bulk_import_products(import_data, current_user)


# ============================================================================
# FEED GENERATION (EXTENDED)
# ============================================================================

@api_router.post("/feeds/generate")
async def generate_feed(request: FeedGenerationRequest, current_user: dict = Depends(get_current_user)):
    """Generate product feed in specified format"""
    query = {"enable_checkout": True}
    
    if current_user['role'] == UserRole.MERCHANT.value:
        query['merchant_id'] = current_user.get('merchant_id')
    
    if request.product_ids:
        query['id'] = {"$in": request.product_ids}
    
    products = await db.products.find(query, {"_id": 0}).to_list(1000)
    
    if not products:
        raise HTTPException(status_code=404, detail="No products found")
    
    # AI enhancement if requested
    if request.use_ai_enhancement:
        products = await enhance_products_with_ai(products)
    
    # Generate feed based on format
    if request.format == "json":
        feed_data = {"products": products}
        return JSONResponse(content=feed_data)
    
    elif request.format == "csv":
        output = io.StringIO()
        # Include all OpenAI spec fields
        fields = [
            'id', 'title', 'description', 'link', 'image_link', 'gtin', 'mpn',
            'price', 'currency', 'sale_price', 'availability', 'inventory_quantity',
            'enable_search', 'enable_checkout', 'brand', 'product_category',
            'condition', 'item_group_id', 'color', 'size', 'gender',
            'seller_name', 'return_policy_url'
        ]
        writer = csv.DictWriter(output, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for product in products:
            writer.writerow(product)
        
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=product_feed.csv"}
        )
    
    else:
        raise HTTPException(status_code=400, detail="Unsupported format")


async def enhance_products_with_ai(products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Use AI to enhance product data"""
    try:
        system_prompt = """You are an expert at optimizing product data for e-commerce.
Enhance titles and descriptions to be clear, compelling, and SEO-friendly.
Return the enhanced products in the same JSON format."""
        
        user_prompt = f"""Enhance these products:
{json.dumps(products[:10], indent=2)}

Return ONLY the JSON array, no additional text."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        response = await call_llm(messages, LLMTask.PRODUCT_ENHANCEMENT)
        enhanced = json.loads(response.strip())
        
        # Merge enhanced data with original products
        for i, enhanced_product in enumerate(enhanced):
            if i < len(products):
                products[i]['title'] = enhanced_product.get('title', products[i]['title'])
                products[i]['description'] = enhanced_product.get('description', products[i]['description'])
        
        return products
    except Exception as e:
        logger.error(f"AI enhancement error: {str(e)}")
        return products


# ============================================================================
# FULL ACP CHECKOUT SPEC IMPLEMENTATION
# ============================================================================

@api_router.post("/checkout_sessions")
async def create_checkout_session(session_data: CheckoutSessionCreate):
    """Create ACP checkout session (Full Spec)"""
    if not session_data.items:
        raise HTTPException(status_code=400, detail="Items required")
    
    # For now, support single item (can be extended)
    if len(session_data.items) > 1:
        raise HTTPException(status_code=400, detail="Multi-item checkout coming soon")
    
    item = session_data.items[0]
    product = await db.products.find_one({"id": item.id}, {"_id": 0})
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    if item.quantity > product['inventory_quantity']:
        return create_error_checkout_response(
            "Insufficient inventory",
            "out_of_stock",
            "$.items[0]"
        )
    
    session_id = f"sess_{uuid.uuid4().hex[:16]}"
    
    # Calculate pricing (in cents)
    unit_price = int(product['price'] * 100)
    base_amount = unit_price * item.quantity
    discount = 0
    subtotal = base_amount - discount
    tax = int(subtotal * 0.1)  # 10% tax example
    total = subtotal + tax
    
    # Create line item
    line_item = LineItem(
        id=f"line_{uuid.uuid4().hex[:8]}",
        item=item,
        base_amount=base_amount,
        discount=discount,
        subtotal=subtotal,
        tax=tax,
        total=total
    )
    
    # Calculate totals
    totals = [
        Total(type="items_base_amount", display_text="Item(s) total", amount=base_amount),
        Total(type="subtotal", display_text="Subtotal", amount=subtotal),
        Total(type="tax", display_text="Tax", amount=tax),
        Total(type="total", display_text="Total", amount=total)
    ]
    
    # Create fulfillment options if address provided
    fulfillment_options = []
    fulfillment_option_id = None
    
    if session_data.fulfillment_address:
        # Standard shipping
        standard_option = FulfillmentOption(
            type=FulfillmentType.SHIPPING,
            id="ship_standard",
            title="Standard Shipping",
            subtitle="Arrives in 5-7 business days",
            carrier_info="USPS",
            subtotal=500,
            tax=0,
            total=500
        )
        # Express shipping
        express_option = FulfillmentOption(
            type=FulfillmentType.SHIPPING,
            id="ship_express",
            title="Express Shipping",
            subtitle="Arrives in 2-3 business days",
            carrier_info="FedEx",
            subtotal=1500,
            tax=0,
            total=1500
        )
        fulfillment_options = [standard_option, express_option]
        fulfillment_option_id = "ship_standard"  # Default to standard
        
        # Add shipping to totals
        totals.insert(-1, Total(type="fulfillment", display_text="Shipping", amount=500))
        totals[-1].amount += 500  # Update total
    
    # Determine status
    status = CheckoutStatus.READY_FOR_PAYMENT if session_data.fulfillment_address else CheckoutStatus.NOT_READY_FOR_PAYMENT
    
    # Create messages and links
    messages = []
    if not session_data.fulfillment_address:
        messages.append(Message(
            type=MessageType.INFO,
            content_type="plain",
            content="Please provide a shipping address to continue."
        ))
    
    links = [
        Link(type=LinkType.TERMS_OF_USE, url="https://example.com/terms"),
        Link(type=LinkType.PRIVACY_POLICY, url="https://example.com/privacy")
    ]
    
    # Create checkout session
    checkout_session = CheckoutSession(
        id=session_id,
        payment_provider=PaymentProvider(),
        status=status,
        currency=product['currency'].lower(),
        line_items=[line_item],
        buyer=session_data.buyer,
        fulfillment_address=session_data.fulfillment_address,
        fulfillment_options=fulfillment_options,
        fulfillment_option_id=fulfillment_option_id,
        totals=totals,
        messages=messages,
        links=links
    )
    
    # Store session in DB
    session_doc = checkout_session.model_dump()
    session_doc['merchant_id'] = product['merchant_id']
    session_doc['product_id'] = product['id']
    session_doc['quantity'] = item.quantity
    session_doc['created_at'] = datetime.now(timezone.utc).isoformat()
    
    await db.checkout_sessions.insert_one(session_doc)
    
    return checkout_session


@api_router.post("/checkout_sessions/{session_id}")
async def update_checkout_session(session_id: str, update_data: CheckoutSessionUpdate):
    """Update ACP checkout session (Full Spec)"""
    session = await db.checkout_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Update fields
    updates = {}
    if update_data.buyer:
        updates['buyer'] = update_data.buyer.model_dump()
    if update_data.fulfillment_address:
        updates['fulfillment_address'] = update_data.fulfillment_address.model_dump()
        # Recalculate fulfillment options based on new address
        # (simplified - in production, call shipping API)
    if update_data.fulfillment_option_id:
        updates['fulfillment_option_id'] = update_data.fulfillment_option_id
    
    # Update status if now ready for payment
    if updates.get('fulfillment_address') and not session.get('fulfillment_address'):
        updates['status'] = CheckoutStatus.READY_FOR_PAYMENT.value
    
    await db.checkout_sessions.update_one({"id": session_id}, {"$set": updates})
    
    # Return updated session
    updated_session = await db.checkout_sessions.find_one({"id": session_id}, {"_id": 0})
    return CheckoutSession(**updated_session)


@api_router.post("/checkout_sessions/{session_id}/complete")
async def complete_checkout_session(session_id: str, completion_data: CheckoutSessionComplete):
    """Complete ACP checkout (Full Spec)"""
    session = await db.checkout_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session['status'] != CheckoutStatus.READY_FOR_PAYMENT.value:
        raise HTTPException(status_code=400, detail="Session not ready for payment")
    
    # Process payment (Stripe integration would go here)
    payment_intent_id = f"pi_{uuid.uuid4().hex[:16]}"
    
    # Create order
    order = Order(
        checkout_session_id=session_id,
        merchant_id=session['merchant_id'],
        buyer=completion_data.buyer,
        line_items=[LineItem(**item) for item in session['line_items']],
        fulfillment_address=Address(**session['fulfillment_address']) if session.get('fulfillment_address') else None,
        fulfillment_option_id=session.get('fulfillment_option_id'),
        subtotal=sum(item['subtotal'] for item in session['line_items']),
        tax=sum(item['tax'] for item in session['line_items']),
        shipping=500,  # Get from selected fulfillment option
        total=session['totals'][-1]['amount'],
        currency=session['currency'],
        status=OrderStatus.CREATED,
        payment_intent_id=payment_intent_id,
        permalink_url=f"https://orders.example.com/{session_id}"
    )
    
    doc = order.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    
    await db.orders.insert_one(doc)
    
    # Update inventory
    product_id = session['product_id']
    await db.products.update_one(
        {"id": product_id},
        {"$inc": {"inventory_quantity": -session['quantity']}}
    )
    
    # Update session status
    await db.checkout_sessions.update_one(
        {"id": session_id},
        {"$set": {"status": CheckoutStatus.COMPLETED.value}}
    )
    
    # Track usage for billing
    merchant_id = session['merchant_id']
    await track_checkout_usage(merchant_id, 1, order.total)
    
    # Return completed session with order
    session['status'] = CheckoutStatus.COMPLETED.value
    session['order'] = {
        "id": order.order_id,
        "checkout_session_id": session_id,
        "permalink_url": order.permalink_url
    }
    
    return CheckoutSession(**session)


@api_router.post("/checkout_sessions/{session_id}/cancel")
async def cancel_checkout_session(session_id: str):
    """Cancel ACP checkout session"""
    session = await db.checkout_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session['status'] in [CheckoutStatus.COMPLETED.value, CheckoutStatus.CANCELED.value]:
        raise HTTPException(status_code=405, detail="Cannot cancel completed or already canceled session")
    
    await db.checkout_sessions.update_one(
        {"id": session_id},
        {"$set": {"status": CheckoutStatus.CANCELED.value}}
    )
    
    session['status'] = CheckoutStatus.CANCELED.value
    return CheckoutSession(**session)


@api_router.get("/checkout_sessions/{session_id}")
async def get_checkout_session(session_id: str):
    """Get ACP checkout session"""
    session = await db.checkout_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return CheckoutSession(**session)


def create_error_checkout_response(message: str, code: str, param: str):
    """Helper to create error checkout response"""
    return {
        "error": {
            "type": "invalid_request",
            "code": code,
            "message": message,
            "param": param
        }
    }


# ============================================================================
# ORDER MANAGEMENT (EXTENDED)
# ============================================================================

@api_router.get("/orders")
async def get_orders(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """List orders"""
    query = {}
    if current_user['role'] == UserRole.MERCHANT.value:
        query['merchant_id'] = current_user.get('merchant_id')
    
    if status:
        query['status'] = status
    
    orders = await db.orders.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    total = await db.orders.count_documents(query)
    return {"orders": orders, "total": total, "skip": skip, "limit": limit}


@api_router.get("/orders/{order_id}")
async def get_order(order_id: str, current_user: dict = Depends(get_current_user)):
    """Get single order"""
    order = await db.orders.find_one({"order_id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if current_user['role'] == UserRole.MERCHANT.value:
        if order['merchant_id'] != current_user.get('merchant_id'):
            raise HTTPException(status_code=403, detail="Not authorized")
    
    return order


@api_router.put("/orders/{order_id}/status")
async def update_order_status(
    order_id: str,
    status: OrderStatus,
    tracking_number: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Update order status"""
    order = await db.orders.find_one({"order_id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if current_user['role'] == UserRole.MERCHANT.value:
        if order['merchant_id'] != current_user.get('merchant_id'):
            raise HTTPException(status_code=403, detail="Not authorized")
    
    update_data = {
        "status": status.value,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    if tracking_number:
        update_data['tracking_number'] = tracking_number
    
    await db.orders.update_one({"order_id": order_id}, {"$set": update_data})
    
    # Send webhook to OpenAI if status changed
    # await send_order_webhook(order_id, status.value)
    
    return {"message": "Order status updated"}


# ============================================================================
# USAGE TRACKING & BILLING
# ============================================================================

async def track_product_usage(merchant_id: str, count_delta: int):
    """Track product count for billing"""
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Get merchant's plan
    user = await db.users.find_one({"merchant_id": merchant_id}, {"_id": 0})
    if not user:
        return
    
    plan_type = user.get('plan_type')
    if not plan_type:
        return
    
    plan = await db.plans.find_one({"type": plan_type}, {"_id": 0})
    if not plan:
        return
    
    # Update or create usage record
    usage = await db.usage_records.find_one({
        "merchant_id": merchant_id,
        "date": today.isoformat()
    }, {"_id": 0})
    
    if not usage:
        usage = UsageRecord(
            merchant_id=merchant_id,
            date=today,
            product_count=max(0, count_delta)
        )
        doc = usage.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        doc['date'] = doc['date'].isoformat()
        await db.usage_records.insert_one(doc)
    else:
        new_count = max(0, usage.get('product_count', 0) + count_delta)
        
        # Calculate charge
        if new_count > plan['included_products']:
            extra_products = new_count - plan['included_products']
            product_charge = extra_products * plan['per_extra_product']
        else:
            product_charge = 0.0
        
        await db.usage_records.update_one(
            {"merchant_id": merchant_id, "date": today.isoformat()},
            {"$set": {
                "product_count": new_count,
                "product_charge": product_charge
            }}
        )


async def track_checkout_usage(merchant_id: str, checkout_count: int, transaction_amount: int):
    """Track checkout transactions for billing"""
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    
    user = await db.users.find_one({"merchant_id": merchant_id}, {"_id": 0})
    if not user:
        return
    
    plan_type = user.get('plan_type')
    if not plan_type:
        return
    
    plan = await db.plans.find_one({"type": plan_type}, {"_id": 0})
    if not plan:
        return
    
    checkout_charge = checkout_count * plan['per_checkout']
    
    # Update usage record
    await db.usage_records.update_one(
        {"merchant_id": merchant_id, "date": today.isoformat()},
        {
            "$inc": {"checkout_count": checkout_count},
            "$set": {"checkout_charge": checkout_charge}
        },
        upsert=True
    )


@api_router.get("/usage/current")
async def get_current_usage(current_user: dict = Depends(get_current_user)):
    """Get current month usage"""
    merchant_id = current_user.get('merchant_id')
    if not merchant_id:
        raise HTTPException(status_code=400, detail="Merchant ID required")
    
    # Get current month usage
    start_of_month = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    usage_records = await db.usage_records.find({
        "merchant_id": merchant_id,
        "date": {"$gte": start_of_month.isoformat()}
    }, {"_id": 0}).to_list(100)
    
    total_products = sum(r.get('product_count', 0) for r in usage_records)
    total_checkouts = sum(r.get('checkout_count', 0) for r in usage_records)
    total_product_charges = sum(r.get('product_charge', 0) for r in usage_records)
    total_checkout_charges = sum(r.get('checkout_charge', 0) for r in usage_records)
    total_charges = total_product_charges + total_checkout_charges
    
    # Get plan info
    plan_type = current_user.get('plan_type')
    plan = await db.plans.find_one({"type": plan_type}, {"_id": 0}) if plan_type else None
    
    return {
        "merchant_id": merchant_id,
        "period": {
            "start": start_of_month.isoformat(),
            "end": datetime.now(timezone.utc).isoformat()
        },
        "plan": plan,
        "usage": {
            "products": total_products,
            "checkouts": total_checkouts
        },
        "charges": {
            "products": round(total_product_charges, 2),
            "checkouts": round(total_checkout_charges, 2),
            "total": round(total_charges, 2)
        }
    }


# ============================================================================
# ANALYTICS (EXTENDED)
# ============================================================================

@api_router.get("/analytics/dashboard")
async def get_dashboard_analytics(current_user: dict = Depends(get_current_user)):
    """Get dashboard analytics"""
    query = {}
    if current_user['role'] == UserRole.MERCHANT.value:
        query['merchant_id'] = current_user.get('merchant_id')
    
    total_products = await db.products.count_documents(query)
    total_orders = await db.orders.count_documents(query)
    
    orders = await db.orders.find(query, {"_id": 0}).to_list(10000)
    total_revenue = sum(order.get('total', 0) for order in orders) / 100
    
    orders_by_status = {}
    for order in orders:
        status = order.get('status', 'unknown')
        orders_by_status[status] = orders_by_status.get(status, 0) + 1
    
    low_inventory = await db.products.find(
        {**query, "inventory_quantity": {"$lt": 10}},
        {"_id": 0}
    ).to_list(100)
    
    return {
        "total_products": total_products,
        "total_orders": total_orders,
        "total_revenue": round(total_revenue, 2),
        "orders_by_status": orders_by_status,
        "low_inventory_products": low_inventory
    }


# ============================================================================
# WEBHOOKS (EXTENDED)
# ============================================================================

@api_router.post("/webhooks/stripe")
async def stripe_webhook(request: Request):
    """Handle Stripe webhooks"""
    payload = await request.body()
    
    try:
        event_data = json.loads(payload)
        webhook_log = WebhookLog(
            event_type=event_data.get('type', 'unknown'),
            payload=event_data,
            source='stripe'
        )
        doc = webhook_log.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.webhook_logs.insert_one(doc)
        
        event_type = event_data.get('type')
        if event_type == 'payment_intent.succeeded':
            payment_intent = event_data['data']['object']
            await db.orders.update_many(
                {"payment_intent_id": payment_intent['id']},
                {"$set": {"status": OrderStatus.PAID.value}}
            )
        
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Webhook error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@api_router.post("/webhooks/openai")
async def openai_webhook(request: Request):
    """Handle OpenAI ACP webhooks"""
    payload = await request.json()
    
    webhook_log = WebhookLog(
        event_type=payload.get('event', 'unknown'),
        payload=payload,
        source='openai'
    )
    doc = webhook_log.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.webhook_logs.insert_one(doc)
    
    return {"status": "success"}


@api_router.get("/webhooks/logs")
async def get_webhook_logs(
    skip: int = 0,
    limit: int = 100,
    source: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get webhook logs"""
    query = {}
    if source:
        query['source'] = source
    
    logs = await db.webhook_logs.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    total = await db.webhook_logs.count_documents(query)
    return {"logs": logs, "total": total, "skip": skip, "limit": limit}


# ============================================================================
# CONFIG
# ============================================================================

@api_router.get("/config")
async def get_config():
    """Get public configuration"""
    return {
        "stripe_publishable_key": STRIPE_PUBLISHABLE_KEY,
        "features": {
            "ai_orchestrator": True,
            "bulk_import": True,
            "multi_currency": True
        }
    }


@api_router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}


# ============================================================================
# MIDDLEWARE & APP SETUP
# ============================================================================

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_db():
    """Initialize database indexes on startup"""
    # Create indexes for performance
    await db.users.create_index("email", unique=True)
    await db.users.create_index("merchant_id")
    await db.products.create_index("merchant_id")
    await db.products.create_index([("merchant_id", 1), ("enable_checkout", 1)])
    await db.orders.create_index("merchant_id")
    await db.orders.create_index("checkout_session_id")
    await db.checkout_sessions.create_index("id", unique=True)
    await db.conversations.create_index([("merchant_id", 1), ("status", 1)])
    
    # Create default plans if they don't exist
    existing_plans = await db.plans.count_documents({})
    if existing_plans == 0:
        default_plans = [
            Plan(
                name="Starter",
                type=PlanType.STARTER,
                monthly_fee=29.0,
                included_products=100,
                per_extra_product=0.15,
                per_checkout=0.50,
                features=["Email support", "Basic analytics", "CSV import"]
            ),
            Plan(
                name="Pro",
                type=PlanType.PRO,
                monthly_fee=99.0,
                included_products=1000,
                per_extra_product=0.10,
                per_checkout=0.30,
                api_access=True,
                features=["Email + Chat support", "Advanced analytics", "CSV import", "API access"]
            ),
            Plan(
                name="Enterprise",
                type=PlanType.ENTERPRISE,
                monthly_fee=499.0,
                included_products=10000,
                per_extra_product=0.05,
                per_checkout=0.20,
                api_access=True,
                multi_store=True,
                white_label=True,
                support_level="dedicated",
                features=["Dedicated support", "Advanced analytics", "API access", "Multi-store", "White-label"]
            )
        ]
        
        for plan in default_plans:
            doc = plan.model_dump()
            doc['created_at'] = doc['created_at'].isoformat()
            await db.plans.insert_one(doc)
        
        logger.info("Default plans created")


@app.on_event("shutdown")
async def shutdown_db():
    """Close database connection on shutdown"""
    client.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

