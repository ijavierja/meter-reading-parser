from datetime import datetime
import os
import unittest
from meter_reading_parser import MeterReadingParser  # Update with your actual file name
from unittest.mock import patch, mock_open
from io import StringIO

class TestMeterReadingParser(unittest.TestCase):

    def setUp(self):
        self.parser = MeterReadingParser()

    # Test get_consumption_values method for valid interval lengths
    def test_get_consumption_values_valid(self):
        # Test case where interval_length = 5, so we expect 1440 / 5 = 288 values
        self.parser.interval_length = 5
        row = ['200', 'NEM1201009', *['1.1']*300]
        consumption_values = self.parser.get_consumption_values(row)
        self.assertEqual(len(consumption_values), 288)

        # Test case where interval_length = 15, so we expect 1440 / 15 = 96 values
        self.parser.interval_length = 15
        consumption_values = self.parser.get_consumption_values(row)
        self.assertEqual(len(consumption_values), 96)

        # Test case where interval_length = 30, so we expect 1440 / 30 = 48 values
        self.parser.interval_length = 30
        consumption_values = self.parser.get_consumption_values(row)
        self.assertEqual(len(consumption_values), 48)

    def test_validate_nmi(self):
        # Test invalid NMI format
        with self.assertRaises(ValueError) as cm:
            self.parser.validate_nmi('#1222', 1)
        self.assertEqual(str(cm.exception), "Row 1: Invalid NMI format: #1222")
        # Test valid NMI format
        try:
            self.parser.validate_nmi('NEM1201009', 1)  # This should pass without raising an error
        except ValueError:
            self.fail("validate_row raised ValueError unexpectedly!")
        
        # Test empty NMI format
        with self.assertRaises(ValueError) as cm:
            self.parser.validate_nmi('', 1)
        self.assertEqual(str(cm.exception), "Row 1: Invalid NMI format: ")

    def test_validate_interval_length(self):
       
        with self.assertRaises(ValueError) as cm:
            self.parser.validate_interval_length(-1, 1)
        self.assertEqual(str(cm.exception), "Row 1: Invalid interval length: -1 - Valid values are 5, 15, or 30 minutes.")
        
        try:
            self.parser.validate_interval_length(15, 1)  # This should pass without raising an error
        except ValueError:
            self.fail("validate_interval_length raised ValueError unexpectedly!")
    
    def test_validate_300_row(self):
        # Missing NMI
        self.parser.nmi = None
        row = ['300', '20231205'] + ['1.1'] * (1440 // 15)  # Correct number of columns for 15 min
        with self.assertRaises(ValueError) as cm:
            self.parser.validate_300_row(row, 2)
        self.assertEqual(str(cm.exception), "Row 2: Heirarchy of '300' record incorrect. Does not belong to '200' record.")

        # Missing interval length
        self.parser.interval_length = None
        row = ['300', '20231205'] + ['1.1'] * (1440 // 15)  # Correct number of columns for 15 min
        with self.assertRaises(ValueError) as cm:
            self.parser.validate_300_row(row, 2)
        self.assertEqual(str(cm.exception), "Row 2: Heirarchy of '300' record incorrect. Does not belong to '200' record.")

        # Incorrect number of columns for 15-minute intervals
        self.parser.nmi  = 'NEM1201009'
        self.parser.interval_length = 15
        row = ['300', '20231205'] + ['1.1'] * 100  # Invalid number of columns for 15-minute intervals
        with self.assertRaises(ValueError) as cm:
            self.parser.validate_300_row(row, 2)
        self.assertEqual(str(cm.exception), "Row 2: Incorrect number of columns for '300' record.")

        # Invalid date format (YYYY-MM-DD instead of YYYYMMDD)
        row = ['300', '2023-12-05'] + ['1.1'] * (int(1440 / 15) + 5)
        with self.assertRaises(ValueError) as cm:
            self.parser.validate_300_row(row, 2)
        self.assertEqual(str(cm.exception), "Row 2: Invalid date format in '300' record. Expected 'YYYYMMDD'.")

        # Invalid consumption value (non-numeric value 'xyz' and negative value '-1.5')
        row = ['300', '20231205'] + ['1.1', 'xyz', '-1.5', '3.4'] + ['1.1'] * (int(1440 / 15) + 1)  # 'xyz' is invalid and '-1.5' is negative
        with self.assertRaises(ValueError) as cm:
            self.parser.validate_300_row(row, 2)
        self.assertEqual(str(cm.exception), "Row 2: Invalid consumption value at index 3.")

        # Valid consumption values (no errors expected)
        row = ['300', '20231205'] + ['1.1'] * (int(1440 / 15) + 5)
        try:
            self.parser.validate_300_row(row, 2)  # This should pass without raising an error
        except ValueError:
            self.fail("validate_300_row raised ValueError unexpectedly!")

        # Invalid consumption in exponential notation (e.g., '1e3')
        row = ['300', '20231205'] + ['1e3'] + ['1.1'] * (int(1440 / 15) + 4)  # Invalid consumption in exponential notation
        with self.assertRaises(ValueError) as cm:
            self.parser.validate_300_row(row, 2)
        self.assertEqual(str(cm.exception), "Row 2: Consumption value at index 2 cannot be in exponential notation.")
    
    def test_validate_row_valid_200(self):
        # Valid '200' record
        row = ['200', 'NEM1201009', '', '', '', '', '', '', '15']
        try:
            self.parser.validate_row(row, 1)  # This should pass without raising an error
        except ValueError:
            self.fail("validate_row raised ValueError unexpectedly!")

    def test_validate_row_invalid_200_missing_nmi(self):
        # Invalid '200' record with missing NMI
        row = ['200', '', '', '', '', '', '', '', '15']
        with self.assertRaises(ValueError) as cm:
            self.parser.validate_row(row, 1)
        self.assertEqual(str(cm.exception), "Row 1: Missing NMI in '200' record.")
    
    def test_validate_row_valid_300(self):
        self.parser.nmi  = 'NEM1201009'
        self.parser.interval_length = 15
        row = ['300', '20231205'] + ['1.1'] * (int(1440 / 15) + 5)
        try:
            self.parser.validate_row(row, 2)  # This should pass without raising an error
        except ValueError:
            self.fail("validate_row raised ValueError unexpectedly!")

    def test_validate_row_invalid_300_columns(self):
        self.parser.nmi  = 'NEM1201009'
        self.parser.interval_length = 15
        row = ['300', '20231205'] + ['1e3'] + ['1.1'] * (int(1440 / 15) + 4)
        with self.assertRaises(ValueError) as cm:
            self.parser.validate_row(row, 2)
        self.assertEqual(str(cm.exception), "Row 2: Consumption value at index 2 cannot be in exponential notation.")
    
    def test_parse_300_record_valid(self):
        self.parser.nmi = 'NEM1201009'
        self.parser.interval_length = 15 
        
        # Construct a valid '300' row
        row = ['300', '20231205'] + ['1.1'] * (1440 // 15)  # Fill with valid consumption values
        
        # Expected parsed results based on the row
        expected_result = [
            {
                'nmi': 'NEM1201009',
                'timestamp': datetime(2023, 12, 5, i*15//60, (i*15)%60),
                'consumption': 1.1
            }
            for i in range(1440 // 15)
        ]
        
        # Parse the row
        result = list(self.parser.parse_300_record(row))

        # Assert that the result matches the expected parsed output
        self.assertEqual(result, expected_result)

    @patch("builtins.open", new_callable=mock_open, read_data="200,NEM1201009,,,,,,,15\n300,20231205," + ','.join(['1.1']*96 ) + ",A,,,20050310121004,")
    @patch("os.path.basename", return_value="test_file.csv")
    @patch("os.path.splitext", return_value=("test_file", ".csv"))
    def test_process_file(self, mock_split, mock_basename, mock_open_func):
        self.parser.nmi = 'NEM1201009'
        self.parser.interval_length = 15 

        # Expected SQL insert values after processing the mock row
        expected_sql = """INSERT INTO meter_readings ("nmi", "timestamp", "consumption")\nVALUES (\'NEM1201009\', \'2023-12-05 00:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 00:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 00:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 00:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 01:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 01:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 01:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 01:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 02:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 02:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 02:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 02:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 03:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 03:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 03:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 03:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 04:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 04:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 04:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 04:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 05:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 05:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 05:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 05:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 06:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 06:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 06:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 06:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 07:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 07:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 07:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 07:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 08:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 08:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 08:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 08:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 09:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 09:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 09:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 09:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 10:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 10:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 10:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 10:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 11:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 11:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 11:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 11:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 12:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 12:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 12:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 12:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 13:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 13:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 13:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 13:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 14:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 14:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 14:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 14:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 15:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 15:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 15:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 15:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 16:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 16:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 16:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 16:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 17:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 17:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 17:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 17:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 18:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 18:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 18:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 18:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 19:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 19:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 19:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 19:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 20:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 20:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 20:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 20:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 21:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 21:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 21:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 21:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 22:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 22:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 22:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 22:45:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 23:00:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 23:15:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 23:30:00\', 1.1),\n(\'NEM1201009\', \'2023-12-05 23:45:00\', 1.1);
""" 

        output_folder = "/mock/output/folder"  # Mock output folder

        # Run the process_file function with the mock inputs
        self.parser.process_file("test_file.csv", output_folder)

        # Get the generated SQL output from the mock file
        mock_file_handle = mock_open_func()
        mock_file_handle.write.assert_called_once_with(expected_sql.strip())  # We use strip to remove the extra newline at the end

        # Ensure the output file is being written to the correct path
        output_file = os.path.join(output_folder, "test_file_csv_out.sql")
        mock_open_func.assert_any_call(output_file, 'w')

        # Validate that the final SQL insert query is correct
        sql_content = mock_file_handle.write.call_args[0][0]
        self.assertTrue(sql_content.startswith("INSERT INTO meter_readings"))
        self.assertIn("VALUES ('NEM1201009', '2023-12-05 00:00:00', 1.1)", sql_content)

if __name__ == '__main__':
    unittest.main()
