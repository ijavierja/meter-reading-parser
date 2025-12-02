# Meter Reading Parser

A Python script to parse NEM12 Data files into SQL Insert statements.

## Features

- Reads and processes .csv or .txt NEM12 data files containing meter reading data.
- Validates data for consistency and format.
- Outputs SQL INSERT statements to insert into database's `meter_readings` table.

## Prerequisites

- Python 3.8 or later.
- No third-party dependencies (uses only Python's standard library).

## Usage

- Add the .csv or .txt NEM12 input data files into the _data_ folder
- Run `python meter_reading_parser.py`
- Output SQL files written to _outputSQLs_ folder
  - If running script more than once, make sure to move the output files as they may get overwritten. Also ensure the _data_ folder only contains the input files of interest.
  - Alternatively, the input folder and output folder can be updated in the script at the bottom of the `meter_reading_parser.py` file.

## Input

- The expected input follows the [NEM12](https://aemo.com.au/-/media/files/electricity/nem/retail_and_metering/market_settlement_and_transfer_solutions/2022/mdff-specification-nem12-nem13-v25.pdf?la=en) data file format.
- The script focuses on validation for only the relvant data. Namely:
  - `200 record`
    - 2nd value: NMI e.g. NEM1201009
    - 9th value: interval length in minutes
  - `300 record`
    - 2nd value: interval date
    - 3rd to 50th: consumption value
      - number of values depends on the interval length
- Validation
  - NMI: numbers and uppercase alphabets only, 10 characters
  - interval length: 5, 15, or 30
  - interval date: YYYYMMDD
  - consumption value: each record needs `1440/ interval length` number of values, no negative values, value may contain decimals, exponential values not allowed
  - ensure hierarchy of 200 and 300 records are correct
    - 200 record must come before 300 records

## Output

- SQL Insert statement into `meter_readings` table
- Example:

```
INSERT INTO meter_readings ("nmi", "timestamp", "consumption")
VALUES ('NEM1201009', '2005-03-01 00:00:00', 0.0),
('NEM1201009', '2005-03-01 00:30:00', 0.0),
('NEM1201009', '2005-03-01 01:00:00', 0.0);
```

## Testing

- Run `python -m unittest discover tests`

## Project Scope and Objectives

The main objective of this project was to create a Python script that converts NEM12 data files into SQL `INSERT` statements for database insertion. I focused on delivering the core functionality within a 6-hour work period, prioritizing:

In addition to the core functionality, the following objectives were considered:

- **Parsing data** into SQL queries.
- **Validating** key fields such as NMI, interval length, and consumption values.
- Ensuring code **readability** and **abstraction** for future enhancements
- Writing **Unit Tests** to ensure correctness.
- **Bulk** processing of data files.

Given the time constraints, I chose to focus on these mandatory requirements and kept the scope limited to ensure a working solution within the available time frame.

### Write-Up

**Q1. Rationale for technology choices**

- **Python**: Chosen for its ease of parsing text files, strong datetime handling, and standard library support.
- **CSV reader**: Lightweight and sufficient for the tabular structure of NEM12 files. No ORM or database connection was needed since the requirement was SQL file generation.
- **Standard Library only**: Ensures no dependency issues and makes the solution portable.

**Q2. What would you have done differently with more time**

- Implement **streaming writes** to handle extremely large files without memory growth.
- Direct **database integration** to insert rows in real-time instead of generating SQL files.
- Support **full NEM12 spec validation**, including all optional fields and additional record types.
- Introduce **parallel processing** for faster bulk file handling.
- Add **CLI parameters** for input/output folders, table names, and interval configuration.

**Q3. Rationale for design choices**

- **Object-oriented approach** (`MeterReadingParser`) separates parsing, validation, and SQL generation, making the code easier to extend.
- **Validation at each step** ensures correctness before any SQL generation.
- **Flexible 200/300 record hierarchy handling** ensures data integrity across records.
- **File-based batch processing** allows multiple input files to be processed sequentially, maintaining simplicity while still supporting large datasets.
