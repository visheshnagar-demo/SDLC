# Hospital Management System Backend

FastAPI backend providing secure, role-based authentication and portal APIs for doctors and patients.

## Features
- **Role-Based Authentication**: Secure login for Doctors and Patients with role-checking and token issuance.
- **JWT Session Management**: Signed HMAC-SHA256 tokens with configurable expiration.
- **Password Security**: Bcrypt cryptographic hashing for all credentials.
- **Role-Based Access Control**: Strict route protection preventing unauthorized cross-portal access.
- **Audit Logging**: Comprehensive logging of login success/failure and logout events.

## API Endpoints
- `POST /api/v1/auth/login` - Authenticate using email/MRN and password with optional role validation.
- `POST /api/v1/auth/register` - Register a new Doctor or Patient account.
- `GET /api/v1/auth/me` - Retrieve authenticated user profile (Bearer token required).
- `POST /api/v1/auth/logout` - Log out and invalidate session.
- `GET /api/v1/doctor/dashboard` - Doctor portal dashboard (Doctor or Admin role required).
- `GET /api/v1/doctor/patients` - List all registered patients.
- `GET /api/v1/patient/dashboard` - Patient portal dashboard (Patient or Admin role required).
- `GET /health` & `GET /api/v1/health` - Service health checks.

## Test Credentials
- **Doctor**: `doctor@hospital.com` / `doctorpassword`
- **Patient**: `patient@hospital.com` / `patientpassword` (MRN: `MRN-10002`)
- **Default User**: `test@example.com` / `testpassword`
- **Admin**: `admin@example.com` / `adminpassword`

## Local Development Setup

1. **Virtual Environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r server/requirements.txt
   ```

3. **Run Server**:
   ```bash
   python -m uvicorn server.main:app --reload --host 0.0.0.0 --port 8000
   ```

4. **Run Tests**:
   ```bash
   pytest server/tests
   ```
