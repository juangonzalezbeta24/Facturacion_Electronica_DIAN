from .base import BaseModel, Field
from typing import Optional, List
from datetime import date
from .parties import Address

class DeliveryLocation(BaseModel):
    id: Optional[str] = None
    description: Optional[str] = None
    address: Optional[Address] = None

class DeliveryParty(BaseModel):
    party_identification: Optional[dict] = None
    party_name: Optional[str] = None

class DeliveryTerms(BaseModel):
    id: Optional[str] = None
    special_terms: Optional[str] = None

class Shipment(BaseModel):
    id: Optional[str] = None
    handling_instructions: Optional[str] = None

class Delivery(BaseModel):
    actual_delivery_date: Optional[date] = None
    latest_delivery_date: Optional[date] = None
    delivery_location: Optional[DeliveryLocation] = None
    delivery_party: Optional[DeliveryParty] = None
    delivery_terms: Optional[DeliveryTerms] = None
    shipment: Optional[Shipment] = None
    quantity: Optional[float] = None
    tracking_id: Optional[str] = None