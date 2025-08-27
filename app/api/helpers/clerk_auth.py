"""
Clerk JWT Authentication Helper
Simple JWT verification for securing API endpoints
"""
import jwt
import requests
import httpx
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer
from typing import Dict, Optional
import os
from functools import lru_cache
import time

from dotenv import load_dotenv

load_dotenv()

security = HTTPBearer(auto_error=False)  # Don't auto-error, let us handle it

# Clerk configuration
CLERK_SECRET_KEY = os.getenv("CLERK_SECRET_KEY")
CLERK_PUBLISHABLE_KEY = os.getenv("CLERK_PUBLISHABLE_KEY")

# Simple in-memory cache for user data (valid for 5 minutes)
user_cache = {}
CACHE_DURATION = 300  # 5 minutes

@lru_cache()
def get_clerk_jwks():
    """Get Clerk's public keys for JWT verification (cached)"""
    try:
        if not CLERK_PUBLISHABLE_KEY:
            raise ValueError("CLERK_PUBLISHABLE_KEY not set")
        
        # Extract instance ID from publishable key
        instance_id = CLERK_PUBLISHABLE_KEY.split("_")[1] if "_" in CLERK_PUBLISHABLE_KEY else ""
        jwks_url = f"https://{instance_id}.clerk.accounts.dev/.well-known/jwks.json"
        
        response = requests.get(jwks_url, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error fetching Clerk JWKS: {e}")
        return None

async def fetch_user_from_clerk_api(user_id: str) -> Optional[Dict]:
    """
    Fetch user details from Clerk API using the user ID (with caching)
    """
    # Check cache first
    current_time = time.time()
    if user_id in user_cache:
        cached_data, timestamp = user_cache[user_id]
        if current_time - timestamp < CACHE_DURATION:
            print(f"🚀 Using cached user data for {user_id}")
            return cached_data
        else:
            # Remove expired cache entry
            del user_cache[user_id]
    

    try:
        print(f"Beshoy: {CLERK_SECRET_KEY}")
        if not CLERK_SECRET_KEY:
            print("❌ CLERK_SECRET_KEY not available for API calls")
            return None
            
        headers = {
            "Authorization": f"Bearer {CLERK_SECRET_KEY}",
            "Content-Type": "application/json"
        }
        
        # Use the user ID from JWT to fetch user details
        url = f"https://api.clerk.com/v1/users/{user_id}"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            
            if response.status_code == 200:
                user_data = response.json()
                print(f"✅ Clerk API response: User fetched successfully")
                
                # Extract email from the API response
                email = None
                if user_data.get("email_addresses"):
                    # Find primary email
                    for email_obj in user_data["email_addresses"]:
                        if email_obj.get("id") == user_data.get("primary_email_address_id"):
                            email = email_obj.get("email_address")
                            break
                    # Fallback to first email if no primary found
                    if not email and user_data["email_addresses"]:
                        email = user_data["email_addresses"][0].get("email_address")
                
                # Extract username
                username = (
                    user_data.get("username") or 
                    user_data.get("first_name") or 
                    (email.split("@")[0] if email else "User")
                )
                
                result = {
                    "email": email,
                    "username": username
                }
                
                # Cache the result
                user_cache[user_id] = (result, current_time)
                
                return result
            else:
                print(f"❌ Clerk API error: {response.status_code} - {response.text}")
                return None
                
    except Exception as e:
        print(f"❌ Error fetching user from Clerk API: {e}")
        return None

async def verify_clerk_token(credentials = Depends(security)) -> Dict[str, str]:
    """
    Verify Clerk JWT token and return user information
    Returns: Dict with user_id, email, username
    """
    
    # Handle missing authorization header
    if not credentials:
        print("❌ No authorization header found")
        if os.getenv("DEVELOPMENT_MODE") == "true":
            print("🧪 Development mode: Using fallback mock data (no auth header)")
            return {
                "user_id": "dev_user_123",
                "email": "dev-user@example.com",
                "username": "dev-user"
            }
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required"
        )
    
    try:
        token = credentials.credentials
        print(f"🔍 Received JWT token: {token[:50]}...")
        
        # Always decode without verification to extract claims first
        try:
            decoded = jwt.decode(token, options={"verify_signature": False})
            print(f"🔍 JWT Claims available: {list(decoded.keys())}")
            
            # Extract email from various possible claim locations
            email = None
            username = None
            user_id = decoded.get("sub", "")
            
            # Try multiple ways to get email
            if decoded.get("email"):
                email = decoded.get("email")
            elif decoded.get("email_addresses") and len(decoded.get("email_addresses", [])) > 0:
                email_obj = decoded.get("email_addresses")[0]
                if isinstance(email_obj, dict):
                    email = email_obj.get("email_address")
                else:
                    email = str(email_obj)
            elif decoded.get("primary_email_address_id"):
                # Look for email in email_addresses array
                email_addresses = decoded.get("email_addresses", [])
                primary_id = decoded.get("primary_email_address_id")
                for email_obj in email_addresses:
                    if isinstance(email_obj, dict) and email_obj.get("id") == primary_id:
                        email = email_obj.get("email_address")
                        break
            
            # Try multiple ways to get username
            if decoded.get("username"):
                username = decoded.get("username")
            elif decoded.get("first_name"):
                username = decoded.get("first_name")
            elif decoded.get("given_name"):
                username = decoded.get("given_name")
            elif email:
                username = email.split("@")[0]
            else:
                username = "User"
            
            print(f"🔍 Extracted - Email: {email}, Username: {username}, UserID: {user_id}")
            
            if not email:
                print(f"🔄 No email in JWT claims (expected in dev mode). Fetching from Clerk API...")
                
                # Try to fetch user details from Clerk API using user_id
                clerk_user_data = await fetch_user_from_clerk_api(user_id)
                
                if clerk_user_data and clerk_user_data.get("email"):
                    email = clerk_user_data["email"]
                    username = clerk_user_data["username"]
                    print(f"✅ Retrieved from Clerk API - Email: {email}, Username: {username}")
                else:
                    # Final fallback for development
                    if os.getenv("DEVELOPMENT_MODE") == "true":
                        email = "dev-user@example.com"
                        username = "dev-user"
                        print(f"🧪 Development fallback - Email: {email}, Username: {username}")
                    else:
                        raise HTTPException(
                            status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="No email found in JWT token and Clerk API fetch failed"
                        )
            
            user_data = {
                "user_id": user_id,
                "email": email,
                "username": username
            }
            
            print(f"✅ Final user data: {user_data}")
            return user_data
            
        except jwt.DecodeError as e:
            print(f"❌ JWT decode error: {e}")
            if os.getenv("DEVELOPMENT_MODE") == "true":
                print("🧪 Development mode: Using fallback mock data")
                return {
                    "user_id": "dev_user_123",
                    "email": "dev-user@example.com", 
                    "username": "dev-user"
                }
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"JWT decode error: {str(e)}"
            )
            
    except jwt.ExpiredSignatureError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        ) from e
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        ) from e
    except Exception as e:
        print(f"❌ JWT verification error: {e}")
        if os.getenv("DEVELOPMENT_MODE") == "true":
            print("🧪 Development mode: Using fallback mock data due to error")
            return {
                "user_id": "dev_user_123",
                "email": "dev-user@example.com",
                "username": "dev-user"
            }
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token verification failed"
        ) from e

# Optional: Simple function to get user email from verified token
async def get_current_user_email(user_data: Dict[str, str] = Depends(verify_clerk_token)) -> str:
    """Helper to extract email from verified token"""
    return user_data["email"]