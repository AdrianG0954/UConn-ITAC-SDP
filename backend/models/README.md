# Models Directory

## Purpose
Defines data structures and LLM prompt templates for utility bill parsing. Ensures consistent data extraction across different bill types (electricity, water, gas) and provides type-safe schemas for validated output.

## Files

### `schemas.py`
Pydantic models defining the structure of parsed bill data. Each bill type (electric, water, gas) has its own schema with nested models for complex fields like charges and usage breakdowns. All fields are Optional to handle missing/unparseable data gracefully.

### `prompts.py`
LLM prompt templates and instructions for each bill type. Contains detailed extraction rules, field priorities, and formatting requirements. Defines which GPT model to use (`MODEL` constant).
