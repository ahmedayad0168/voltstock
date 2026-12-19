from typing import Optional
from pydantic import BaseModel, Field


class ComponentCreate(BaseModel):
    """Validation rules for POST /components"""
    name: str = Field(..., min_length=2, max_length=100)
    category: str = Field(..., min_length=2, max_length=50)
    price: float = Field(..., ge=0)
    quantity: int = Field(..., ge=0)
    description: Optional[str] = Field(None, max_length=500)


class ComponentUpdate(BaseModel):
    """Validation rules for PUT /components/{id} (all fields optional)"""
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    category: Optional[str] = Field(None, min_length=2, max_length=50)
    price: Optional[float] = Field(None, ge=0)
    quantity: Optional[int] = Field(None, ge=0)
    description: Optional[str] = Field(None, max_length=500)


class RestockBody(BaseModel):
    """Validation rules for POST /components/{id}/restock"""
    quantity: int = Field(..., gt=0)