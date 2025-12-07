from abc import ABC, abstractmethod

"""
Code used to calculate rates needed for eventual AirTable Storage

VERY SUBJECT TO CHANGE lol

The rates (supply rate, consumption rate, demand rate) should be aggregated across the 24 bills. 
The totals (kWh consumed, peak kW), should be per-account and aggregated. 
"""

class UtilityAnalysis(ABC):
    @abstractmethod
    @staticmethod
    def total_kw(monthly_usage: list) -> float:
        pass

    @abstractmethod
    @staticmethod
    def total_kwh(delivery_charge: list) -> float:
        pass

    @abstractmethod
    @staticmethod
    def total_supply(supply_charges: list) -> float:
        pass

    @abstractmethod
    @staticmethod
    def supply(supply: list) -> float:
        pass


class ElectricityAnalysis(UtilityAnalysis):
    
    @staticmethod
    def total_kw_year(monthly_usage: list) -> float:
        total = 0; 
        for i in range(len(monthly_usage)):
            total += monthly_usage[i]
        return total
        
