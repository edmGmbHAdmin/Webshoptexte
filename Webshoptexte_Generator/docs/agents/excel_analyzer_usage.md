# Excel Analyzer Agent Usage Guide

## Overview

The Excel Analyzer Agent is a critical foundation component of the Webshoptexte Generator system. It processes Excel files containing product data and converts them into standardized JSON format that can be consumed by all downstream agents.

## Features

- **Excel File Processing**: Reads `.xlsx` and `.xls` files with product data
- **Intelligent Parsing**: Automatically identifies manufacturers and article groups
- **Batch Processing**: Handle multiple files efficiently
- **Error Recovery**: Continues processing even with malformed data
- **Standardized Output**: Produces consistent JSON format regardless of input variations
- **Message Bus Integration**: Publishes processing status and results

## Input Format

The Excel Analyzer expects files with the following column structure:

| Column | Name | Description | Processing |
|--------|------|-------------|------------|
| A | Art.Nr. | Internal EDM number | Read but not processed |
| B | Art.Bez.1 | Article designation | Primary product identifier |
| C | Art.Bez.2 | Manufacturer + Article group | Parsed into separate fields |

### Example Input Data

```
Art.Nr.    Art.Bez.1        Art.Bez.2
1065516    6203-2RSH        SKF Rillenkugellager, einreihig, abgedichtet
1065618    6206-2RS1        SKF Rillenkugellager, einreihig, abgedichtet
1098361    22314-E1-XL      FAG Pendelrollenlager mit zylindrischer Bohrung
```

## Output Format

The agent produces JSON files with the following structure:

```json
{
  "metadata": {
    "source_file": "path/to/input.xlsx",
    "processing_timestamp": "2025-01-28T10:30:00Z",
    "total_records": 100,
    "agent_version": "1.0.0"
  },
  "records": [
    {
      "record_id": "550e8400-e29b-41d4-a716-446655440000",
      "row_number": 2,
      "article_designation": "6203-2RSH",
      "manufacturer": "SKF",
      "article_group": "Rillenkugellager",
      "parsing_confidence": 0.95,
      "parsing_notes": ""
    }
  ],
  "errors": [
    {
      "row_number": 5,
      "error_type": "ParsingError",
      "error_message": "Could not identify manufacturer",
      "raw_data": {...}
    }
  ]
}
```

## Usage

### Single File Processing

```python
from src.agents.excel_analyzer import ExcelAnalyzerAgent

# Initialize agent
config = {
    'agent_id': 'excel_analyzer_01',
    'name': 'Excel Analyzer',
    'input_dir': 'data/input/excel',
    'output_dir': 'data/processed/excel_analyzer',
    'log_dir': 'data/logs/excel_analyzer'
}

agent = ExcelAnalyzerAgent(
    config['agent_id'],
    config['name'],
    config
)

# Process a single file
task = {
    'file_path': 'data/input/excel/bearings.xlsx'
}

result = await agent.process_task(task)
print(f"Processed {result['record_count']} records")
print(f"Output saved to: {result['output_path']}")
```

### Batch Processing

```python
# Process multiple files
file_paths = [
    'data/input/excel/bearings_skf.xlsx',
    'data/input/excel/bearings_fag.xlsx',
    'data/input/excel/bearings_nsk.xlsx'
]

batch_result = await agent.process_batch(file_paths)
print(f"Processed {batch_result['successful']} files successfully")
print(f"Failed files: {batch_result['failed']}")
```

## Configuration

The agent can be configured through the `agents_config.yaml` file:

```yaml
excel_analyzer:
  name: "Excel Analyzer"
  class: "ExcelAnalyzerAgent"
  module: "src.agents.excel_analyzer"
  settings:
    # File handling
    supported_formats: ["xlsx", "xls"]
    input_dir: "data/input/excel"
    output_dir: "data/processed/excel_analyzer"
    
    # Batch processing
    batch_config:
      max_files_per_batch: 100
      max_rows_per_file: 50000
      parallel_processing: true
      max_parallel_files: 5
    
    # Parsing configuration
    known_manufacturers: ["SKF", "FAG", "INA", "NSK", "NTN"]
    confidence_threshold: 0.8
    
    # Error handling
    continue_on_row_error: true
    max_error_percentage: 20
```

## Manufacturer Parsing

The agent recognizes the following manufacturers by default:
- SKF
- FAG
- INA
- NSK
- NTN
- TIMKEN
- KOYO
- NACHI

Additional manufacturers can be added in the configuration.

## Article Group Identification

Common article groups automatically identified:
- Rillenkugellager (Deep groove ball bearings)
- Pendelrollenlager (Spherical roller bearings)
- Zylinderrollenlager (Cylindrical roller bearings)
- Kegelrollenlager (Tapered roller bearings)
- Pendelkugellager (Self-aligning ball bearings)
- Axiallager (Thrust bearings)
- Nadellager (Needle bearings)
- Gelenklager (Spherical plain bearings)

## Error Handling

The agent handles various error scenarios:

1. **Missing Data**: Rows with empty article designations are skipped
2. **Parsing Failures**: Records with unparseable manufacturer/group data are flagged with low confidence
3. **File Errors**: Corrupted files are reported via the message bus
4. **Batch Failures**: Individual file failures don't stop batch processing

### Parsing Confidence Scores

- **1.0**: Perfect match for both manufacturer and article group
- **0.8-0.9**: Strong match for manufacturer and article group
- **0.5-0.7**: Partial match (either manufacturer or group identified)
- **< 0.5**: Low confidence, manual review recommended

## Output Location

Processed files are saved in a date-based directory structure:

```
data/processed/excel_analyzer/
  2025-01-28/
    20250128_103000_bearings_analyzed.json
    20250128_103100_bearings_skf_analyzed.json
  2025-01-29/
    20250129_093000_bearings_fag_analyzed.json
```

## Integration with Other Agents

The Excel Analyzer publishes messages to the message bus upon:

- **Processing completion**: Notifies downstream agents that data is ready
- **Processing errors**: Alerts the Project Manager about failures
- **Batch progress**: Updates on multi-file processing status

### Message Format

```json
{
  "event_type": "excel_processing_complete",
  "agent": "excel_analyzer",
  "timestamp": "2025-01-28T10:30:00Z",
  "payload": {
    "file_path": "data/input/excel/bearings.xlsx",
    "record_count": 100,
    "status": "success",
    "output_location": "data/processed/excel_analyzer/2025-01-28/20250128_103000_bearings_analyzed.json"
  }
}
```

## Performance Considerations

- **Memory Usage**: Optimized for files up to 50,000 rows
- **Processing Speed**: ~1000 rows per second
- **Batch Processing**: Up to 5 files processed in parallel
- **File Size Limit**: 100MB per Excel file

## Troubleshooting

### Common Issues

1. **"Invalid column structure" error**
   - Ensure Excel file has columns: Art.Nr., Art.Bez.1, Art.Bez.2
   - Check for hidden columns or merged cells

2. **Low parsing confidence**
   - Review manufacturer names in configuration
   - Check for typos in manufacturer/article group text

3. **Memory errors with large files**
   - Reduce `max_rows_per_file` in configuration
   - Process files in smaller batches

### Logging

Detailed logs are available in:
```
data/logs/excel_analyzer/
  2025-01-28_excel_analyzer.log
```

Log levels:
- **INFO**: Normal processing events
- **WARNING**: Parsing issues, skipped rows
- **ERROR**: File processing failures

## Best Practices

1. **Data Preparation**
   - Ensure consistent column naming
   - Remove empty rows before processing
   - Use standard manufacturer names

2. **Batch Processing**
   - Group similar files together
   - Monitor memory usage for large batches
   - Set appropriate timeout values

3. **Error Recovery**
   - Review error reports regularly
   - Maintain parsing confidence threshold
   - Update manufacturer patterns as needed

## API Reference

### Core Methods

#### `process_task(task: Dict[str, Any]) -> Dict[str, Any]`
Process a single Excel file.

**Parameters:**
- `task`: Dictionary with `file_path` key

**Returns:**
- Dictionary with processing results

#### `process_batch(file_paths: List[str]) -> Dict[str, Any]`
Process multiple Excel files.

**Parameters:**
- `file_paths`: List of file paths to process

**Returns:**
- Dictionary with batch processing results

### Events

The agent publishes the following events:

| Event | Description | Payload |
|-------|-------------|---------|
| `excel_processing_complete` | File processed successfully | file_path, record_count, output_location |
| `excel_processing_error` | Processing failed | file_path, error_message |
| `batch_progress` | Batch processing update | current_file, total_files |

## Version History

- **1.0.0** (2025-01-28): Initial release
  - Core Excel processing functionality
  - Manufacturer and article group parsing
  - Batch processing support
  - Message bus integration