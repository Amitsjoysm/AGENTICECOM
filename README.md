# Agentic Commerce Protocol (ACP) Platform

A production-ready platform for integrating with ChatGPT Instant Checkout using the Agentic Commerce Protocol.

## Features

### 🤖 AI-Powered Feed Generation
- Automatic product feed optimization using Groq AI (Llama 3.3 70B)
- Parlant.io-inspired architecture for predictable AI enhancements
- Support for JSON and CSV feed formats

### 🏪 Multi-Merchant Support
- Isolated inventories per merchant
- Role-based access control (Admin, Merchant, Staff)
- Merchant-specific dashboards and analytics

### 📦 Complete Product Management
- Full CRUD operations for products
- Inventory tracking with low-stock alerts
- Product categorization and branding

### 💳 ACP-Compliant Checkout
- Stripe Shared Payment Token (SPT) integration
- Single-item checkout flow (ACP specification)
- Webhook handlers for Stripe and OpenAI events

### 📊 Analytics & Monitoring
- Real-time dashboard with key metrics
- Order status tracking
- Revenue analytics
- Webhook event logging

## Tech Stack

- **Backend**: FastAPI + MongoDB + Motor (async)
- **Frontend**: React + shadcn/ui + TailwindCSS
- **AI**: Groq API (Llama 3.3 70B Versatile)
- **Payment**: Stripe with SPT support
- **Auth**: JWT-based authentication with bcrypt

## Quick Start

### Environment Setup

**Backend** (`/app/backend/.env`):
```env
MONGO_URL="mongodb://localhost:27017"
DB_NAME="acp_commerce"
GROQ_API_KEY="gsk_..."
STRIPE_SECRET_KEY="sk_test_..."
STRIPE_PUBLISHABLE_KEY="pk_test_..."
```

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login user
- `GET /api/auth/me` - Get current user

### Products
- `POST /api/products` - Create product
- `GET /api/products` - List products
- `PUT /api/products/{id}` - Update product
- `DELETE /api/products/{id}` - Delete product

### Feed Generation
- `POST /api/feeds/generate` - Generate product feed (JSON/CSV)
- `POST /api/feeds/ai-enhance` - Enhance products with AI

### ACP Checkout
- `POST /api/checkout_sessions` - Create checkout session
- `POST /api/checkout_sessions/{id}/complete` - Complete checkout

### Orders
- `GET /api/orders` - List orders
- `PUT /api/orders/{id}/status` - Update order status

### Webhooks
- `POST /api/webhooks/stripe` - Stripe webhook handler
- `POST /api/webhooks/openai` - OpenAI ACP webhook handler

## Stripe Test Keys (Provided)
```
Publishable: pk_test_51SXgTFRlo1qH4prA8HLil9CTG58sjy5MPNzx1nonO1tVjbFBDlUPZlS1taNa81mgOs5plHAU4JTA4b31OSbftTAh00E0m2LThF
Secret: sk_test_51SXgTFRlo1qH4prATjWhYKg0cKawDHesbcTjPfWuuAUmJBpCy8zb4aM4S3xCkBlpEcUxBBSXRjH19BN8qmYmrwyc00LRwBlIlL
```

## User Roles

- **Admin**: Full system access
- **Merchant**: Manage own products, orders, feeds
- **Staff**: View products and orders (read-only)

Built with ❤️ for the Agentic Commerce Protocol
