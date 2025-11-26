#!/usr/bin/env python3
"""
Focused Backend API Testing - Key Issues
"""

import requests
import json
import uuid
import time
from datetime import datetime

BASE_URL = "https://final-launch-prep.preview.emergentagent.com/api"
HEADERS = {"Content-Type": "application/json"}

def test_fresh_registration_and_checkout():
    """Test with fresh users and checkout flow"""
    print("=" * 60)
    print("FOCUSED BACKEND TESTING - Key Issues")
    print("=" * 60)
    
    # Generate unique emails
    timestamp = int(time.time())
    admin_email = f"admin_{timestamp}@example.com"
    merchant_email = f"merchant_{timestamp}@example.com"
    super_admin_email = f"superadmin_{timestamp}@example.com"
    
    tokens = {}
    test_data = {}
    
    # 1. Create Super Admin
    print("\n1. Creating Super Admin...")
    data = {
        "email": super_admin_email,
        "password": "Admin123!",
        "name": "Super Admin",
        "role": "super_admin"
    }
    
    response = requests.post(f"{BASE_URL}/auth/register", json=data, headers=HEADERS)
    if response.status_code == 200:
        result = response.json()
        tokens["super_admin"] = result["token"]
        print("✅ Super Admin created successfully")
    else:
        print(f"❌ Super Admin creation failed: {response.status_code} - {response.text}")
        return
    
    # 2. Create Merchant
    print("\n2. Creating Merchant...")
    data = {
        "email": merchant_email,
        "password": "Merchant123!",
        "name": "Test Merchant",
        "role": "merchant"
    }
    
    response = requests.post(f"{BASE_URL}/auth/register", json=data, headers=HEADERS)
    if response.status_code == 200:
        result = response.json()
        tokens["merchant"] = result["token"]
        test_data["merchant_user"] = result["user"]
        print("✅ Merchant created successfully")
    else:
        print(f"❌ Merchant creation failed: {response.status_code} - {response.text}")
        return
    
    # 3. Create Admin
    print("\n3. Creating Admin...")
    data = {
        "email": admin_email,
        "password": "Admin123!",
        "name": "Test Admin",
        "role": "admin"
    }
    
    response = requests.post(f"{BASE_URL}/auth/register", json=data, headers=HEADERS)
    if response.status_code == 200:
        result = response.json()
        tokens["admin"] = result["token"]
        print("✅ Admin created successfully")
    else:
        print(f"❌ Admin creation failed: {response.status_code} - {response.text}")
        return
    
    # 4. Test LLM Provider Creation
    print("\n4. Testing LLM Provider Creation...")
    data = {
        "provider": "groq",
        "task": "orchestrator",
        "api_key": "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",
        "model_name": "llama-3.3-70b-versatile",
        "enabled": True
    }
    
    headers = HEADERS.copy()
    headers["Authorization"] = f"Bearer {tokens['super_admin']}"
    response = requests.post(f"{BASE_URL}/admin/llm-providers", json=data, headers=headers)
    if response.status_code == 200:
        print("✅ LLM Provider created successfully")
    else:
        print(f"❌ LLM Provider creation failed: {response.status_code} - {response.text}")
    
    # 5. Create Product (with merchant token)
    print("\n5. Creating Product with Merchant...")
    data = {
        "title": "Test Wireless Headphones",
        "description": "High-quality wireless headphones for testing",
        "price": 199.99,
        "currency": "USD",
        "inventory_quantity": 50,
        "brand": "TestBrand",
        "product_category": "Electronics",
        "enable_checkout": True
    }
    
    headers = HEADERS.copy()
    headers["Authorization"] = f"Bearer {tokens['merchant']}"
    response = requests.post(f"{BASE_URL}/products", json=data, headers=headers)
    if response.status_code == 200:
        result = response.json()
        test_data["product_id"] = result["id"]
        print(f"✅ Product created successfully: {result['id']}")
    else:
        print(f"❌ Product creation failed: {response.status_code} - {response.text}")
        return
    
    # 6. Test Checkout Session Creation
    print("\n6. Testing Checkout Session Creation...")
    data = {
        "items": [
            {
                "id": test_data["product_id"],
                "quantity": 1
            }
        ],
        "fulfillment_address": {
            "name": "John Doe",
            "line_one": "123 Main St",
            "city": "New York",
            "state": "NY",
            "postal_code": "10001",
            "country": "US"
        }
    }
    
    response = requests.post(f"{BASE_URL}/checkout_sessions", json=data, headers=HEADERS)
    if response.status_code == 200:
        result = response.json()
        test_data["session_id"] = result["id"]
        print(f"✅ Checkout session created: {result['id']}")
        print(f"   Status: {result.get('status', 'unknown')}")
        
        # Test completing the checkout
        print("\n7. Testing Checkout Completion...")
        completion_data = {
            "buyer": {
                "email": "customer@example.com",
                "first_name": "John",
                "last_name": "Doe"
            },
            "payment_data": {
                "token": "spt_test_123"
            }
        }
        
        response = requests.post(f"{BASE_URL}/checkout_sessions/{test_data['session_id']}/complete", 
                               json=completion_data, headers=HEADERS)
        if response.status_code == 200:
            result = response.json()
            order_info = result.get("order", {})
            print(f"✅ Checkout completed successfully")
            if "id" in order_info:
                test_data["order_id"] = order_info["id"]
                print(f"   Order ID: {order_info['id']}")
        else:
            print(f"❌ Checkout completion failed: {response.status_code} - {response.text}")
    else:
        print(f"❌ Checkout session creation failed: {response.status_code} - {response.text}")
    
    # 8. Test Orchestrator (with merchant token)
    print("\n8. Testing AI Orchestrator...")
    data = {
        "message": "I want to set up my store"
    }
    
    headers = HEADERS.copy()
    headers["Authorization"] = f"Bearer {tokens['merchant']}"
    response = requests.post(f"{BASE_URL}/orchestrator/chat", json=data, headers=headers)
    if response.status_code == 200:
        result = response.json()
        print("✅ Orchestrator conversation started")
        print(f"   Response: {result.get('response', '')[:100]}...")
    else:
        print(f"❌ Orchestrator failed: {response.status_code} - {response.text}")
    
    # 9. Test Usage Stats (with merchant token)
    print("\n9. Testing Usage Stats...")
    headers = HEADERS.copy()
    headers["Authorization"] = f"Bearer {tokens['merchant']}"
    response = requests.get(f"{BASE_URL}/usage/current", headers=headers)
    if response.status_code == 200:
        result = response.json()
        usage = result.get("usage", {})
        print(f"✅ Usage stats retrieved")
        print(f"   Products: {usage.get('products', 0)}, Checkouts: {usage.get('checkouts', 0)}")
    else:
        print(f"❌ Usage stats failed: {response.status_code} - {response.text}")
    
    # 10. Test Feed Generation
    print("\n10. Testing Feed Generation...")
    data = {
        "format": "json",
        "use_ai_enhancement": False
    }
    
    headers = HEADERS.copy()
    headers["Authorization"] = f"Bearer {tokens['merchant']}"
    response = requests.post(f"{BASE_URL}/feeds/generate", json=data, headers=headers)
    if response.status_code == 200:
        result = response.json()
        product_count = len(result.get("products", []))
        print(f"✅ Feed generated with {product_count} products")
    else:
        print(f"❌ Feed generation failed: {response.status_code} - {response.text}")
    
    print("\n" + "=" * 60)
    print("FOCUSED TESTING COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    test_fresh_registration_and_checkout()