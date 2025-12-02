import csv
from datetime import datetime
import re
import os

class MeterReadingParser:
    def __init__(self):
        self.nmi: None
        self.interval_length = None
        self.parsed_values = []

    def get_consumption_values(self, row):
        # number of consumption cells = 1440 / interval length. it starts from the 3rd value in the row.
        consumption_values = row[2: int(1440 / self.interval_length)+2]
        return consumption_values
    
    def validate_nmi(self, nmi, row_number):
        if len(nmi) != 10 or not re.match(r'^[A-Z0-9]{10}$', nmi):
            raise ValueError(f"Row {row_number}: Invalid NMI format: {nmi}")
        
    def validate_interval_length(self, interval_length, row_number):
        try:
            interval_length = int(interval_length)
        except ValueError:
            raise ValueError(f"Row {row_number}: Invalid interval length value: {interval_length} - it must be an integer.")
        if interval_length not in [5, 15, 30]:
            raise ValueError(f"Row {row_number}: Invalid interval length: {interval_length} - Valid values are 5, 15, or 30 minutes.")
        
    def validate_300_row(self, row, row_number):
        if not self.nmi or not self.interval_length:
            raise ValueError(f"Row {row_number}: Heirarchy of '300' record incorrect. Does not belong to '200' record.")
        if len(row) != 7 + (1440 / self.interval_length):
            raise ValueError(f"Row {row_number}: Incorrect number of columns for '300' record.")

        date = row[1]
        try:
            datetime.strptime(date, '%Y%m%d')
        except ValueError:
            raise ValueError(f"Row {row_number}: Invalid date format in '300' record. Expected 'YYYYMMDD'.")
        
        consumption_values = self.get_consumption_values(row)

        for index, consumption in enumerate(consumption_values):
            try:
                # Ensure consumption is a valid float
                consumption_value =float(consumption.strip())  
            except ValueError:
                raise ValueError(f"Row {row_number}: Invalid consumption value at index {index + 2}.")
                # Check for negative values
            if consumption_value < 0:
                raise ValueError(f"Row {row_number}: Consumption value at index {index + 2} cannot be negative.")
            
            # Check for exponential (scientific) notation
            if 'e' in consumption or 'E' in consumption:
                raise ValueError(f"Row {row_number}: Consumption value at index {index + 2} cannot be in exponential notation.")

    def validate_row(self, row, row_number):
            
        if row[0] == '200':
            if (len(row) < 9):
                raise ValueError(f"Row {row_number}: Missing columns in '200' record.")
            nmi = row[1]
            interval_length = row[8] 
            if not nmi:
                 raise ValueError(f"Row {row_number}: Missing NMI in '200' record.")
            if not interval_length:
                raise ValueError(f"Row {row_number}: Missing interval length '200' record")
            self.validate_nmi(nmi, row_number)
            self.validate_interval_length(interval_length, row_number)
            
        elif row[0] == '300':
            self.validate_300_row(row, row_number)
        else:
            # Once another record comes in after 200 and 300 records, we should not see another 300 record
            self.nmi: None
            self.interval_length = None
        
    def parse_300_record(self, row):
        date = row[1]
        timestamp = datetime.strptime(date, '%Y%m%d')
        consumption_values = self.get_consumption_values(row)
        for i, consumption in enumerate(consumption_values):
            timestamp_interval = timestamp.replace(hour=i*self.interval_length//60, minute=(i*self.interval_length)%60)
            yield {
                'nmi': self.nmi,
                'timestamp': timestamp_interval,
                'consumption': float(consumption.strip()) 
            }
    
    def process_file(self, input_file, output_folder):
        with open(input_file, 'r') as file:
            reader = csv.reader(file)
            
            for row_number, row in enumerate(reader, start=1):
                self.validate_row(row, row_number)
                if row[0] == '200':
                    self.nmi = row[1] 
                    self.interval_length = int(row[8])

                elif row[0] == '300':
                    for insert_data in self.parse_300_record(row):
                        self.parsed_values.append(f"('{insert_data['nmi']}', '{insert_data['timestamp']}', {insert_data['consumption']})")
        res = """INSERT INTO meter_readings ("nmi", "timestamp", "consumption")
VALUES """ + ',\n'.join(self.parsed_values) + ";"
        
        # Output file path in the specified output folder
        base_name = os.path.splitext(os.path.basename(input_file))[0]
        file_extension = os.path.splitext(input_file)[1][1:]
        output_file = os.path.join(output_folder, f"{base_name}_{file_extension}_out.sql")

        # Write the SQL to the output folder
        with open(output_file, 'w') as sql_file:
            sql_file.write(res)
        print(f"SQL output written to {output_file}")

def process_folder(input_folder, output_folder):
    # Ensure the output folder exists
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    # Process each file in the readings folder
    parser = MeterReadingParser()
    for filename in os.listdir(input_folder):
        input_file = os.path.join(input_folder, filename)
        
        # Process only .txt or .csv files (not directories)
        if os.path.isfile(input_file) and (input_file.endswith('.txt') or input_file.endswith('.csv')):
            print(f"Processing file: {input_file}")
            try:
                parser.process_file(input_file, output_folder)
            except Exception as e:
                 print(f"Error processing file {input_file}: {e}. Skipping this file.")
                 continue

if __name__ == '__main__':
    input_folder = 'data'
    output_folder = 'outputSQLs'
    process_folder(input_folder, output_folder)
