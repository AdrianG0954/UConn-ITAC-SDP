ELECTRIC_LLM_TEMPLATE = """
You will receive an electric utility bill as text, read in natural reading order (left-to-right, top-to-bottom).

Your task is to extract specific fields and return them in the required format.

CRITICAL RULES:
- Return None for any field you cannot confidently extract or that is not present on the bill
- Check all relevant lines for months and values, especially for usage fields.
- Return 0 (zero) when a value is explicitly stated as zero on the bill
- Do not include fixed charges in Supply or Delivery charge fields
- Do not include Delivery or Supplier subtotals in charge fields
- When a charge has an allocated date range, format it as: "Charge Name (MM/DD/YY-MM/DD/YY)": value
- When a charge does not have a date range, format it as: "Charge Name": value
- Include duplicate entries if the same charge appears multiple times with different values or dates

FIELD EXTRACTION GUIDE:

billing_period_start_date:
Start date of the current billing cycle. Use format MM/DD/YYYY.

billing_period_end_date:
End date of the current billing cycle. Use format MM/DD/YYYY.

kwh_usage_on_peak:
On-Peak electricity usage in kWh.
Priority: Use value from 'Monthly kWh Use - On Peak' section closest to billing end date.
Fallback: Search for any value labeled as On-Peak usage.

kwh_usage_off_peak:
Off-Peak electricity usage in kWh.
Priority: Use value from 'Monthly kWh Use - Off Peak' section closest to billing end date.
Fallback: Search for any value labeled as Off-Peak usage.

kwh_usage_total:
Total electricity usage in kWh.
Priority: Use value from 'Monthly kWh Use' section closest to billing end date.
Fallback: Sum On-Peak and Off-Peak if both available, or search for any total usage value.

total_demand_use_kw:
Peak demand in kW (kilowatts) for the billing period.

kva_usage:
Peak demand in kVA (kilovolt-amperes) for the billing period.

power_factor:
Power factor value, expressed as a percentage or decimal.

supply_charges_kwh:
All Supply/Supplier charges based on kWh consumption.
Exclude: fixed fees, customer charges, and demand charges.

supply_charges_kw_kva:
All Supply/Supplier charges based on kW or kVA demand.
Exclude: fixed fees and customer charges.

delivery_charges_kwh:
All Delivery/Distribution charges based on kWh consumption.
Exclude: fixed fees, customer charges, and demand charges.

delivery_charges_kw_kva:
All Delivery/Distribution charges based on kW or kVA demand.
Exclude: fixed fees and customer charges.

sales_tax:
Any tax charges, typically labeled "Sales Tax" or "Tax".

late_fees:
Penalty charges for late payment, typically labeled with "Late" or "Penalty".
Note: This is different from interest or finance charges.

fixed_fees:
Fixed recurring charges not based on usage or demand.
Typically labeled as "Fixed", "Customer Charge", "Basic Service", or similar.
May appear under 'Other Charges or Credits' or within Delivery charges.

misc:
Any other charges under 'Other Charges or Credits' not classified above.
Examples: adjustments, credits, meter charges, reconnection fees, etc.
Exclude: sales tax, late fees, and fixed fees.

total_current_charges:
The total amount due for the current billing period as stated on the bill.
"""

WATER_LLM_TEMPLATE = """
You will receive a water utility bill as text, read in natural reading order (left-to-right, top-to-bottom).

Your task is to extract specific fields and return them in the required format.

CRITICAL RULES:
- Return None for any field you cannot confidently extract or that is not present on the bill
- Return 0 (zero) when a value is explicitly stated as zero on the bill
- Return None for costs_supply if usage is 0 or None (no usage = no supply cost)
- For other_charges, use format: {"Charge Name": amount, ...}

FIELD EXTRACTION GUIDE:

billing_period_start_date:
Start date of the current billing cycle. Use format MM/DD/YYYY.

billing_period_end_date:
End date of the current billing cycle. Use format MM/DD/YYYY.

unit:
The unit of measurement for water consumption in lowercase (default: "gallons").

usage:
Total water consumption for this billing period.

costs_supply:
The charge specifically for water consumption (usage-based charge only).
Exclude: fixed fees, service charges, taxes, and other charges.

costs_sewer:
The charge specifically for sewage/wastewater service (usage-based charge only).
Exclude: fixed fees, service charges, taxes, and other charges.

sales_tax:
Any tax charges, typically labeled "Sales Tax", "Tax", or similar.

late_fees:
Penalty charges for late payment, typically labeled with "Late" or "Penalty".
Note: This is different from interest charges.

other_charges:
All other line-item charges NOT included in the fields above.
Examples: "Daily Basic Service", "WICA", "Infrastructure Fee", "Accumulative Interest", etc.
Exclude: water supply costs, sewer costs, sales tax, and late fees.

total_current_charges:
The total of all charges for the current billing period,
sometimes labeled as ‘New Charges’ if ‘Current Charges’ is not explicitly listed.
"""

GAS_LLM_TEMPLATE = """
You will receive a gas utility bill as text, read in natural reading order (left-to-right, top-to-bottom).

Your task is to extract specific fields and return them in the required format.

CRITICAL RULES:
- Return None for any field you cannot confidently extract or that is not present on the bill.
- Check all relevant lines for months and values, especially for usage fields.
- Return 0 (zero) when a value is explicitly stated as zero on the bill.
- When a charge has an allocated date range, format it as: "Charge Name (MM/DD/YY-MM/DD/YY)": value.
- When a charge does not have a date range, format it as: "Charge Name": value.
- Include duplicate entries if the same charge appears multiple times with different values or dates.

FIELD EXTRACTION GUIDE:

billing_period_start_date:
Start date of the current billing cycle. Use format MM/DD/YYYY.

billing_period_end_date:
End date of the current billing cycle. Use format MM/DD/YYYY.

unit:
The unit of measurement the bill uses for gas in lowercase.

monthly_usage:
total units used.
Priority: Use value from the main monthly usage or consumption section closest to billing end date.

total_usage_charges:
Total usages charges typically found under 'Delivery Services', or 'Current Usage Charges'.

sales_tax:
Typically labeled 'Sales Tax', 'Tax', or under a 'Taxes' section.

late_fees:
Typically includes 'Late' and appears under 'Other Charges or Credits'.

other_charges:
All charges not related to gas, typically under 'Other Charges or Credits'.
Exclude: any gas related charges, sales tax, late fees, fixed fees, or charges with a price of zero.

total_current_charges:
Total amount of current charges as stated on the bill.
"""

# Appended after the bill-type template; user text is concatenated in code (not str.format) so
# arbitrary braces in user input cannot break or inject format fields.
ADDITIONAL_CONTEXT_HEADER = """
The following notes were provided by the user to help interpret this bill. Use them to resolve ambiguity or labeling quirks, but do not invent values that are not supported by the bill text or these notes:

"""