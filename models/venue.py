# models/venue.py
from pydantic import BaseModel

class Venue(BaseModel):
    """
    Represents a furniture product.
    """
    product_name: str
    image_urls: str
    brand_name: str
    designer_name: str
    dimensions: float
    furniture_type: str
    description: str
    product_url:str

