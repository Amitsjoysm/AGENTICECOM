#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for ChatGPT Agentic Checkout Platform
Tests all endpoints systematically following the review request specifications
"""

import requests
import json
import uuid
import time
from datetime import datetime
from typing import Dict, Any, Optional

# Configuration
BASE_URL = "https://final-launch-prep.preview.emergentagent.com/api"
HEADERS = {"Content-Type": "application/json"}

class ACPTester:
    def __init__(self):
        self.base_url = BASE_URL
        self.headers = HEADERS.copy()
        self.tokens = {}
        self.test_data = {}
        self.results = []
        
    def log_result(self, test_name: str, status: str, details: str = ""):
        """Log test result"""
        result = {
            "test": test_name,
            "status": status,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.results.append(result)
        
        status_icon = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⚠️"
        print(f"{status_icon} {status}: {test_name}")
        if details:
            print(f"   Details: {details}")
    
    def make_request(self, method: str, endpoint: str, data: Optional[Dict] = None, 
                    headers: Optional[Dict] = None, expected_status: int = 200) -> Dict[str, Any]:
        """Make HTTP request with error handling"""
        url = f"{self.base_url}{endpoint}"
        req_headers = self.headers.copy()
        if headers:
            req_headers.update(headers)
            
        try:
            if method.upper() == "GET":
                response = requests.get(url, headers=req_headers, timeout=30)
            elif method.upper() == "POST":
                response = requests.post(url, json=data, headers=req_headers, timeout=30)
            elif method.upper() == "PUT":
                response = requests.put(url, json=data, headers=req_headers, timeout=30)
            elif method.upper() == "DELETE":
                response = requests.delete(url, headers=req_headers, timeout=30)
            else:
                raise ValueError(f"Unsupported method: {method}")
                
            return {
                "status_code": response.status_code,
                "data": response.json() if response.content else {},
                "success": response.status_code == expected_status
            }
        except requests.exceptions.RequestException as e:
            return {
                "status_code": 0,
                "data": {"error": str(e)},
                "success": False
            }
        except json.JSONDecodeError:
            return {
                "status_code": response.status_code,
                "data": {"error": "Invalid JSON response"},
                "success": False
            }

    def set_auth_header(self, token: str):
        """Set authorization header"""
        self.headers["Authorization"] = f"Bearer {token}"

    # ========================================================================
    # PHASE 1: Authentication & Core Setup
    # ========================================================================
    
    def test_user_registration(self):
        """Test 1: User Registration"""
        data = {
            "email": "test@example.com",
            "password": "TestPass123!",
            "name": "Test User",
            "role": "admin"
        }
        
        result = self.make_request("POST", "/auth/register", data)
        
        if result["success"] and "token" in result["data"] and "user" in result["data"]:
            self.tokens["admin"] = result["data"]["token"]
            self.test_data["admin_user"] = result["data"]["user"]
            self.log_result("User Registration", "PASS", f"User created with ID: {result['data']['user']['id']}")
        else:
            self.log_result("User Registration", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_user_login(self):
        """Test 2: User Login"""
        data = {
            "email": "test@example.com",
            "password": "TestPass123!"
        }
        
        result = self.make_request("POST", "/auth/login", data)
        
        if result["success"] and "token" in result["data"]:
            self.tokens["login"] = result["data"]["token"]
            self.log_result("User Login", "PASS", "Login successful")
        else:
            self.log_result("User Login", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_get_current_user(self):
        """Test 3: Get Current User"""
        if "admin" not in self.tokens:
            self.log_result("Get Current User", "SKIP", "No admin token available")
            return
            
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("GET", "/auth/me", headers=headers)
        
        if result["success"] and "id" in result["data"]:
            self.log_result("Get Current User", "PASS", f"User ID: {result['data']['id']}")
        else:
            self.log_result("Get Current User", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    # ========================================================================
    # PHASE 2: Super Admin Features
    # ========================================================================
    
    def test_create_super_admin(self):
        """Test 4: Create Super Admin User"""
        data = {
            "email": "superadmin@example.com",
            "password": "Admin123!",
            "name": "Super Admin",
            "role": "super_admin"
        }
        
        result = self.make_request("POST", "/auth/register", data)
        
        if result["success"] and "token" in result["data"]:
            self.tokens["super_admin"] = result["data"]["token"]
            self.test_data["super_admin_user"] = result["data"]["user"]
            self.log_result("Create Super Admin", "PASS", f"Super admin created with ID: {result['data']['user']['id']}")
        else:
            self.log_result("Create Super Admin", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_create_merchant_user(self):
        """Test 4b: Create Merchant User"""
        data = {
            "email": "merchant@example.com",
            "password": "Merchant123!",
            "name": "Test Merchant",
            "role": "merchant"
        }
        
        result = self.make_request("POST", "/auth/register", data)
        
        if result["success"] and "token" in result["data"]:
            self.tokens["merchant"] = result["data"]["token"]
            self.test_data["merchant_user"] = result["data"]["user"]
            self.log_result("Create Merchant User", "PASS", f"Merchant created with ID: {result['data']['user']['id']}")
        else:
            self.log_result("Create Merchant User", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_list_users(self):
        """Test 5: List Users (Super Admin only)"""
        if "super_admin" not in self.tokens:
            self.log_result("List Users", "SKIP", "No super admin token available")
            return
            
        headers = {"Authorization": f"Bearer {self.tokens['super_admin']}"}
        result = self.make_request("GET", "/admin/users", headers=headers)
        
        if result["success"] and "users" in result["data"]:
            user_count = len(result["data"]["users"])
            self.log_result("List Users", "PASS", f"Retrieved {user_count} users")
        else:
            self.log_result("List Users", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")
        
        # Test with non-admin token (should fail)
        if "admin" in self.tokens:
            headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
            result = self.make_request("GET", "/admin/users", headers=headers, expected_status=403)
            if result["status_code"] == 403:
                self.log_result("List Users - Authorization Check", "PASS", "Non-admin correctly denied")
            else:
                self.log_result("List Users - Authorization Check", "FAIL", "Non-admin should be denied")

    def test_generate_api_key(self):
        """Test 6: Generate API Key for User"""
        if "super_admin" not in self.tokens or "admin_user" not in self.test_data:
            self.log_result("Generate API Key", "SKIP", "Missing prerequisites")
            return
            
        user_id = self.test_data["admin_user"]["id"]
        headers = {"Authorization": f"Bearer {self.tokens['super_admin']}"}
        result = self.make_request("POST", f"/admin/users/{user_id}/generate-api-key", headers=headers)
        
        if result["success"] and "api_key" in result["data"] and result["data"]["api_key"].startswith("sk_live_"):
            self.log_result("Generate API Key", "PASS", f"API key generated: {result['data']['api_key'][:20]}...")
        else:
            self.log_result("Generate API Key", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_list_pricing_plans(self):
        """Test 7: List Pricing Plans"""
        if "super_admin" not in self.tokens:
            self.log_result("List Pricing Plans", "SKIP", "No super admin token available")
            return
            
        headers = {"Authorization": f"Bearer {self.tokens['super_admin']}"}
        result = self.make_request("GET", "/admin/plans", headers=headers)
        
        if result["success"] and isinstance(result["data"], list):
            plan_names = [plan.get("name", "Unknown") for plan in result["data"]]
            self.log_result("List Pricing Plans", "PASS", f"Plans found: {', '.join(plan_names)}")
        else:
            self.log_result("List Pricing Plans", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_create_custom_plan(self):
        """Test 8: Create Custom Plan"""
        if "super_admin" not in self.tokens:
            self.log_result("Create Custom Plan", "SKIP", "No super admin token available")
            return
            
        data = {
            "name": "Test Plan",
            "type": "starter",
            "monthly_fee": 29.99,
            "included_products": 500,
            "per_extra_product": 0.15,
            "per_checkout": 0.50,
            "features": ["feature1", "feature2"]
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['super_admin']}"}
        result = self.make_request("POST", "/admin/plans", data, headers=headers)
        
        if result["success"] and "id" in result["data"]:
            self.test_data["custom_plan_id"] = result["data"]["id"]
            self.log_result("Create Custom Plan", "PASS", f"Plan created with ID: {result['data']['id']}")
        else:
            self.log_result("Create Custom Plan", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_list_llm_providers(self):
        """Test 9: List LLM Providers"""
        if "super_admin" not in self.tokens:
            self.log_result("List LLM Providers", "SKIP", "No super admin token available")
            return
            
        headers = {"Authorization": f"Bearer {self.tokens['super_admin']}"}
        result = self.make_request("GET", "/admin/llm-providers", headers=headers)
        
        if result["success"]:
            provider_count = len(result["data"]) if isinstance(result["data"], list) else 0
            self.log_result("List LLM Providers", "PASS", f"Found {provider_count} LLM providers")
        else:
            self.log_result("List LLM Providers", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_create_llm_provider(self):
        """Test 10: Create/Update LLM Provider"""
        if "super_admin" not in self.tokens:
            self.log_result("Create LLM Provider", "SKIP", "No super admin token available")
            return
            
        data = {
            "provider": "groq",
            "task": "orchestrator",
            "api_key": "test_key_12345",
            "model_name": "llama-3.3-70b-versatile",
            "enabled": True
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['super_admin']}"}
        result = self.make_request("POST", "/admin/llm-providers", data, headers=headers)
        
        if result["success"] and "id" in result["data"]:
            self.test_data["llm_provider_id"] = result["data"]["id"]
            self.log_result("Create LLM Provider", "PASS", f"LLM provider created with ID: {result['data']['id']}")
        else:
            self.log_result("Create LLM Provider", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    # ========================================================================
    # PHASE 3: Product Management
    # ========================================================================
    
    def test_create_product_extended(self):
        """Test 11: Create Product with Extended Fields"""
        if "admin" not in self.tokens:
            self.log_result("Create Product Extended", "SKIP", "No admin token available")
            return
            
        data = {
            "title": "Premium Wireless Headphones",
            "description": "High-quality wireless headphones with noise cancellation and premium sound quality",
            "price": 299.99,
            "currency": "USD",
            "inventory_quantity": 100,
            "gtin": "1234567890123",
            "mpn": "WH-1000XM5",
            "brand": "AudioTech",
            "product_category": "Electronics > Audio > Headphones",
            "color": "Black",
            "size": "One Size",
            "material": "Plastic, Metal",
            "gender": "Unisex",
            "item_length": "25.4",
            "item_width": "20.3",
            "item_height": "7.6",
            "item_weight": "250g",
            "sale_price": 249.99,
            "condition": "new",
            "return_policy_url": "https://example.com/returns",
            "warranty": "2 years manufacturer warranty",
            "image_link": "https://example.com/headphones.jpg",
            "enable_search": True,
            "enable_checkout": True
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("POST", "/products", data, headers=headers)
        
        if result["success"] and "id" in result["data"]:
            self.test_data["product_id"] = result["data"]["id"]
            self.log_result("Create Product Extended", "PASS", f"Product created with ID: {result['data']['id']}")
        else:
            self.log_result("Create Product Extended", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_list_products(self):
        """Test 12: List Products"""
        if "admin" not in self.tokens:
            self.log_result("List Products", "SKIP", "No admin token available")
            return
            
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("GET", "/products", headers=headers)
        
        if result["success"] and "products" in result["data"]:
            product_count = len(result["data"]["products"])
            self.log_result("List Products", "PASS", f"Retrieved {product_count} products")
        else:
            self.log_result("List Products", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_update_product(self):
        """Test 13: Update Product"""
        if "admin" not in self.tokens or "product_id" not in self.test_data:
            self.log_result("Update Product", "SKIP", "Missing prerequisites")
            return
            
        product_id = self.test_data["product_id"]
        data = {
            "price": 49.99,
            "inventory_quantity": 50
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("PUT", f"/products/{product_id}", data, headers=headers)
        
        if result["success"]:
            self.log_result("Update Product", "PASS", "Product updated successfully")
        else:
            self.log_result("Update Product", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_delete_product(self):
        """Test 14: Delete Product"""
        if "admin" not in self.tokens:
            self.log_result("Delete Product", "SKIP", "No admin token available")
            return
            
        # Create a test product first
        data = {
            "title": "Test Product for Deletion",
            "description": "This product will be deleted",
            "price": 19.99,
            "currency": "USD",
            "inventory_quantity": 10
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        create_result = self.make_request("POST", "/products", data, headers=headers)
        
        if not create_result["success"]:
            self.log_result("Delete Product", "FAIL", "Could not create test product")
            return
            
        test_product_id = create_result["data"]["id"]
        delete_result = self.make_request("DELETE", f"/products/{test_product_id}", headers=headers)
        
        if delete_result["success"]:
            self.log_result("Delete Product", "PASS", "Product deleted successfully")
        else:
            self.log_result("Delete Product", "FAIL", f"Status: {delete_result['status_code']}, Error: {delete_result['data']}")

    # ========================================================================
    # PHASE 4: CSV Import & Bulk Operations
    # ========================================================================
    
    def test_bulk_product_import(self):
        """Test 15: Bulk Product Import"""
        if "admin" not in self.tokens:
            self.log_result("Bulk Product Import", "SKIP", "No admin token available")
            return
            
        data = {
            "products": [
                {
                    "title": "Bulk Product 1",
                    "description": "First bulk imported product",
                    "price": 29.99,
                    "currency": "USD",
                    "inventory_quantity": 25,
                    "brand": "BulkBrand",
                    "category": "Electronics"
                },
                {
                    "title": "Bulk Product 2", 
                    "description": "Second bulk imported product",
                    "price": 39.99,
                    "currency": "USD",
                    "inventory_quantity": 15,
                    "brand": "BulkBrand",
                    "category": "Electronics"
                },
                {
                    "title": "Bulk Product 3",
                    "description": "Third bulk imported product", 
                    "price": 49.99,
                    "currency": "USD",
                    "inventory_quantity": 35,
                    "brand": "BulkBrand",
                    "category": "Electronics"
                }
            ],
            "auto_map_fields": True
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("POST", "/products/bulk-import", data, headers=headers)
        
        if result["success"] and "imported" in result["data"]:
            imported_count = result["data"]["imported"]
            total_count = result["data"]["total"]
            self.log_result("Bulk Product Import", "PASS", f"Imported {imported_count}/{total_count} products")
        else:
            self.log_result("Bulk Product Import", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    # ========================================================================
    # PHASE 5: Feed Generation
    # ========================================================================
    
    def test_generate_json_feed(self):
        """Test 16: Generate JSON Feed"""
        if "admin" not in self.tokens:
            self.log_result("Generate JSON Feed", "SKIP", "No admin token available")
            return
            
        data = {
            "format": "json",
            "use_ai_enhancement": False
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("POST", "/feeds/generate", data, headers=headers)
        
        if result["success"] and "products" in result["data"]:
            product_count = len(result["data"]["products"])
            self.log_result("Generate JSON Feed", "PASS", f"Generated feed with {product_count} products")
        else:
            self.log_result("Generate JSON Feed", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_generate_csv_feed(self):
        """Test 17: Generate CSV Feed"""
        if "admin" not in self.tokens:
            self.log_result("Generate CSV Feed", "SKIP", "No admin token available")
            return
            
        data = {
            "format": "csv",
            "use_ai_enhancement": False
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        
        # For CSV, we expect a different response format
        try:
            url = f"{self.base_url}/feeds/generate"
            response = requests.post(url, json=data, headers=headers, timeout=30)
            
            if response.status_code == 200 and response.headers.get('content-type', '').startswith('text/csv'):
                self.log_result("Generate CSV Feed", "PASS", "CSV feed generated successfully")
            else:
                self.log_result("Generate CSV Feed", "FAIL", f"Status: {response.status_code}, Content-Type: {response.headers.get('content-type')}")
        except Exception as e:
            self.log_result("Generate CSV Feed", "FAIL", f"Error: {str(e)}")

    def test_ai_enhanced_feed(self):
        """Test 18: AI-Enhanced Feed"""
        if "admin" not in self.tokens:
            self.log_result("AI Enhanced Feed", "SKIP", "No admin token available")
            return
            
        data = {
            "format": "json",
            "use_ai_enhancement": True
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("POST", "/feeds/generate", data, headers=headers)
        
        if result["success"]:
            self.log_result("AI Enhanced Feed", "PASS", "AI-enhanced feed generated (may use fallback if no LLM configured)")
        else:
            self.log_result("AI Enhanced Feed", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    # ========================================================================
    # PHASE 6: ACP Checkout Spec
    # ========================================================================
    
    def test_create_checkout_session(self):
        """Test 19: Create Checkout Session"""
        if "product_id" not in self.test_data:
            self.log_result("Create Checkout Session", "SKIP", "No product available")
            return
            
        data = {
            "items": [
                {
                    "id": self.test_data["product_id"],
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
        
        result = self.make_request("POST", "/checkout_sessions", data)
        
        if result["success"] and "id" in result["data"]:
            self.test_data["session_id"] = result["data"]["id"]
            status = result["data"].get("status", "unknown")
            self.log_result("Create Checkout Session", "PASS", f"Session created with ID: {result['data']['id']}, Status: {status}")
        else:
            self.log_result("Create Checkout Session", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_get_checkout_session(self):
        """Test 20: Get Checkout Session"""
        if "session_id" not in self.test_data:
            self.log_result("Get Checkout Session", "SKIP", "No session available")
            return
            
        session_id = self.test_data["session_id"]
        result = self.make_request("GET", f"/checkout_sessions/{session_id}")
        
        if result["success"] and "id" in result["data"]:
            self.log_result("Get Checkout Session", "PASS", f"Retrieved session: {result['data']['id']}")
        else:
            self.log_result("Get Checkout Session", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_update_checkout_session(self):
        """Test 21: Update Checkout Session"""
        if "session_id" not in self.test_data:
            self.log_result("Update Checkout Session", "SKIP", "No session available")
            return
            
        session_id = self.test_data["session_id"]
        data = {
            "fulfillment_option_id": "ship_express"
        }
        
        result = self.make_request("POST", f"/checkout_sessions/{session_id}", data)
        
        if result["success"]:
            self.log_result("Update Checkout Session", "PASS", "Session updated with express shipping")
        else:
            self.log_result("Update Checkout Session", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_complete_checkout(self):
        """Test 22: Complete Checkout"""
        if "session_id" not in self.test_data:
            self.log_result("Complete Checkout", "SKIP", "No session available")
            return
            
        session_id = self.test_data["session_id"]
        data = {
            "payment_token": "spt_test_123",
            "buyer": {
                "email": "customer@example.com",
                "name": "John Doe"
            }
        }
        
        result = self.make_request("POST", f"/checkout_sessions/{session_id}/complete", data)
        
        if result["success"]:
            order_info = result["data"].get("order", {})
            order_id = order_info.get("id", "unknown")
            self.test_data["order_id"] = order_id
            self.log_result("Complete Checkout", "PASS", f"Checkout completed, Order ID: {order_id}")
        else:
            self.log_result("Complete Checkout", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_cancel_checkout(self):
        """Test 23: Cancel Checkout"""
        # Create a new session for cancellation test
        if "product_id" not in self.test_data:
            self.log_result("Cancel Checkout", "SKIP", "No product available")
            return
            
        # Create new session
        data = {
            "items": [
                {
                    "id": self.test_data["product_id"],
                    "quantity": 1
                }
            ]
        }
        
        create_result = self.make_request("POST", "/checkout_sessions", data)
        
        if not create_result["success"]:
            self.log_result("Cancel Checkout", "FAIL", "Could not create session for cancellation")
            return
            
        session_id = create_result["data"]["id"]
        cancel_result = self.make_request("POST", f"/checkout_sessions/{session_id}/cancel")
        
        if cancel_result["success"]:
            self.log_result("Cancel Checkout", "PASS", "Session cancelled successfully")
        else:
            self.log_result("Cancel Checkout", "FAIL", f"Status: {cancel_result['status_code']}, Error: {cancel_result['data']}")

    # ========================================================================
    # PHASE 7: Order Management
    # ========================================================================
    
    def test_list_orders(self):
        """Test 24: List Orders"""
        if "admin" not in self.tokens:
            self.log_result("List Orders", "SKIP", "No admin token available")
            return
            
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("GET", "/orders", headers=headers)
        
        if result["success"] and "orders" in result["data"]:
            order_count = len(result["data"]["orders"])
            self.log_result("List Orders", "PASS", f"Retrieved {order_count} orders")
        else:
            self.log_result("List Orders", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_get_order_details(self):
        """Test 25: Get Order Details"""
        if "admin" not in self.tokens or "order_id" not in self.test_data:
            self.log_result("Get Order Details", "SKIP", "Missing prerequisites")
            return
            
        order_id = self.test_data["order_id"]
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("GET", f"/orders/{order_id}", headers=headers)
        
        if result["success"] and "order_id" in result["data"]:
            self.log_result("Get Order Details", "PASS", f"Retrieved order: {result['data']['order_id']}")
        else:
            self.log_result("Get Order Details", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_update_order_status(self):
        """Test 26: Update Order Status"""
        if "admin" not in self.tokens or "order_id" not in self.test_data:
            self.log_result("Update Order Status", "SKIP", "Missing prerequisites")
            return
            
        order_id = self.test_data["order_id"]
        data = {
            "status": "shipped",
            "tracking_number": "TRACK123"
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("PUT", f"/orders/{order_id}/status", data, headers=headers)
        
        if result["success"]:
            self.log_result("Update Order Status", "PASS", "Order status updated to shipped")
        else:
            self.log_result("Update Order Status", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    # ========================================================================
    # PHASE 8: Usage Tracking & Billing
    # ========================================================================
    
    def test_get_usage_stats(self):
        """Test 27: Get Usage Stats"""
        if "merchant" not in self.tokens:
            self.log_result("Get Usage Stats", "SKIP", "No merchant token available")
            return
            
        headers = {"Authorization": f"Bearer {self.tokens['merchant']}"}
        result = self.make_request("GET", "/usage/current", headers=headers)
        
        if result["success"] and "usage" in result["data"]:
            usage = result["data"]["usage"]
            self.log_result("Get Usage Stats", "PASS", f"Products: {usage.get('products', 0)}, Checkouts: {usage.get('checkouts', 0)}")
        else:
            self.log_result("Get Usage Stats", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    # ========================================================================
    # PHASE 9: AI Orchestrator
    # ========================================================================
    
    def test_start_orchestrator_conversation(self):
        """Test 29: Start Orchestrator Conversation"""
        if "merchant" not in self.tokens:
            self.log_result("Start Orchestrator Conversation", "SKIP", "No merchant token available")
            return
            
        data = {
            "message": "I want to set up my store"
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['merchant']}"}
        result = self.make_request("POST", "/orchestrator/chat", data, headers=headers)
        
        if result["success"] and "conversation_id" in result["data"]:
            self.test_data["conversation_id"] = result["data"]["conversation_id"]
            response = result["data"].get("response", "")
            self.log_result("Start Orchestrator Conversation", "PASS", f"Conversation started: {response[:100]}...")
        else:
            self.log_result("Start Orchestrator Conversation", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_continue_conversation(self):
        """Test 30: Continue Conversation"""
        if "merchant" not in self.tokens or "conversation_id" not in self.test_data:
            self.log_result("Continue Conversation", "SKIP", "Missing prerequisites")
            return
            
        data = {
            "message": "I sell electronics"
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['merchant']}"}
        result = self.make_request("POST", "/orchestrator/chat", data, headers=headers)
        
        if result["success"] and "response" in result["data"]:
            response = result["data"]["response"]
            self.log_result("Continue Conversation", "PASS", f"AI Response: {response[:100]}...")
        else:
            self.log_result("Continue Conversation", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_get_conversation_history(self):
        """Test 31: Get Conversation History"""
        if "merchant" not in self.tokens:
            self.log_result("Get Conversation History", "SKIP", "No merchant token available")
            return
            
        headers = {"Authorization": f"Bearer {self.tokens['merchant']}"}
        result = self.make_request("GET", "/orchestrator/conversations", headers=headers)
        
        if result["success"] and isinstance(result["data"], list):
            conversation_count = len(result["data"])
            self.log_result("Get Conversation History", "PASS", f"Retrieved {conversation_count} conversations")
        else:
            self.log_result("Get Conversation History", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    # ========================================================================
    # PHASE 10: Analytics
    # ========================================================================
    
    def test_get_dashboard_analytics(self):
        """Test 32: Get Dashboard Analytics"""
        if "admin" not in self.tokens:
            self.log_result("Get Dashboard Analytics", "SKIP", "No admin token available")
            return
            
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("GET", "/analytics/dashboard", headers=headers)
        
        if result["success"] and "total_products" in result["data"]:
            analytics = result["data"]
            self.log_result("Get Dashboard Analytics", "PASS", 
                          f"Products: {analytics.get('total_products', 0)}, "
                          f"Orders: {analytics.get('total_orders', 0)}, "
                          f"Revenue: ${analytics.get('total_revenue', 0)}")
        else:
            self.log_result("Get Dashboard Analytics", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    # ========================================================================
    # PHASE 11: Webhooks
    # ========================================================================
    
    def test_list_webhook_events(self):
        """Test 33: List Webhook Events"""
        if "admin" not in self.tokens:
            self.log_result("List Webhook Events", "SKIP", "No admin token available")
            return
            
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("GET", "/webhooks/logs", headers=headers)
        
        if result["success"] and "logs" in result["data"]:
            log_count = len(result["data"]["logs"])
            self.log_result("List Webhook Events", "PASS", f"Retrieved {log_count} webhook logs")
        else:
            self.log_result("List Webhook Events", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_stripe_webhook_handler(self):
        """Test 34: Stripe Webhook Handler"""
        mock_stripe_event = {
            "id": "evt_test_webhook",
            "object": "event",
            "type": "payment_intent.succeeded",
            "data": {
                "object": {
                    "id": "pi_test_123",
                    "amount": 2999,
                    "currency": "usd",
                    "status": "succeeded"
                }
            }
        }
        
        result = self.make_request("POST", "/webhooks/stripe", mock_stripe_event)
        
        if result["success"]:
            self.log_result("Stripe Webhook Handler", "PASS", "Stripe webhook processed successfully")
        else:
            self.log_result("Stripe Webhook Handler", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    def test_openai_webhook_handler(self):
        """Test 35: OpenAI Webhook Handler"""
        mock_openai_event = {
            "event": "checkout.session.completed",
            "data": {
                "session_id": "sess_test_123",
                "status": "completed"
            }
        }
        
        result = self.make_request("POST", "/webhooks/openai", mock_openai_event)
        
        if result["success"]:
            self.log_result("OpenAI Webhook Handler", "PASS", "OpenAI webhook processed successfully")
        else:
            self.log_result("OpenAI Webhook Handler", "FAIL", f"Status: {result['status_code']}, Error: {result['data']}")

    # ========================================================================
    # ERROR HANDLING & EDGE CASES
    # ========================================================================
    
    def test_authentication_failures(self):
        """Test 36: Authentication Failures"""
        # Test without token
        result = self.make_request("GET", "/auth/me", expected_status=401)
        if result["status_code"] == 401:
            self.log_result("Auth Failure - No Token", "PASS", "Correctly rejected request without token")
        else:
            self.log_result("Auth Failure - No Token", "FAIL", f"Expected 401, got {result['status_code']}")
        
        # Test admin endpoint with regular user token (if available)
        if "admin" in self.tokens:
            headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
            result = self.make_request("GET", "/admin/users", headers=headers, expected_status=403)
            if result["status_code"] == 403:
                self.log_result("Auth Failure - Insufficient Role", "PASS", "Correctly rejected non-super-admin")
            else:
                self.log_result("Auth Failure - Insufficient Role", "FAIL", f"Expected 403, got {result['status_code']}")

    def test_validation_errors(self):
        """Test 37: Validation Errors"""
        if "admin" not in self.tokens:
            self.log_result("Validation Errors", "SKIP", "No admin token available")
            return
            
        # Test product creation with missing required fields
        data = {
            "description": "Missing title and price"
        }
        
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("POST", "/products", data, expected_status=422)
        
        if result["status_code"] in [400, 422]:
            self.log_result("Validation Errors", "PASS", "Correctly rejected invalid product data")
        else:
            self.log_result("Validation Errors", "FAIL", f"Expected 400/422, got {result['status_code']}")

    def test_resource_not_found(self):
        """Test 38: Resource Not Found"""
        if "admin" not in self.tokens:
            self.log_result("Resource Not Found", "SKIP", "No admin token available")
            return
            
        # Test non-existent product
        headers = {"Authorization": f"Bearer {self.tokens['admin']}"}
        result = self.make_request("GET", "/products/non_existent_id", headers=headers, expected_status=404)
        
        if result["status_code"] == 404:
            self.log_result("Resource Not Found - Product", "PASS", "Correctly returned 404 for non-existent product")
        else:
            self.log_result("Resource Not Found - Product", "FAIL", f"Expected 404, got {result['status_code']}")
        
        # Test non-existent order
        result = self.make_request("GET", "/orders/non_existent_id", headers=headers, expected_status=404)
        
        if result["status_code"] == 404:
            self.log_result("Resource Not Found - Order", "PASS", "Correctly returned 404 for non-existent order")
        else:
            self.log_result("Resource Not Found - Order", "FAIL", f"Expected 404, got {result['status_code']}")

    # ========================================================================
    # MAIN TEST RUNNER
    # ========================================================================
    
    def run_all_tests(self):
        """Run all tests in sequence"""
        print("=" * 80)
        print("COMPREHENSIVE BACKEND API TESTING - ChatGPT Agentic Checkout Platform")
        print("=" * 80)
        print()
        
        # Phase 1: Authentication & Core Setup
        print("PHASE 1: Authentication & Core Setup")
        print("-" * 40)
        self.test_user_registration()
        self.test_user_login()
        self.test_get_current_user()
        print()
        
        # Phase 2: Super Admin Features
        print("PHASE 2: Super Admin Features")
        print("-" * 40)
        self.test_create_super_admin()
        self.test_create_merchant_user()
        self.test_list_users()
        self.test_generate_api_key()
        self.test_list_pricing_plans()
        self.test_create_custom_plan()
        self.test_list_llm_providers()
        self.test_create_llm_provider()
        print()
        
        # Phase 3: Product Management
        print("PHASE 3: Product Management")
        print("-" * 40)
        self.test_create_product_extended()
        self.test_list_products()
        self.test_update_product()
        self.test_delete_product()
        print()
        
        # Phase 4: CSV Import & Bulk Operations
        print("PHASE 4: CSV Import & Bulk Operations")
        print("-" * 40)
        self.test_bulk_product_import()
        print()
        
        # Phase 5: Feed Generation
        print("PHASE 5: Feed Generation")
        print("-" * 40)
        self.test_generate_json_feed()
        self.test_generate_csv_feed()
        self.test_ai_enhanced_feed()
        print()
        
        # Phase 6: ACP Checkout Spec
        print("PHASE 6: ACP Checkout Spec")
        print("-" * 40)
        self.test_create_checkout_session()
        self.test_get_checkout_session()
        self.test_update_checkout_session()
        self.test_complete_checkout()
        self.test_cancel_checkout()
        print()
        
        # Phase 7: Order Management
        print("PHASE 7: Order Management")
        print("-" * 40)
        self.test_list_orders()
        self.test_get_order_details()
        self.test_update_order_status()
        print()
        
        # Phase 8: Usage Tracking & Billing
        print("PHASE 8: Usage Tracking & Billing")
        print("-" * 40)
        self.test_get_usage_stats()
        print()
        
        # Phase 9: AI Orchestrator
        print("PHASE 9: AI Orchestrator")
        print("-" * 40)
        self.test_start_orchestrator_conversation()
        self.test_continue_conversation()
        self.test_get_conversation_history()
        print()
        
        # Phase 10: Analytics
        print("PHASE 10: Analytics")
        print("-" * 40)
        self.test_get_dashboard_analytics()
        print()
        
        # Phase 11: Webhooks
        print("PHASE 11: Webhooks")
        print("-" * 40)
        self.test_list_webhook_events()
        self.test_stripe_webhook_handler()
        self.test_openai_webhook_handler()
        print()
        
        # Error Handling & Edge Cases
        print("ERROR HANDLING & EDGE CASES")
        print("-" * 40)
        self.test_authentication_failures()
        self.test_validation_errors()
        self.test_resource_not_found()
        print()
        
        # Summary
        self.print_summary()

    def print_summary(self):
        """Print test summary"""
        print("=" * 80)
        print("TEST SUMMARY")
        print("=" * 80)
        
        passed = len([r for r in self.results if r["status"] == "PASS"])
        failed = len([r for r in self.results if r["status"] == "FAIL"])
        skipped = len([r for r in self.results if r["status"] == "SKIP"])
        total = len(self.results)
        
        print(f"Total Tests: {total}")
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"⚠️ Skipped: {skipped}")
        print()
        
        if failed > 0:
            print("FAILED TESTS:")
            print("-" * 40)
            for result in self.results:
                if result["status"] == "FAIL":
                    print(f"❌ {result['test']}: {result['details']}")
            print()
        
        success_rate = (passed / (passed + failed)) * 100 if (passed + failed) > 0 else 0
        print(f"Success Rate: {success_rate:.1f}%")
        print("=" * 80)


if __name__ == "__main__":
    tester = ACPTester()
    tester.run_all_tests()