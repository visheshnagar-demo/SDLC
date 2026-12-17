# 🍽️ Restaurant Management System & Payment Service Backend

FastAPI backend providing secure Role-Based Authentication (Customer, Staff, Admin), Menu Management, and Ordering Workflow along with Payment & Webhook processing.

## 🚀 Tech Stack
- **Framework**: FastAPI (Python 3.11+)
- **ORM**: SQLAlchemy 2.x
- **Database**: PostgreSQL (Production) / SQLite with StaticPool (Testing)
- **Validation & Serialization**: Pydantic v2
- **Authentication**: JWT (HS256) + bcrypt password hashing (RBAC)
- **Test Runner**: pytest + pytest-cov + HTTPX TestClient

---

## 🔑 Test Credentials
Ready-to-use seeded accounts with all activation flags pre-configured:

| Role | Email | Password | Permissions |
|---|---|---|---|
| **Customer** | `test@example.com` | `testpassword` | View menu, place orders, view/cancel own orders |
| **Staff** | `staff@example.com` | `staffpassword` | Manage categories & items, update order statuses |
| **Admin** | `admin@example.com` | `adminpassword` | Full administrative control across all domains |

---

## 📋 API Endpoints Overview

### Authentication (`/api/v1/auth`)
- `POST /api/v1/auth/login` — Authenticate user and return JWT access token + role claims
- `POST /api/v1/auth/register` — Register a new customer account
- `GET /api/v1/auth/me` — Retrieve profile of currently authenticated user
- `POST /api/v1/auth/logout` — Revoke session / logout

### Menu Management (`/api/v1/menu`)
- `GET /api/v1/menu` — Retrieve complete menu organized by category with available items
- `GET /api/v1/menu/categories` — List all menu categories
- `POST /api/v1/menu/categories` — Create a new menu category (*Staff / Admin*)
- `GET /api/v1/menu/categories/{category_id}` — Get category details
- `PUT /api/v1/menu/categories/{category_id}` — Update category (*Staff / Admin*)
- `DELETE /api/v1/menu/categories/{category_id}` — Delete category (*Staff / Admin*)
- `GET /api/v1/menu/items` — List menu items (supports filtering by `category_id`, `is_available`, search query `q`, pagination `skip`, `limit`)
- `POST /api/v1/menu/items` — Add a new menu item (*Staff / Admin*)
- `GET /api/v1/menu/items/{item_id}` — Get menu item details
- `PUT /api/v1/menu/items/{item_id}` — Update menu item (*Staff / Admin*)
- `PATCH /api/v1/menu/items/{item_id}/availability` — Toggle item availability (*Staff / Admin*)
- `DELETE /api/v1/menu/items/{item_id}` — Delete menu item (*Staff / Admin*)

### Ordering Service (`/api/v1/orders`)
- `POST /api/v1/orders` — Place a new order with items and quantities; validates availability and calculates total amount
- `GET /api/v1/orders` — List orders (Customers view their own; Staff/Admin view all with status filter)
- `GET /api/v1/orders/{order_id}` — Get order details with line items
- `PATCH /api/v1/orders/{order_id}/status` — Update order status: `pending` ➔ `preparing` ➔ `ready` ➔ `delivered` (*Staff / Admin*, or customer cancel)
- `DELETE /api/v1/orders/{order_id}` — Cancel order

---

## 🛠️ Local Development & Testing

### 1. Setup Virtual Environment & Dependencies
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r server/requirements.txt
```

### 2. Run Tests
```bash
pytest
```

### 3. Run Development Server
```bash
python -m uvicorn server.main:app --reload --host 0.0.0.0 --port 8000
```
API Documentation will be available at `http://localhost:8000/docs`.
