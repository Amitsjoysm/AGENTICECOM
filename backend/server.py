from fastapi import FastAPI, APIRouter, HTTPException, Depends, Header, Request
from fastapi.responses import StreamingResponse, JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import httpx
import json
import csv
import io
from enum import Enum

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Secret
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 24

# Groq API
GROQ_API_KEY = os.environ.get('GROQ_API_KEY', '')
GROQ_API_URL = 'https://api.groq.com/openai/v1/chat/completions'

# Stripe Keys
STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY', '')
STRIPE_PUBLISHABLE_KEY = os.environ.get('STRIPE_PUBLISHABLE_KEY', '')

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Enums
class UserRole(str, Enum):
    ADMIN = "admin"
    MERCHANT = "merchant"
    STAFF = "staff"

class OrderStatus(str, Enum):
    PENDING = "pending"
    CREATED = "created"
    PAID = "paid"
    PROCESSING = "processing"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"

class ProductAvailability(str, Enum):
    IN_STOCK = "in_stock"
    OUT_OF_STOCK = "out_of_stock"
    PREORDER = "preorder"

# Models
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str
    role: UserRole = UserRole.MERCHANT

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    name: str
    role: UserRole
    merchant_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: f"prod_{uuid.uuid4().hex[:12]}")
    merchant_id: str
    title: str
    description: str
    link: Optional[str] = None
    image_link: Optional[str] = None
    price: float
    currency: str = "USD"
    availability: ProductAvailability = ProductAvailability.IN_STOCK
    inventory_quantity: int = 0
    enable_search: bool = True
    enable_checkout: bool = True
    brand: Optional[str] = None
    product_category: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ProductCreate(BaseModel):
    title: str
    description: str
    link: Optional[str] = None
    image_link: Optional[str] = None
    price: float
    currency: str = "USD"
    availability: ProductAvailability = ProductAvailability.IN_STOCK
    inventory_quantity: int = 0
    enable_search: bool = True
    enable_checkout: bool = True
    brand: Optional[str] = None
    product_category: Optional[str] = None

class ProductUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    link: Optional[str] = None
    image_link: Optional[str] = None
    price: Optional[float] = None
    currency: Optional[str] = None
    availability: Optional[ProductAvailability] = None
    inventory_quantity: Optional[int] = None
    enable_search: Optional[bool] = None
    enable_checkout: Optional[bool] = None
    brand: Optional[str] = None
    product_category: Optional[str] = None

class CheckoutItem(BaseModel):
    id: str
    quantity: int = 1

class CheckoutSessionCreate(BaseModel):
    items: List[CheckoutItem]
    customer_email: Optional[str] = None

class CartItem(BaseModel):
    id: str
    title: str
    quantity: int
    unit_price: int  # in cents
    currency: str

class Cart(BaseModel):
    id: str
    items: List[CartItem]
    subtotal: int
    tax: int
    shipping: int
    total: int
    currency: str
    status: str

class Order(BaseModel):
    model_config = ConfigDict(extra="ignore")
    order_id: str = Field(default_factory=lambda: f"order_{uuid.uuid4().hex[:12]}")
    checkout_session_id: str
    merchant_id: str
    customer_email: Optional[str] = None
    items: List[CartItem]
    subtotal: int
    tax: int
    shipping: int
    total: int
    currency: str
    status: OrderStatus = OrderStatus.PENDING
    payment_intent_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class WebhookLog(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str
    payload: Dict[str, Any]
    source: str  # 'stripe' or 'openai'
    processed: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class FeedGenerationRequest(BaseModel):
    product_ids: Optional[List[str]] = None  # If None, generate for all products
    format: str = "json"  # json, csv, xml
    use_ai_enhancement: bool = False

class AIFeedEnhancementRequest(BaseModel):
    products: List[Dict[str, Any]]
    instructions: Optional[str] = None

# Auth utilities
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str, role: str) -> str:
    payload = {
        'user_id': user_id,
        'role': role,
        'exp': datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    token = authorization.split(' ')[1]
    payload = decode_token(token)
    user = await db.users.find_one({"id": payload['user_id']}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

# Groq AI utilities
async def enhance_products_with_ai(products: List[Dict[str, Any]], instructions: Optional[str] = None) -> List[Dict[str, Any]]:
    """Use Groq API to enhance product descriptions and optimize for ACP feed"""
    if not GROQ_API_KEY:
        return products
    
    try:
        system_prompt = """You are an expert at creating optimized product feeds for ChatGPT Instant Checkout (Agentic Commerce Protocol).
        Your task is to enhance product titles and descriptions to be clear, compelling, and optimized for conversational commerce.
        Return the enhanced products in the same JSON format provided."""
        
        user_prompt = f"""Enhance the following products for an ACP feed:
        {json.dumps(products, indent=2)}
        
        {instructions or 'Make titles clear and concise. Make descriptions compelling and informative.'}
        
        Return ONLY the JSON array of enhanced products, no additional text."""
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                GROQ_API_URL,
                headers={
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 4096
                },
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content']
                # Parse JSON from response
                enhanced_products = json.loads(content.strip())
                return enhanced_products
            else:
                logger.warning(f"Groq API error: {response.status_code}")
                return products
    except Exception as e:
        logger.error(f"AI enhancement error: {str(e)}")
        return products

# Auth endpoints
@api_router.post("/auth/register")
async def register(user_data: UserCreate):
    # Check if user exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create merchant_id for merchants
    merchant_id = None
    if user_data.role == UserRole.MERCHANT:
        merchant_id = f"merchant_{uuid.uuid4().hex[:12]}"
    
    user = User(
        email=user_data.email,
        name=user_data.name,
        role=user_data.role,
        merchant_id=merchant_id
    )
    
    doc = user.model_dump()
    doc['password_hash'] = hash_password(user_data.password)
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.users.insert_one(doc)
    
    token = create_token(user.id, user.role.value)
    return {"token": token, "user": user.model_dump()}

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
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
    return {k: v for k, v in current_user.items() if k != 'password_hash'}

# Product endpoints
@api_router.post("/products", response_model=Product)
async def create_product(product_data: ProductCreate, current_user: dict = Depends(get_current_user)):
    if current_user['role'] not in [UserRole.ADMIN, UserRole.MERCHANT]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    merchant_id = current_user.get('merchant_id')
    if not merchant_id and current_user['role'] == UserRole.MERCHANT:
        raise HTTPException(status_code=400, detail="Merchant ID not found")
    
    product = Product(**product_data.model_dump(), merchant_id=merchant_id or "admin")
    doc = product.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    
    await db.products.insert_one(doc)
    return product

@api_router.get("/products", response_model=List[Product])
async def get_products(current_user: dict = Depends(get_current_user)):
    query = {}
    if current_user['role'] == UserRole.MERCHANT:
        query['merchant_id'] = current_user.get('merchant_id')
    elif current_user['role'] == UserRole.STAFF:
        query['merchant_id'] = current_user.get('merchant_id')
    
    products = await db.products.find(query, {"_id": 0}).to_list(1000)
    return products

@api_router.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: str, current_user: dict = Depends(get_current_user)):
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Check access
    if current_user['role'] == UserRole.MERCHANT:
        if product['merchant_id'] != current_user.get('merchant_id'):
            raise HTTPException(status_code=403, detail="Not authorized")
    
    return product

@api_router.put("/products/{product_id}", response_model=Product)
async def update_product(product_id: str, update_data: ProductUpdate, current_user: dict = Depends(get_current_user)):
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Check access
    if current_user['role'] == UserRole.MERCHANT:
        if product['merchant_id'] != current_user.get('merchant_id'):
            raise HTTPException(status_code=403, detail="Not authorized")
    
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    update_dict['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    await db.products.update_one({"id": product_id}, {"$set": update_dict})
    updated_product = await db.products.find_one({"id": product_id}, {"_id": 0})
    return updated_product

@api_router.delete("/products/{product_id}")
async def delete_product(product_id: str, current_user: dict = Depends(get_current_user)):
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    if current_user['role'] == UserRole.MERCHANT:
        if product['merchant_id'] != current_user.get('merchant_id'):
            raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.products.delete_one({"id": product_id})
    return {"message": "Product deleted"}

# Feed generation endpoints
@api_router.post("/feeds/generate")
async def generate_feed(request: FeedGenerationRequest, current_user: dict = Depends(get_current_user)):
    query = {"enable_checkout": True}
    
    if current_user['role'] == UserRole.MERCHANT:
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
        fields = ['id', 'title', 'description', 'link', 'image_link', 'price', 'currency', 
                  'availability', 'inventory_quantity', 'enable_search', 'enable_checkout', 
                  'brand', 'product_category']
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

@api_router.post("/feeds/ai-enhance")
async def ai_enhance_feed(request: AIFeedEnhancementRequest, current_user: dict = Depends(get_current_user)):
    """Enhance products using Groq AI"""
    enhanced = await enhance_products_with_ai(request.products, request.instructions)
    return {"products": enhanced}

# ACP Checkout endpoints
@api_router.post("/checkout_sessions")
async def create_checkout_session(session_data: CheckoutSessionCreate):
    """Create ACP checkout session"""
    if not session_data.items or len(session_data.items) != 1:
        raise HTTPException(status_code=400, detail="Only single-item purchases supported")
    
    item = session_data.items[0]
    product = await db.products.find_one({"id": item.id}, {"_id": 0})
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    if item.quantity > product['inventory_quantity']:
        raise HTTPException(status_code=400, detail="Insufficient inventory")
    
    session_id = f"sess_{uuid.uuid4().hex[:16]}"
    unit_price = int(product['price'] * 100)  # Convert to cents
    subtotal = unit_price * item.quantity
    
    cart_item = CartItem(
        id=product['id'],
        title=product['title'],
        quantity=item.quantity,
        unit_price=unit_price,
        currency=product['currency']
    )
    
    cart = Cart(
        id=session_id,
        items=[cart_item],
        subtotal=subtotal,
        tax=0,
        shipping=0,
        total=subtotal,
        currency=product['currency'],
        status="pending"
    )
    
    # Store session
    session_doc = {
        "id": session_id,
        "merchant_id": product['merchant_id'],
        "product_id": product['id'],
        "quantity": item.quantity,
        "customer_email": session_data.customer_email,
        "cart": cart.model_dump(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.checkout_sessions.insert_one(session_doc)
    
    return {"checkout_session_id": session_id, "cart": cart.model_dump()}

@api_router.post("/checkout_sessions/{session_id}/complete")
async def complete_checkout(session_id: str, request: Request):
    """Complete ACP checkout and create order"""
    session = await db.checkout_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    body = await request.json()
    payment_data = body.get('payment', {})
    
    # Create order
    cart = session['cart']
    order = Order(
        checkout_session_id=session_id,
        merchant_id=session['merchant_id'],
        customer_email=session.get('customer_email'),
        items=[CartItem(**item) for item in cart['items']],
        subtotal=cart['subtotal'],
        tax=cart['tax'],
        shipping=cart['shipping'],
        total=cart['total'],
        currency=cart['currency'],
        status=OrderStatus.CREATED,
        payment_intent_id=payment_data.get('payment_intent_id')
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
    
    return {"order": {"order_id": order.order_id, "checkout_session_id": session_id, "status": "created"}}

# Order management
@api_router.get("/orders")
async def get_orders(current_user: dict = Depends(get_current_user)):
    query = {}
    if current_user['role'] == UserRole.MERCHANT:
        query['merchant_id'] = current_user.get('merchant_id')
    
    orders = await db.orders.find(query, {"_id": 0}).to_list(1000)
    return orders

@api_router.get("/orders/{order_id}")
async def get_order(order_id: str, current_user: dict = Depends(get_current_user)):
    order = await db.orders.find_one({"order_id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if current_user['role'] == UserRole.MERCHANT:
        if order['merchant_id'] != current_user.get('merchant_id'):
            raise HTTPException(status_code=403, detail="Not authorized")
    
    return order

@api_router.put("/orders/{order_id}/status")
async def update_order_status(order_id: str, status: OrderStatus, current_user: dict = Depends(get_current_user)):
    order = await db.orders.find_one({"order_id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if current_user['role'] == UserRole.MERCHANT:
        if order['merchant_id'] != current_user.get('merchant_id'):
            raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.orders.update_one(
        {"order_id": order_id},
        {"$set": {"status": status.value, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "Order status updated"}

# Webhook endpoints
@api_router.post("/webhooks/stripe")
async def stripe_webhook(request: Request):
    """Handle Stripe webhooks"""
    payload = await request.body()
    sig_header = request.headers.get('stripe-signature')
    
    try:
        # Log webhook
        event_data = json.loads(payload)
        webhook_log = WebhookLog(
            event_type=event_data.get('type', 'unknown'),
            payload=event_data,
            source='stripe'
        )
        doc = webhook_log.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.webhook_logs.insert_one(doc)
        
        # Process based on event type
        event_type = event_data.get('type')
        if event_type == 'payment_intent.succeeded':
            payment_intent = event_data['data']['object']
            # Update order status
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
async def get_webhook_logs(current_user: dict = Depends(get_current_user)):
    logs = await db.webhook_logs.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return logs

# Analytics endpoints
@api_router.get("/analytics/dashboard")
async def get_dashboard_analytics(current_user: dict = Depends(get_current_user)):
    query = {}
    if current_user['role'] == UserRole.MERCHANT:
        query['merchant_id'] = current_user.get('merchant_id')
    
    # Total products
    total_products = await db.products.count_documents(query)
    
    # Total orders
    total_orders = await db.orders.count_documents(query)
    
    # Total revenue
    orders = await db.orders.find(query, {"_id": 0}).to_list(10000)
    total_revenue = sum(order.get('total', 0) for order in orders) / 100  # Convert cents to dollars
    
    # Orders by status
    orders_by_status = {}
    for order in orders:
        status = order.get('status', 'unknown')
        orders_by_status[status] = orders_by_status.get(status, 0) + 1
    
    # Low inventory products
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

# Config endpoint
@api_router.get("/config")
async def get_config():
    return {
        "stripe_publishable_key": STRIPE_PUBLISHABLE_KEY,
        "groq_enabled": bool(GROQ_API_KEY)
    }

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
