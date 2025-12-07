# Core Directory

## TODOs:
- Create a determine billtype function (prolly using regex)
- add a section detailing the expected flow and system design 
    - will include what I have already at the bottom (Subject to change)

## Purpose
Core backend logic for the utility bill parser. Handles PDF processing, bill boundary detection, text/image extraction, and orchestrates communication with external services (OpenAI, OCR).

## Files

### `bill_parser.py`
PDF processing pipeline. Opens PDFs, extracts text per page, uses regex to find account numbers and amounts due, detects where bills start/end, resizes images for API limits, and sends data to OpenAI for structured parsing. 

### `config.py`
Centralized configuration and client management. Lazy-loads OpenAI and OCR clients (initializes only when first called), manages environment variables, provides singleton instances to prevent multiple client initializations.

### `batch_test.py`
Batch processing utilities and testing helpers for concurrent bill parsing operations. (Currently benched due to OpenAI support issues)

### `filtering.py` 
Filters bills to include only those from the past 12 months, accommodating one or multiple PDFs per billing period.

## Architectural Decisions

### Bill Boundary Detection Strategy
**Problem:** PDFs can contain multiple bills together; How do we know where one ends and another begins?

**Solution:** Using the PDFs info to our advantage
1. **Primary check:** Amount due changed → definitely a new bill
2. **Tie-breaker:** If amounts match (very rare) but account number changed → means we have a new bill


## Overall Flow (Subject to change)

### System design choices:
- **we should be caching**
	- nested bills caching flow:
		1. user uploads a bill (with 3 nested pdfs)
		2. we extract the text for each page and come up with the splits
		3. we cache the pdfs final text doing something like: pdf1: \[text1, text2]
		4. we return to the user the hypothetical splits (just the page ranges)
## User Input

- User will create a “job/client” passing in the ClientID
- This will contain all bills pertaining to that client, but can contain different account numbers
- Can also contain pdfs that have multiple bills (will need to split)

**Example Input:** 
1. Single PDFs (any type)
2. Single PDFs containing multiple bills

We will have to split PDFs containing multiple bills and display to the user where we made the split to allow them to change if necessary

**Output:**
- Every bill and its detected bill type
	- will allow users to change bill types if incorrect
- For split bills we will show the title of the pdf and a drop down to show each nested bill and where we applied the split. Users can change the split if we got it wrong. (TBD on how)
- Output will just be in the order uploaded as we have not preformed any parsing yet.

## Parsing the bills & getting outputs:

**Input:**
- This pipeline will receive the list of bills grouped by bill type (TBD).
- We allow the user to choose from processing by means of batch, or regularly (using multithreading).
- When a "job" is submitted, we should display on the main table the name of the job (clientID), date submitted, status, action, and allow the user to cancel a job or retry upon failure. 
- Upon completion of a job (or any status updates), we should notify the user by email or text message (their decision).

**Output:**
- we receive the bills and their parsed inputs (grouped by account numbers and by dates?).
	- We should allow a user to click into any bill and be showed its result paired with the actual pdf. 
		- The fields should be editable
	- We should organize the output by account number and retrieve all bills that together represent a full 12-month period for each account
		- This does not necessarily mean there will be exactly 12 bills in a year. A company may choose to split a billing period (e.g., 01/01/2024–01/15/2024 and 01/15/2024–01/31/2024) or issue quarterly bills instead, depending on their billing policies
		
- We should also show (before clicking) whether we are confident in an output.
	- we can determine this by checking if all required fields add up to the ```total_current_charges```
- At the bottom of modal, we should display the summary statistics. 
	- This will contain the total aggregated data, as well as data grouped by account numbers.

## Uploading data to DB/AirTable

- When a user confirms the parsed output, we should do two things
	1. Upload the job data to our local DB (MongoDB? Cassandra?)
		- This can contain metadata or maybe go into a column for the specific date? 
		- **TBD**
	2. Upload the summary statistics to the AirTable
		- this should be easy as we already calculated the data at this point
		- the only challenging part will be how we organize this data in the AirTable (We need to see the schema)

