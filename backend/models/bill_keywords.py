from enum import StrEnum

class UtilityType(StrEnum):
    ELECTRICITY = "electricity"
    WATER = 'water'
    GAS = 'gas'
    FUEL = "fuel"
    UNKNOWN = 'unknown'

# TODO: should we add an additional map for nomalizing keywords?
electricity_bill_keywords = {
    "kwh": 5, 
    "kw": 5, 
    "kva": 5,
    "kvar": 5,
    "kilowatt": 5,
    "kilowatt hour": 5,
    "peak demand": 4,
    "off peak": 4,
    "on peak": 4,
    "interim": 4,
    "tou": 5,
    "energy usage": 4,
    "energy charge": 4,
    "demand charge": 3,
    "electric": 2,
    "electricity": 2, 
}

water_bill_keywords = {
    "gallons": 5,
    "gals": 5,  
    "cubic feet": 5,
    "wastewater": 4,
    "sewage": 4,
    "hydrant": 3,
    "sewer": 3,
    "water": 2,
}

gas_bill_keywords = {
    "therms": 5,
    "therm": 5,
    "ccf": 5,
    "mmbtu": 5,
    "mcf": 5,
    "gas": 2,
}

fuel_bill_keywords = {
    "methane": 5,
    "fuel": 5,
    "propane": 5,
}
