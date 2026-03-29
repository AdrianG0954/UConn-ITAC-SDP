import json
import os
import statistics
import time
from collections import defaultdict

import matplotlib.pyplot as plt
import pandas as pd
import pymupdf
from pydantic import BaseModel

# from backend.core.bill_parser import extract_pdf_text
from backend.config import MODEL
from backend.models.helpers import determine_bill_type
from backend.config import get_openai_client


def get_bill_accuracy(jsonFile, bill) -> dict:
    """
    Compares parsed bill data against ground truth JSON data to calculate accuracy.

    Args:
        jsonFile: Path to the ground truth JSON file.
        bill: The parsed bill data as a Pydantic BaseModel.

    Returns:
        A dictionary containing accuracy for each field and overall accuracy percentage.
    """

    def is_empty(val):
        return val == None or val == 0.0
    
    def object_to_dict(obj):
        """
        Converts any objects to a dict for proper comparison
        """
        if isinstance(obj, BaseModel):
            return obj.model_dump()
        return obj
    
    def recursive_traversal(billVal, sotVal, field):
        nonlocal totalAccuracy, billData_size, accuracy
        if is_empty(billVal) and is_empty(sotVal):
            totalAccuracy += 1
            accuracy[field] = 1.0
            return
        elif is_empty(billVal) or is_empty(sotVal):
            accuracy[field] = 0.0
            return

        if isinstance(object_to_dict(billVal), dict):
            billData_size += len(sotVal) - 1
            matched_sot_keys = set()
            accuracy.setdefault(field, {}) 

            for bKey, bVal in billVal.items():
                foundMatch = False
                
                for sKey, sVal in sotVal.items():
                    if (bKey == sKey or sKey in bKey or bKey in sKey):
                        foundMatch = True
                        matched_sot_keys.add(sKey)

                        if isinstance(bVal, dict) and isinstance(sVal, dict):
                            recursive_traversal(bVal, sVal, field)
                        elif bVal == sVal:
                            if bKey == sKey or sKey in bKey:
                                totalAccuracy += 1.0
                                accuracy[field][bKey] = 1.0
                            else:
                                totalAccuracy += 0.75
                                accuracy[field][bKey] = 0.75
                        else:
                            accuracy[field][bKey] = 0.0

                if not foundMatch:
                    accuracy[field][bKey] = 0.0

            unmatched_sot_keys = set(sotVal.keys()) - matched_sot_keys
            for unmatched_key in unmatched_sot_keys:
                accuracy[field][unmatched_key] = 0.0
        else:
            if billVal == sotVal:
                totalAccuracy += 1.0
                accuracy[field] = 1.0
            else:
                accuracy[field] = 0.0

    with open(jsonFile, 'r') as f:
        data = f.read()
    jsonData = json.loads(data)

    billData = object_to_dict(bill)
    totalAccuracy, billData_size = 0, 0

    accuracy = {}
    for field, sotVal in jsonData.items():
        billVal = billData.get(field)
        billData_size += 1
        recursive_traversal(billVal, sotVal, field)

    accuracy["total"] = (totalAccuracy / billData_size) * 100 if billData_size > 0 else 0
    return accuracy

def gather_truth(truthPath: str, includeTypes: list) -> defaultdict:
    '''
    Used to test locally. Gathers all PDFs based on the truth directory, and returns a dict of
    bill types to list of (pdf_name, pdf_path, truth_path, extracted_text).

    IMPORTANT:
        - I updated "extract_embedded_text" to "extract_pdf_text" in bill_parser.py to better reflect its purpose
        - This code will no longer work as we need to handle multiple bills in a single PDF
    
    Args:
        truthPath: path to directory containing ground truth data
        includeTypes: list of bill types to include (e.g., ["Electric", "Water ", "Gas"])
    
    Returns:
        groundTruth: {billType: [(pdf_name, pdf_path, truth_path, extracted_text), ...]}

    TODO: 
        - error handling for file reading issues
        - support for multiple bills in a single PDF
    '''
    groundTruth = defaultdict(list)
    for root, _, files in os.walk(truthPath):
        currTruth = currPdf = pdfName = finalText = ""

        # Skip if bill type is not included
        if not any(billType in root for billType in includeTypes):
            continue

        for name in files:
            if name.endswith(".pdf"):
                pdfName = name
                currPdf = os.path.join(root, name)
                # with pymupdf.open(currPdf) as doc:
                # TODO: update 
                # finalText = extract_pdf_text(doc=doc)
            elif name.endswith(".json"):
                currTruth = os.path.join(root, name)

        # Only add if we actually found a PDF in this directory
        if pdfName:
            billType = ""
            if "Electric" in root:
                billType = "Electric"
            elif "Water" in root:
                billType = "Water"  
            else:
                billType = "Gas"
            
            groundTruth[billType].append((pdfName, currPdf, currTruth, finalText))

    return groundTruth

async def measure_accuracy_parse_bill(text, bill_schema, template):
    """
    Sends request to OpenAI to parse bill depending on Bill type.

    Args:
        text: extracted text from bill
        bill_schema: BaseModel schema for bill type
        template: prompt template for bill type

    Returns:
        parsed bill data as per schema

    TODO: 
        - error handling for OpenAI request failures
    """
    start_time = time.time()
    result = await get_openai_client().responses.parse(
        model=MODEL,
        input=[
            {"role": "system", "content": template},
            {"role": "user", "content": text},
        ],
        text_format=bill_schema
    )
    total_time = time.time() - start_time

    if not result:
        raise ValueError("No response from OpenAI API")

    return (
        result.output_parsed,
        total_time,
        result.usage.input_tokens, # type: ignore
        result.usage.output_tokens, # type: ignore
    )

async def run_accuracy_experiment(groundTruth: defaultdict, number_of_runs: int = 5) -> tuple:
    """
    Runs parsing experiments on bills multiple times to gather accuracy data.

    Args:
        groundTruth: The ground truth data for the bills.
        number_of_runs: The number of times to run the parsing experiment.

    Returns:
        parsedBills: {billType: {pdfName: [parsed_bill_objects]}}
        latency: {billType: {pdfName: avg_latency_in_seconds}}
        tokens: {billType: {pdfName: [(input_tokens, output_tokens), ...]}}
    """
    parsedBills = defaultdict(lambda: defaultdict(list))
    latency = defaultdict(lambda: defaultdict(float))
    tokens = defaultdict(lambda: defaultdict(list))
    
    for billType, billInfo in groundTruth.items():
        for pdf_name, pdf_path, truth_path, text in billInfo:
            curr_latency = 0
            schema, template = determine_bill_type(billType)

            for run in range(number_of_runs):
                try:
                    parsedBill, totalTime, inputTokens, outputTokens = await measure_accuracy_parse_bill(text, schema, template)

                    curr_latency += totalTime
                    parsedBills[billType][pdf_name].append(parsedBill)
                    tokens[billType][pdf_name].append((inputTokens, outputTokens))

                except Exception as e:
                    print(f"Error parsing {billType} bill {pdf_name} (run {run + 1}): {e}")
                    
            # Calculate average latency for this PDF (only if we have successful runs)
            if len(parsedBills[billType][pdf_name]) > 0:
                successful_runs = len(parsedBills[billType][pdf_name])
                latency[billType][pdf_name] = curr_latency / successful_runs
            else:
                latency[billType][pdf_name] = 0.0

    return parsedBills, latency, tokens


def calculate_token_statistics(tokens: defaultdict) -> dict:
    """
    Calculate token statistics across all bills.

    Args:
        tokens: {billType: {pdfName: [(input_tokens, output_tokens), ...]}}

    Returns:
        A dictionary with max, avg, and total input/output tokens.
    """
    all_input_tokens = []
    all_output_tokens = []
    
    for billType, bills in tokens.items():
        for pdfName, token_list in bills.items():
            for input_tokens, output_tokens in token_list:
                all_input_tokens.append(input_tokens)
                all_output_tokens.append(output_tokens)
    
    return {
        'max_input': max(all_input_tokens) if all_input_tokens else 0,
        'max_output': max(all_output_tokens) if all_output_tokens else 0,
        'avg_input': statistics.mean(all_input_tokens) if all_input_tokens else 0,
        'avg_output': statistics.mean(all_output_tokens) if all_output_tokens else 0,
        'total_input': sum(all_input_tokens),
        'total_output': sum(all_output_tokens)
    }

def create_accuracy_plot(bill_type: str, pdfs: list, accuracy_data: list, std_dev_data: list) -> None:
    """
    Create an accuracy plot for a specific bill type.

    Args:
        bill_type: The type of bill (e.g., "Electric", "Water", "Gas").
        pdfs: List of PDF names.
        accuracy_data: List of accuracy percentages corresponding to each PDF.
        std_dev_data: List of standard deviation values corresponding to each PDF.

    Returns:
        None, simply shows the plot.
    """
    import matplotlib.pyplot as plt
    
    df = pd.DataFrame({
        'pdfs': pdfs,
        'accuracy': accuracy_data,
        'std_dev': std_dev_data
    })
    df = df.sort_values(by=['accuracy'], ascending=False)
    
    fig, ax = plt.subplots(figsize=(12, 6))
    bars = ax.bar(df['pdfs'], df['accuracy'], yerr=df['std_dev'], capsize=4)
    
    # Add value annotations
    for i, bar in enumerate(bars):
        height = bar.get_height()
        ax.annotate(f'{height:.1f}%\n(σ={df.iloc[i]["std_dev"]:.1f})',
                    (bar.get_x() + bar.get_width()/2, height),
                    ha='center', va='bottom', fontsize=8)
    
    ax.set_title(f'{bill_type} Bills - Accuracy Analysis')
    ax.set_ylabel('Accuracy (%)')
    ax.set_xlabel('PDF Files')
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.show()

def create_field_accuracy_plot(bill_type: str, field_accuracies: defaultdict):
    """Create field accuracy plot for a specific bill type."""
    import matplotlib.pyplot as plt
    
    field_df = pd.DataFrame({
        'fields': list(field_accuracies.keys()),
        'accuracy': [(sum(accs) / len(accs)) * 100 for accs in field_accuracies.values()]
    })
    field_df = field_df.sort_values(by=['accuracy'], ascending=False)
    
    _, ax = plt.subplots(figsize=(12, 6))
    bars = ax.bar(field_df['fields'], field_df['accuracy'])
    
    # Add value annotations
    for bar in bars:
        height = bar.get_height()
        ax.annotate(f'{height:.0f}%',
                    (bar.get_x() + bar.get_width() / 2, height),
                    ha='center', va='bottom', fontsize=8)
    
    ax.set_title(f'{bill_type} Bills - Field Accuracy Analysis')
    ax.set_ylabel('Accuracy (%)')
    ax.set_xlabel('Fields')
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.show()

def create_latency_plot(bill_type: str, pdfs: list, latency_data: list) -> None:
    """
    Create latency plot for a specific bill type.

    Args:
        bill_type: The type of bill (e.g., "Electric", "Water", "Gas").
        pdfs: List of PDF names.
        latency_data: List of average latency values corresponding to each PDF.

    Returns:
        None, simply shows the plot.
    """
    
    latency_df = pd.DataFrame({
        'pdfs': pdfs, 
        'avg_latency': latency_data
    })
    latency_df = latency_df.sort_values(by=['avg_latency'], ascending=False)
    
    fig, ax = plt.subplots(figsize=(12, 6))
    bars = ax.bar(latency_df['pdfs'], latency_df['avg_latency'])
    
    # Add value annotations
    for bar in bars:
        height = bar.get_height()
        ax.annotate(f'{height:.2f}s',
                    (bar.get_x() + bar.get_width()/2, height),
                    ha='center', va='bottom', fontsize=8)
    
    ax.set_title(f'{bill_type} Bills - Latency Analysis')
    ax.set_ylabel('Average Latency (seconds)')
    ax.set_xlabel('PDF Files')
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.show()

def graph_accuracy_by_bill_type(groundTruth: defaultdict, bills: defaultdict, latency: defaultdict, tokens: defaultdict) -> None:
    """
    Graphs the accuracy, field accuracies, and latency for each bill type separately
    based on the parsed bills and ground truth data.

    Args:
        groundTruth: The ground truth data for the bills.
        bills: The parsed bills data.
        latency: The latency data for each bill.
        tokens: The token usage data for each bill.

    Returns:
        None, calls all plot functions to display the graphs.
    """
    # Calculate overall token statistics
    token_stats = calculate_token_statistics(tokens)
    
    print("=== TOKEN STATISTICS ===")
    print(f"Max input tokens: {token_stats['max_input']:,}")
    print(f"Max output tokens: {token_stats['max_output']:,}")
    print(f"Average input tokens: {token_stats['avg_input']:.1f}")
    print(f"Average output tokens: {token_stats['avg_output']:.1f}")
    print(f"Total input tokens: {token_stats['total_input']:,}")
    print(f"Total output tokens: {token_stats['total_output']:,}")
    if token_stats['max_input'] > 0:
        print(f"# of documents before charged (input): {1_000_000 / token_stats['max_input']:.1f}")
    if token_stats['max_output'] > 0:
        print(f"# of documents before charged (output): {1_000_000 / token_stats['max_output']:.1f}")
    print()
    
    # Process each bill type separately
    for bill_type in groundTruth.keys():
        print(f"=== {bill_type.upper()} BILLS ===")
        
        pdfs = []
        accuracy_data = []
        std_dev_data = []
        latency_data = []
        field_accuracies = defaultdict(list)
        total_accuracy, size = 0, 0
        
        # Process bills for this type
        for pdfName, pdfPath, truthPath, _ in groundTruth[bill_type]:
            total_bill_accuracies = []
            total_fields = 0
            counted_fields = False
            
            if pdfName in bills[bill_type]:
                for parsedBill in bills[bill_type][pdfName]:
                    accuracy = get_bill_accuracy(truthPath, parsedBill)
                    total_bill_accuracies.append(accuracy["total"])
                    
                    # Collect field accuracies
                    for field, acc in accuracy.items():
                        if field != "total":
                            if isinstance(acc, dict):
                                # For nested fields, collect sub-field accuracies
                                for subfield, val in acc.items():
                                    if not counted_fields:
                                        total_fields += 1
                                    field_accuracies[f"{field}.{subfield}"].append(val)
                            else:
                                # For simple fields
                                if not counted_fields:
                                    total_fields += 1
                                field_accuracies[field].append(acc)
                    
                    counted_fields = True
                
                # Calculate statistics for this PDF
                if total_bill_accuracies:
                    mean_acc = statistics.mean(total_bill_accuracies)
                    std_dev = statistics.stdev(total_bill_accuracies) if len(total_bill_accuracies) > 1 else 0
                    
                    pdfs.append(f"{pdfName} ({total_fields - 1} fields)")
                    accuracy_data.append(mean_acc)
                    std_dev_data.append(std_dev)
                    latency_data.append(latency[bill_type][pdfName])
                    
                    total_accuracy += sum(total_bill_accuracies)
                    size += len(total_bill_accuracies)
        
        # Print summary for this bill type
        if size > 0:
            print(f"Average accuracy: {(total_accuracy / size):.2f}%")
            print(f"Number of documents: {len(pdfs)}")
            print(f"Total runs: {size}")
            
            # Create plots for this bill type
            create_accuracy_plot(bill_type, pdfs, accuracy_data, std_dev_data)
            create_field_accuracy_plot(bill_type, field_accuracies)
            create_latency_plot(bill_type, pdfs, latency_data)
        else:
            print(f"No data found for {bill_type} bills")
        
        print()


# Example usage:
if __name__ == "__main__":
    truth_path = "example/path/to/truth"
    includeTypes = ["Electric", "Water", "Gas"]
    ground_truth = gather_truth(truth_path, includeTypes)

    # parsed_bills, latency_data, token_data = run_accuracy_experiment(ground_truth, number_of_runs=5)
    
    # graph_accuracy_by_bill_type(ground_truth, parsed_bills, latency_data, token_data)