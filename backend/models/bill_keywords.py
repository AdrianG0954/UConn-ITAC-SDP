from enum import StrEnum

class UtilityType(StrEnum):
    ELECTRICITY = "electricity"
    WATER = 'water'
    GAS = 'gas'
    FUEL = "fuel"
    UNKNOWN = 'unknown'

# Normalization dictionaries - maps variations to canonical form (per utility type)
electricity_normalization = {
    "electricity": "electricity",
    "electric": "electricity",

    "kwh": "kilowatt hour",
    "kilowatt hour": "kilowatt hour",

    "kw": "kilowatt",
    "kilowatt": "kilowatt",

    "kva": "kilovolt ampere",
    "kilovolt ampere": "kilovolt ampere",

    "kvar": "kilovolt reactive",
    "kilovolt reactive": "kilovolt reactive",

    "tou": "time of use",
    "time of use": "time of use",

    "off-peak": "off peak",
    "off peak": "off peak",
    "on-peak": "on peak",
    "on peak": "on peak",

    "peak demand": "peak demand",
    "peak-demand": "peak demand",

    "interim": "interim",

    "energy usage": "energy usage",
    "energy use": "energy usage",

    "energy charge": "energy charge"

}

water_normalization = {
    "water usage": "water usage",
    "water use": "water usage",

    "cubic feet": "cubic feet",

    "wastewater": "wastewater",
    "waste water": "wastewater",

    "sewage": "sewage",
    "hydrant": "hydrant",
    "sewer": "sewer",
    "water": "water",
}


gas_normalization = {
    "methane": "methane",
    "natural gas": "natural gas",
    "therms": "therms",
    "therm": "therms",

    "ccf": "centum cubic feet",
    "centum cubic feet": "centum cubic feet",

    "mmbtu": "one million british thermal units",
    "one million british thermal units": "one million british thermal units",
    "btu": "one million british thermal units",

    "mcf": "thousand cubic feet",
    "thousand cubic feet": "thousand cubic feet",

    "gas": "gas",

    "gas supply": "gas supply",
    "gas supplier": "gas supply",

    "gca": "gas cost adjustment",
    "gas cost adjustment": "gas cost adjustment"
}

fuel_normalization = {
    "fuel": "fuel",

    "propane": "propane",
    "liquid propane": "propane",

    "lpg": "liquefied petroleum gas",
    "liquefied petroleum gas": "liquefied petroleum gas",

    "gasoline": "gasoline",
}

electricity_bill_keywords = {
    "kilowatt hour": 5, 
    "kilowatt": 5, 
    "kilovolt ampere": 5,
    "kilovolt reactive": 5,
    "peak demand": 4,
    "off peak": 4,
    "on peak": 4,
    "interim": 4,
    "time of use": 5,
    "energy usage": 4,
    "energy charge": 4,
    "electricity": 2, 
}

water_bill_keywords = {
    "cubic feet": 5,
    "water usage": 5,
    "wastewater": 4,
    "sewage": 4,
    "hydrant": 3,
    "sewer": 3,
    "water": 2,
}

gas_bill_keywords = {
    "methane": 5,
    "therms": 5,
    "gas usage": 5,
    "natural gas": 5,
    "centum cubic feet": 5,
    "one million british thermal units": 5,
    "thousand cubic feet": 5,
    "gas supply": 4,
    "gas cost adjustment": 3,
    "gas": 2,
}

fuel_bill_keywords = {
    "liquefied petroleum gas": 5,
    "fuel": 5,
    "gasoline": 4,
    "propane": 5,
}
