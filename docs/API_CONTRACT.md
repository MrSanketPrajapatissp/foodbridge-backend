# FoodBridge API Contract

## Authentication
### Register User & Organization
**POST** `/api/auth/register/`  
**Auth:** None  
**Request:**
```json
{
  "username": "ngo_user",
  "email": "ngo@example.com",
  "password": "securepassword",
  "phone": "+1234567890",
  "user_type": "NGO",
  "org_name": "Helping Hands",
  "org_type": "NGO",
  "address": "123 Charity Lane",
  "latitude": 12.9716,
  "longitude": 77.5946
}
```
**Response (201):**
Tokens and User/Org details.

### Login
**POST** `/api/auth/login/`  
**Auth:** None  
**Request:** `{"username": "...", "password": "..."}`  
**Response (200):** `{"refresh": "...", "access": "...", "user_type": "NGO"}`

## Donations
### Create Donation
**POST** `/api/donations/`  
**Auth:** Bearer Token (Donor Only)  
**Request:** Details of donation including `latitude`, `longitude`, `pickup_window_start`, `pickup_window_end`.  
**Response (201):** Donation JSON.

### Claim Donation
**POST** `/api/donations/{id}/claim/`  
**Auth:** Bearer Token (Verified NGO)  
**Response (201):** Creates Claim in HOLD status.

### Confirm Claim
**POST** `/api/donations/{id}/confirm/`  
**Auth:** Bearer Token (NGO Owner)  
**Response (200):** status confirmed. Sent OTP.

## Verification
### Verify OTP
**POST** `/api/verifications/otp/verify/`  
**Auth:** Bearer Token (Verified NGO)  
**Request:** `{"donation_id": 1, "otp": "123456"}`  
**Response (200):** success, state changes to PICKED_UP.

## SSE Realtime
**GET** `/api/donations/{id}/stream/?token={access_token}`  
Stream content type: `text/event-stream`. Returns status updates.
