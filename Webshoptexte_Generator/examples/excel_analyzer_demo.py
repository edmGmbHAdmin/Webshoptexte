"""
Excel Analyzer Agent Demo
Demonstrates how to use the Excel Analyzer Agent for processing bearing data
"""

import asyncio
import sys
from pathlib import Path
import json
from datetime import datetime

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from src.agents.excel_analyzer import ExcelAnalyzerAgent


async def demo_single_file_processing():
    """Demonstrate processing a single Excel file"""
    print("=== Single File Processing Demo ===\n")
    
    # Configure the agent
    config = {
        'agent_id': 'excel_analyzer_demo',
        'name': 'Excel Analyzer Demo',
        'input_dir': 'data/input/excel',
        'output_dir': 'data/processed/excel_analyzer',
        'log_dir': 'data/logs/excel_analyzer'
    }
    
    # Initialize the agent
    agent = ExcelAnalyzerAgent(
        config['agent_id'],
        config['name'],
        config
    )
    
    # Mock the message bus for demo
    agent.send_message = asyncio.coroutine(lambda *args, **kwargs: None)
    
    # Process a file
    excel_file = Path("../Wälzlager Artikeltexte.xlsx")
    
    if not excel_file.exists():
        print(f"Error: Excel file not found at {excel_file}")
        print("Please ensure 'Wälzlager Artikeltexte.xlsx' is in the parent directory")
        return
    
    task = {
        'file_path': str(excel_file.absolute())
    }
    
    print(f"Processing file: {excel_file.name}")
    print("Please wait...\n")
    
    try:
        result = await agent.process_task(task)
        
        print(f"✓ Processing completed successfully!")
        print(f"  - Records processed: {result['record_count']}")
        print(f"  - Errors encountered: {result['error_count']}")
        print(f"  - Output saved to: {result['output_path']}")
        
        # Read and display sample output
        with open(result['output_path'], 'r', encoding='utf-8') as f:
            output_data = json.load(f)
        
        print("\n=== Sample Output Records ===")
        for i, record in enumerate(output_data['records'][:3]):
            print(f"\nRecord {i+1}:")
            print(f"  Article: {record['article_designation']}")
            print(f"  Manufacturer: {record['manufacturer']}")
            print(f"  Article Group: {record['article_group']}")
            print(f"  Confidence: {record['parsing_confidence']:.2f}")
            if record['parsing_notes']:
                print(f"  Notes: {record['parsing_notes']}")
        
        if output_data['errors']:
            print(f"\n=== Errors ({len(output_data['errors'])}) ===")
            for error in output_data['errors'][:3]:
                print(f"Row {error['row_number']}: {error['error_message']}")
        
    except Exception as e:
        print(f"✗ Error processing file: {str(e)}")


async def demo_batch_processing():
    """Demonstrate batch processing of multiple files"""
    print("\n\n=== Batch Processing Demo ===\n")
    
    # Configure the agent
    config = {
        'agent_id': 'excel_analyzer_batch_demo',
        'name': 'Excel Analyzer Batch Demo',
        'input_dir': 'data/input/excel',
        'output_dir': 'data/processed/excel_analyzer',
        'log_dir': 'data/logs/excel_analyzer'
    }
    
    # Initialize the agent
    agent = ExcelAnalyzerAgent(
        config['agent_id'],
        config['name'],
        config
    )
    
    # Mock the message bus
    agent.send_message = asyncio.coroutine(lambda *args, **kwargs: None)
    
    # For demo, we'll process the same file multiple times
    excel_file = Path("../Wälzlager Artikeltexte.xlsx")
    
    if not excel_file.exists():
        print("Skipping batch demo - Excel file not found")
        return
    
    # Simulate multiple files
    file_paths = [str(excel_file.absolute()) for _ in range(3)]
    
    print(f"Processing {len(file_paths)} files in batch mode")
    print("Please wait...\n")
    
    start_time = datetime.now()
    batch_result = await agent.process_batch(file_paths)
    processing_time = (datetime.now() - start_time).total_seconds()
    
    print(f"✓ Batch processing completed in {processing_time:.2f} seconds")
    print(f"  - Total files: {batch_result['total_files']}")
    print(f"  - Successful: {batch_result['successful']}")
    print(f"  - Failed: {batch_result['failed']}")
    print(f"  - Partial: {batch_result['partial']}")
    
    print("\n=== Batch Results ===")
    for i, result in enumerate(batch_result['results']):
        print(f"File {i+1}: {result['status']}")
        if result['status'] != 'failed':
            print(f"  Output: {Path(result['output']).name}")


async def demo_parsing_capabilities():
    """Demonstrate the parsing capabilities of the agent"""
    print("\n\n=== Parsing Capabilities Demo ===\n")
    
    # Create a minimal agent just for parsing demo
    config = {
        'agent_id': 'parsing_demo',
        'name': 'Parsing Demo',
        'input_dir': '.',
        'output_dir': '.',
        'log_dir': '.'
    }
    
    agent = ExcelAnalyzerAgent(
        config['agent_id'],
        config['name'],
        config
    )
    
    # Test various manufacturer and article group combinations
    test_cases = [
        "SKF Rillenkugellager, einreihig, abgedichtet",
        "FAG Pendelrollenlager mit zylindrischer Bohrung",
        "INA Nadellager für Pleuelstangen",
        "NSK Hochgenauigkeits-Schrägkugellager",
        "Speziallager ohne Herstellerangabe",
        "TIMKEN Kegelrollenlager in Zoll-Ausführung",
        ""  # Empty case
    ]
    
    print("Testing manufacturer and article group parsing:\n")
    
    for text in test_cases:
        if not text:
            print("Empty input:")
        else:
            print(f"Input: '{text}'")
        
        manufacturer, group, confidence = agent._parse_manufacturer_and_group(text)
        
        print(f"  → Manufacturer: '{manufacturer}' {'✓' if manufacturer else '✗'}")
        print(f"  → Article Group: '{group}' {'✓' if group else '✗'}")
        print(f"  → Confidence: {confidence:.2f}")
        print()


def print_summary():
    """Print summary of the Excel Analyzer Agent"""
    print("\n=== Excel Analyzer Agent Summary ===\n")
    
    print("Key Features:")
    print("• Processes Excel files with bearing/product data")
    print("• Automatically identifies manufacturers (SKF, FAG, INA, etc.)")
    print("• Extracts article groups (bearing types)")
    print("• Handles missing data gracefully")
    print("• Supports batch processing of multiple files")
    print("• Outputs standardized JSON format")
    print("• Integrates with message bus for workflow coordination")
    
    print("\nSupported Manufacturers:")
    manufacturers = ["SKF", "FAG", "INA", "NSK", "NTN", "TIMKEN", "KOYO", "NACHI"]
    print("  " + ", ".join(manufacturers))
    
    print("\nCommon Article Groups:")
    groups = [
        "Rillenkugellager", "Pendelrollenlager", "Zylinderrollenlager",
        "Kegelrollenlager", "Axiallager", "Nadellager"
    ]
    print("  " + ", ".join(groups))


async def main():
    """Run all demos"""
    print("Excel Analyzer Agent Demo")
    print("=" * 50)
    
    # Run demos
    await demo_single_file_processing()
    await demo_batch_processing()
    await demo_parsing_capabilities()
    
    # Print summary
    print_summary()
    
    print("\n✓ Demo completed successfully!")


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())