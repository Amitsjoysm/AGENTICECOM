"""
Comprehensive data models for Agentic Commerce Platform
Following SOLID principles and production-ready architecture
"""
from pydantic import BaseModel, Field, ConfigDict, EmailStr, field_validator
from typing import List, Optional, Dict, Any, Literal
from datetime import datetime, timezone
from enum import Enum
import uuid


# ============================================================================
# ENUMS
# ============================================================================

class UserRole(str, Enum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    MERCHANT = "merchant"
    STAFF = "staff"


class PlanType(str, Enum):
    STARTER = "starter"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class OrderStatus(str, Enum):
    PENDING = "pending"
    CREATED = "created"
    CONFIRMED = "confirmed"
    PAID = "paid"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class ProductAvailability(str, Enum):
    IN_STOCK = "in_stock"
    OUT_OF_STOCK = "out_of_stock"
    PREORDER = "preorder"


class LLMProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GROQ = "groq"
    GROK = "grok"
    OLLAMA = "ollama"


class LLMTask(str, Enum):
    ORCHESTRATOR = "orchestrator"
    FEED_GENERATION = "feed_generation"
    PRODUCT_ENHANCEMENT = "product_enhancement"


class CheckoutStatus(str, Enum):
    NOT_READY_FOR_PAYMENT = "not_ready_for_payment"
    READY_FOR_PAYMENT = "ready_for_payment"
    COMPLETED = "completed"
    CANCELED = "canceled"


class FulfillmentType(str, Enum):
    SHIPPING = "shipping"
    DIGITAL = "digital"


class MessageType(str, Enum):
    INFO = "info"
    ERROR = "error"


class LinkType(str, Enum):
    TERMS_OF_USE = "terms_of_use"
    PRIVACY_POLICY = "privacy_policy"
    SELLER_SHOP_POLICIES = "seller_shop_policies"


# ============================================================================
# USER & AUTH MODELS
# ============================================================================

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
    plan_type: Optional[PlanType] = None
    credits: int = 0
    api_key: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[UserRole] = None
    plan_type: Optional[PlanType] = None
    credits: Optional[int] = None


# ============================================================================
# PLAN MODELS
# ============================================================================

class Plan(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: f"plan_{uuid.uuid4().hex[:12]}")
    name: str
    type: PlanType
    monthly_fee: float
    included_products: int
    per_extra_product: float
    per_checkout: float
    api_access: bool = False
    multi_store: bool = False
    white_label: bool = False
    support_level: str = "email"
    features: List[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PlanCreate(BaseModel):
    name: str
    type: PlanType
    monthly_fee: float
    included_products: int
    per_extra_product: float
    per_checkout: float
    api_access: bool = False
    multi_store: bool = False
    white_label: bool = False
    support_level: str = "email"
    features: List[str] = []


# ============================================================================
# LLM PROVIDER MODELS
# ============================================================================

class LLMProviderConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: f"llm_{uuid.uuid4().hex[:12]}")
    provider: LLMProvider
    api_key: str
    model_name: str
    task: LLMTask
    enabled: bool = True
    max_tokens: int = 4096
    temperature: float = 0.7
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LLMProviderCreate(BaseModel):
    provider: LLMProvider
    api_key: str
    model_name: str
    task: LLMTask
    enabled: bool = True
    max_tokens: int = 4096
    temperature: float = 0.7


class LLMProviderUpdate(BaseModel):
    api_key: Optional[str] = None
    model_name: Optional[str] = None
    enabled: Optional[bool] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None


# ============================================================================
# CONVERSATION MODELS (AI ORCHESTRATOR)
# ============================================================================

class ConversationMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Conversation(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: f"conv_{uuid.uuid4().hex[:16]}")
    user_id: str
    merchant_id: str
    messages: List[ConversationMessage] = []
    context: Dict[str, Any] = {}
    status: str = "active"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ConversationCreate(BaseModel):
    message: str


class ConversationResponse(BaseModel):
    conversation_id: str
    response: str
    context: Dict[str, Any]


# ============================================================================
# EXTENDED PRODUCT MODELS (FULL OPENAI SPEC)
# ============================================================================

class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    # Core fields
    id: str = Field(default_factory=lambda: f"prod_{uuid.uuid4().hex[:12]}")
    merchant_id: str
    
    # Basic product data
    title: str
    description: str
    link: Optional[str] = None
    gtin: Optional[str] = None
    mpn: Optional[str] = None
    
    # Media
    image_link: Optional[str] = None
    additional_image_links: List[str] = []
    video_link: Optional[str] = None
    model_3d_link: Optional[str] = None
    
    # Pricing
    price: float
    currency: str = "USD"
    sale_price: Optional[float] = None
    sale_price_start: Optional[datetime] = None
    sale_price_end: Optional[datetime] = None
    
    # Availability
    availability: ProductAvailability = ProductAvailability.IN_STOCK
    availability_date: Optional[datetime] = None
    inventory_quantity: int = 0
    expiration_date: Optional[datetime] = None
    
    # OpenAI flags
    enable_search: bool = True
    enable_checkout: bool = True
    
    # Item information
    condition: str = "new"
    product_category: Optional[str] = None
    brand: Optional[str] = None
    material: Optional[str] = None
    dimensions: Optional[str] = None
    weight: Optional[str] = None
    age_group: Optional[str] = None
    
    # Variants
    item_group_id: Optional[str] = None
    item_group_title: Optional[str] = None
    color: Optional[str] = None
    size: Optional[str] = None
    size_system: Optional[str] = None
    gender: Optional[str] = None
    
    # Fulfillment
    shipping: Optional[str] = None
    pickup_method: Optional[str] = None
    pickup_sla: Optional[str] = None
    
    # Merchant info
    seller_name: Optional[str] = None
    seller_url: Optional[str] = None
    seller_privacy_policy: Optional[str] = None
    seller_tos: Optional[str] = None
    
    # Returns
    return_policy_url: Optional[str] = None
    return_window_days: Optional[int] = None
    
    # Reviews
    product_review_count: int = 0
    product_review_rating: Optional[float] = None
    
    # Compliance
    warning: Optional[str] = None
    age_restriction: Optional[int] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProductCreate(BaseModel):
    title: str
    description: str
    link: Optional[str] = None
    gtin: Optional[str] = None
    mpn: Optional[str] = None
    image_link: Optional[str] = None
    additional_image_links: List[str] = []
    price: float
    currency: str = "USD"
    sale_price: Optional[float] = None
    availability: ProductAvailability = ProductAvailability.IN_STOCK
    inventory_quantity: int = 0
    enable_search: bool = True
    enable_checkout: bool = True
    brand: Optional[str] = None
    product_category: Optional[str] = None
    condition: str = "new"
    seller_name: Optional[str] = None
    return_policy_url: Optional[str] = None


class ProductUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    sale_price: Optional[float] = None
    inventory_quantity: Optional[int] = None
    availability: Optional[ProductAvailability] = None
    enable_search: Optional[bool] = None
    enable_checkout: Optional[bool] = None


class BulkProductImport(BaseModel):
    products: List[Dict[str, Any]]
    auto_map_fields: bool = True
    use_ai_enhancement: bool = False


# ============================================================================
# ACP CHECKOUT MODELS (FULL SPEC)
# ============================================================================

class Address(BaseModel):
    name: str
    line_one: str
    line_two: Optional[str] = None
    city: str
    state: str
    country: str
    postal_code: str
    phone_number: Optional[str] = None


class CheckoutItem(BaseModel):
    id: str
    quantity: int = 1


class Buyer(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone_number: Optional[str] = None


class LineItem(BaseModel):
    id: str
    item: CheckoutItem
    base_amount: int
    discount: int
    subtotal: int
    tax: int
    total: int


class Total(BaseModel):
    type: str
    display_text: str
    amount: int


class FulfillmentOption(BaseModel):
    type: FulfillmentType
    id: str
    title: str
    subtitle: Optional[str] = None
    carrier_info: Optional[str] = None
    earliest_delivery_time: Optional[str] = None
    latest_delivery_time: Optional[str] = None
    subtotal: int
    tax: int
    total: int


class Message(BaseModel):
    type: MessageType
    code: Optional[str] = None
    param: Optional[str] = None
    content_type: str = "plain"
    content: str


class Link(BaseModel):
    type: LinkType
    url: str


class PaymentProvider(BaseModel):
    provider: str = "stripe"
    supported_payment_methods: List[str] = ["card"]


class PaymentData(BaseModel):
    token: str
    provider: str = "stripe"
    billing_address: Optional[Address] = None


class CheckoutSessionCreate(BaseModel):
    items: List[CheckoutItem]
    buyer: Optional[Buyer] = None
    fulfillment_address: Optional[Address] = None


class CheckoutSessionUpdate(BaseModel):
    items: Optional[List[CheckoutItem]] = None
    buyer: Optional[Buyer] = None
    fulfillment_address: Optional[Address] = None
    fulfillment_option_id: Optional[str] = None


class CheckoutSessionComplete(BaseModel):
    buyer: Buyer
    payment_data: PaymentData


class CheckoutSession(BaseModel):
    id: str
    payment_provider: PaymentProvider
    status: CheckoutStatus
    currency: str
    line_items: List[LineItem]
    buyer: Optional[Buyer] = None
    fulfillment_address: Optional[Address] = None
    fulfillment_options: List[FulfillmentOption] = []
    fulfillment_option_id: Optional[str] = None
    totals: List[Total]
    messages: List[Message] = []
    links: List[Link] = []
    order: Optional[Dict[str, Any]] = None


# ============================================================================
# ORDER MODELS
# ============================================================================

class Order(BaseModel):
    model_config = ConfigDict(extra="ignore")
    order_id: str = Field(default_factory=lambda: f"order_{uuid.uuid4().hex[:12]}")
    checkout_session_id: str
    merchant_id: str
    buyer: Optional[Buyer] = None
    line_items: List[LineItem]
    fulfillment_address: Optional[Address] = None
    fulfillment_option_id: Optional[str] = None
    subtotal: int
    tax: int
    shipping: int
    total: int
    currency: str
    status: OrderStatus = OrderStatus.PENDING
    payment_intent_id: Optional[str] = None
    permalink_url: Optional[str] = None
    tracking_number: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ============================================================================
# USAGE & BILLING MODELS
# ============================================================================

class UsageRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: f"usage_{uuid.uuid4().hex[:12]}")
    merchant_id: str
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    product_count: int = 0
    checkout_count: int = 0
    product_charge: float = 0.0
    checkout_charge: float = 0.0
    total_charge: float = 0.0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ============================================================================
# WEBHOOK MODELS
# ============================================================================

class WebhookLog(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str
    payload: Dict[str, Any]
    source: str
    processed: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ============================================================================
# FEED MODELS
# ============================================================================

class FeedGenerationRequest(BaseModel):
    product_ids: Optional[List[str]] = None
    format: str = "json"
    use_ai_enhancement: bool = False


class AIFeedEnhancementRequest(BaseModel):
    products: List[Dict[str, Any]]
    instructions: Optional[str] = None
