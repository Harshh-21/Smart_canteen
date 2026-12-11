from datetime import date
import re
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MenuItemIn(ORMModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = "General"
    active: bool = True
    default_unit: str = "portion"
    cost_per_portion: float = Field(default=0, ge=0)


class MenuItemOut(MenuItemIn):
    id: int


class SalesIn(ORMModel):
    menu_item_id: int
    quantity_sold: float = Field(gt=0)
    record_date: date
    service_period: str | None = None
    source: str | None = None


class SalesOut(SalesIn):
    id: int


class ProductionIn(ORMModel):
    menu_item_id: int
    quantity_planned: float = Field(ge=0)
    quantity_prepared: float = Field(ge=0)
    record_date: date
    service_period: str | None = None


class ProductionOut(ProductionIn):
    id: int


class WasteIn(ORMModel):
    menu_item_id: int
    quantity_wasted: float = Field(gt=0)
    reason: str = Field(min_length=1, max_length=120)
    record_date: date
    unit: str = "portion"


class WasteOut(WasteIn):
    id: int


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=254)
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def normalize_full_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Full name is required")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Enter a valid email address")
        return value

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.fullmatch(r"[a-z0-9_.-]{3,32}", value):
            raise ValueError(
                "Username must be 3-32 characters using letters, numbers, '.', '_' or '-'"
            )
        return value

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class LoginIn(BaseModel):
    identifier: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)
    remember_me: bool = False
