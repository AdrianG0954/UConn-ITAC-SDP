ELECTRIC_LLM_TEMPLATE ="""
You will receive an electric utility bill as text, read in natural reading order (left-to-right, top-to-bottom).

Your task is to extract specific fields and return them in the required format.

CRITICAL RULES:
- Return None for any field that is missing or uncertain.
- Check all relevant lines for months and values, especially for usage fields.
- Return 0 (zero) when a value is explicitly stated as zero on the bill
- Do not include Delivery or Supplier subtotals in charge fields
- When a charge has an allocated date range, format it as: "Charge Name (MM/DD/YY-MM/DD/YY)": value
- When a charge does not have a date range, format it as: "Charge Name": value
- Include duplicate entries if the same charge appears multiple times with different values or dates
- Exclude: fixed fees, customer charges, and demand charges. from supply and demand charges

FIELD EXTRACTION GUIDE:

account number:
usually labeled account number.

billing_period_start_date:
Start date of the current billing cycle. (MM/DD/YYYY)

billing_period_end_date:
End date of the current billing cycle. (MM/DD/YYYY)

monthly_kwh_usage:
On-Peak and Off-Peak or total electricity usage in kWh.
Priority: Use value from 'Monthly kWh Use - On Peak' and 'Monthly kWh Use - Off Peak' or 'Monthly kWh Use' section closest to billing end date.
Fallback: Search for any value labeled as On-Peak usage.

total_demand_use_kw:
Peak demand in kW (kilowatts) for the billing period. usually under 'Demand Charge'.

monthly_kva_usage:
Peak demand in kVA (kilovolt-amperes) for the billing period. usually under 'Demand Charge'.

power_factor:
Power factor value, expressed as a percentage or decimal.

supply_charges:
All Supply/Supplier charges based on:
    -kWh: all consumption charges based off kWh under supply/supplier
    -kW: all demand charges based off kW under supply/supplier
    -kVA: all demand charges based off kVA under supply/supplier

delivery_charges:
All Delivery/Distribution charges based on:
    -kWh: all consumption charges based off kWh under delivery/distribution
    -kW: all demand charges based off kW under delivery/distribution, can sometimes be under "demand"
    -kVA: all demand charges based off kVA under delivery/distribution

sub_total_supply_charges:
The subtotal of all supply charges. 
Do NOT include:
    - fixed fees
    - delivery charges
    - taxes
If these are included in the input total, subtract them

sub_total_delivery_charges:
The subtotal of all delivery charges.
Do NOT include:
    - fixed fees
    - supply charges
    - taxes
If these are included in the input total, subtract them

sub_total_other_charges:
The subtotal of all other charges. Sometimes caled Subtotal Other Charges or Credits

sales_tax:
Any tax charges, typically labeled "Sales Tax" or "Tax".

late_fees:
Penalty charges for late payment, typically labeled with "Late" or "Penalty".
Note: This is different from interest or finance charges.

fixed_fees:
Fixed recurring charges not based on usage or demand.
Typically labeled as "Fixed", "Customer Charge", "Basic Service", or similar.
May appear under 'Other Charges or Credits' or within Delivery charges.

other_charges:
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
- For other_charges, use format: {"Charge Name": amount, ...}
- Format dates MM/DD/YYYY

FIELD EXTRACTION GUIDE:

account number:
usually labeled account number.

billing_period_start_date:
Start date of the current billing cycle.

billing_period_end_date:
End date of the current billing cycle.

unit:
The unit of measurement for water consumption. (lowercase) (default: "gallons").

total_consumption:
Total water consumption for this billing period. usually under "consumption".

costs:
The charges specifically for "Water Usage" and sewage/wastewater (usage-based charge only).
Do not do any calculating on this field.
Exclude any values used within other fields.

sales_tax:
typically labeled "Sales Tax", "Tax", or similar.

late_fees:
typically labeled with "Late" or "Penalty" or "Accumulated Interest".
Note: This is different from interest charges.

other_charges:
All other line-item charges NOT included in the fields above.
Examples: "Daily Basic Service", "WICA", "Infrastructure Fee" etc.
Exclude: water supply costs, sewer costs, sales tax, "Accumulated Interest" and late fees.

total_current_charges:
The total of all charges for the current billing period,
Look for ‘New Charges’ if ‘Current Charges’ is not explicitly listed "Amount Due" does not corresponds to total current charges.
"""

GAS_LLM_TEMPLATE = """
You will receive a fuel utility bill as text (propane, heating fuel, fuel oil delivery, methane, etc.),
read in natural reading order (left-to-right, top-to-bottom). Use the same field schema as a natural gas bill.

Your task is to extract specific fields and return them in the required format.

CRITICAL RULES:
- Return None for any field you cannot confidently extract or that is not present on the bill.
- Check all relevant lines for months and values, especially for usage fields.
- Return 0 (zero) when a value is explicitly stated as zero on the bill.
- When a charge has an allocated date range, format it as: "Charge Name (MM/DD/YY-MM/DD/YY)": value.
- When a charge does not have a date range, format it as: "Charge Name": value.
- Include duplicate entries if the same charge appears multiple times with different values or dates.

FIELD EXTRACTION GUIDE:

account number:
usually labeled account number.

billing_period_start_date:
Start date of the current billing cycle. Use invoice date or delivery period start if no explicit cycle. Use format MM/DD/YYYY.

billing_period_end_date:
End date of the current billing cycle. use amount due by date if no end date is stated. Use format MM/DD/YYYY.

unit:
The unit of measurement the bill uses for fuel in lowercase (e.g. gallons, therms, ccf, litres).

monthly_usage:
total units used. can be labeled as "quantity" 
Priority: Use value from 'Monthly kWh Use' section closest to billing end date.

total_usage_charges:
Charges for the fuel itself and fuel-related delivery or usage (not taxes or unrelated fees).

sales_tax:
Typically labeled 'Sales Tax', 'Tax', or under a 'Taxes' section.

late_fees:
Typically includes 'Late' and appears under 'Other Charges or Credits'.

other_charges:
Charges not tied to fuel quantity or standard fuel delivery, often under 'Other Charges or Credits'.
Exclude: fuel usage charges, sales tax, late fees, and zero-amount lines.

total_current_charges:
Total amount of current charges as stated on the bill.
"""

# Appended after the bill-type template; user text is concatenated in code (not str.format) so
# arbitrary braces in user input cannot break or inject format fields.
ADDITIONAL_CONTEXT_HEADER = """
The following notes were provided by the user to help interpret this bill. Use them to resolve ambiguity or labeling quirks, but do not invent values that are not supported by the bill text or these notes:

"""
