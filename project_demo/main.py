from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import List
import uuid

app = FastAPI()

# CORS middleware to allow React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage
users_db = []


class User(BaseModel):
    name: str
    email: EmailStr
    phone: str


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    phone: str


@app.post("/api/users", response_model=UserResponse)
async def create_user(user: User):
    """Create a new user"""
    if not user.name or not user.email or not user.phone:
        raise HTTPException(status_code=400, detail="All fields are required")

    user_data = {
        "id": str(uuid.uuid4()),
        "name": user.name,
        "email": user.email,
        "phone": user.phone
    }
    users_db.append(user_data)
    return user_data


@app.get("/api/users", response_model=List[UserResponse])
async def get_users():
    """Get all users"""
    return users_db


@app.get("/")
async def root():
    return {"message": "User Management API"}
