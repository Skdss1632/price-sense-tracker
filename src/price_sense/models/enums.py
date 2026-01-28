"""
Enumerations for Price Sense Tracker
Defines deal types and delay configurations
"""
from enum import Enum


class DealType(Enum):
    """Amazon deal types for filtering"""
    LIGHTNING = "Lightning_Deal"
    LIMITED_TIME = "Limited_Time_Deal"
    DEAL_OF_THE_DAY = "Deal_of_the_Day"
    UNKNOWN = "Unknown"
    TRENDING = "Trending_deal"
    ELECTRONICS = "Electronics_Deal"
    TODAY_DEALS = "Today_Deals"


class Delay(Enum):
    """Delay configurations in seconds for scraping operations"""
    QUICK = 2
    NORMAL = 5
    MODERATE = 10
    LONG = 20
    EXTENDED = 10
