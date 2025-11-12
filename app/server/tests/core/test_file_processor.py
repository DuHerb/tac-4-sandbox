import pytest
import json
import pandas as pd
import sqlite3
import os
import io
from pathlib import Path
from unittest.mock import patch
from core.file_processor import convert_csv_to_sqlite, convert_json_to_sqlite, convert_jsonl_to_sqlite, flatten_nested_object


@pytest.fixture
def test_db():
    """Create an in-memory test database"""
    # Create in-memory database
    conn = sqlite3.connect(':memory:')
    
    # Patch the database connection to use our in-memory database
    with patch('core.file_processor.sqlite3.connect') as mock_connect:
        mock_connect.return_value = conn
        yield conn
    
    conn.close()


@pytest.fixture
def test_assets_dir():
    """Get the path to test assets directory"""
    return Path(__file__).parent.parent / "assets"


class TestFileProcessor:
    
    def test_convert_csv_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real CSV file
        csv_file = test_assets_dir / "test_users.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 4  # 4 users in test file
        assert len(result['sample_data']) <= 5  # Should return up to 5 samples
        
        # Verify schema has expected columns (cleaned names)
        assert 'name' in result['schema']
        assert 'age' in result['schema'] 
        assert 'city' in result['schema']
        assert 'email' in result['schema']
        
        # Verify sample data structure and content
        john_data = next((item for item in result['sample_data'] if item['name'] == 'John Doe'), None)
        assert john_data is not None
        assert john_data['age'] == 25
        assert john_data['city'] == 'New York'
        assert john_data['email'] == 'john@example.com'
    
    def test_convert_csv_to_sqlite_column_cleaning(self, test_db, test_assets_dir):
        # Test column name cleaning with real file
        csv_file = test_assets_dir / "column_names.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "test_users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify columns were cleaned in the schema
        assert 'full_name' in result['schema']
        assert 'birth_date' in result['schema']
        assert 'email_address' in result['schema']
        assert 'phone_number' in result['schema']
        
        # Verify sample data has cleaned column names and actual content
        sample = result['sample_data'][0]
        assert 'full_name' in sample
        assert 'birth_date' in sample
        assert 'email_address' in sample
        assert sample['full_name'] == 'John Doe'
        assert sample['birth_date'] == '1990-01-15'
    
    def test_convert_csv_to_sqlite_with_inconsistent_data(self, test_db, test_assets_dir):
        # Test with CSV that has inconsistent row lengths - should raise error
        csv_file = test_assets_dir / "invalid.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "inconsistent_table"
        
        # Pandas will fail on inconsistent CSV data
        with pytest.raises(Exception) as exc_info:
            convert_csv_to_sqlite(csv_data, table_name)
        
        assert "Error converting CSV to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real JSON file
        json_file = test_assets_dir / "test_products.json"
        with open(json_file, 'rb') as f:
            json_data = f.read()
        
        table_name = "products"
        result = convert_json_to_sqlite(json_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 3  # 3 products in test file
        assert len(result['sample_data']) == 3
        
        # Verify schema has expected columns
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'price' in result['schema']
        assert 'category' in result['schema']
        assert 'in_stock' in result['schema']
        
        # Verify sample data structure and content
        laptop_data = next((item for item in result['sample_data'] if item['name'] == 'Laptop'), None)
        assert laptop_data is not None
        assert laptop_data['price'] == 999.99
        assert laptop_data['category'] == 'Electronics'
        assert laptop_data['in_stock'] == True
    
    def test_convert_json_to_sqlite_invalid_json(self):
        # Test with invalid JSON
        json_data = b'invalid json'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "Error converting JSON to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_not_array(self):
        # Test with JSON that's not an array
        json_data = b'{"name": "John", "age": 25}'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "JSON must be an array of objects" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_empty_array(self):
        # Test with empty JSON array
        json_data = b'[]'
        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)

        assert "JSON array is empty" in str(exc_info.value)


class TestFlattenNestedObject:

    def test_flatten_simple_dict(self):
        # Test flattening a simple flat dictionary
        obj = {"name": "John", "age": 25}
        result = flatten_nested_object(obj)
        assert result == {"name": "John", "age": 25}

    def test_flatten_nested_dict(self):
        # Test flattening nested objects
        obj = {"user": {"name": "John", "age": 25}}
        result = flatten_nested_object(obj)
        assert result == {"user__name": "John", "user__age": 25}

    def test_flatten_deeply_nested_dict(self):
        # Test deeply nested objects
        obj = {"user": {"address": {"city": "NYC", "zip": "10001"}}}
        result = flatten_nested_object(obj)
        assert result == {"user__address__city": "NYC", "user__address__zip": "10001"}

    def test_flatten_array(self):
        # Test flattening arrays
        obj = {"tags": ["python", "sql", "data"]}
        result = flatten_nested_object(obj)
        assert result == {"tags_0": "python", "tags_1": "sql", "tags_2": "data"}

    def test_flatten_nested_array_in_object(self):
        # Test arrays within objects
        obj = {"user": {"name": "John", "tags": ["admin", "vip"]}}
        result = flatten_nested_object(obj)
        assert result == {"user__name": "John", "user__tags_0": "admin", "user__tags_1": "vip"}

    def test_flatten_array_of_objects(self):
        # Test array of objects
        obj = {"items": [{"sku": "A1", "qty": 2}, {"sku": "B2", "qty": 1}]}
        result = flatten_nested_object(obj)
        assert result == {
            "items_0__sku": "A1",
            "items_0__qty": 2,
            "items_1__sku": "B2",
            "items_1__qty": 1
        }

    def test_flatten_mixed_nesting(self):
        # Test complex mixed nesting
        obj = {
            "order_id": 123,
            "customer": {"name": "Alice", "email": "alice@example.com"},
            "items": [{"sku": "X", "price": 10.99}]
        }
        result = flatten_nested_object(obj)
        assert result == {
            "order_id": 123,
            "customer__name": "Alice",
            "customer__email": "alice@example.com",
            "items_0__sku": "X",
            "items_0__price": 10.99
        }

    def test_flatten_empty_dict(self):
        # Test empty dictionary
        obj = {}
        result = flatten_nested_object(obj)
        assert result == {}

    def test_flatten_empty_array(self):
        # Test empty array
        obj = {"tags": []}
        result = flatten_nested_object(obj)
        assert result == {}

    def test_flatten_null_values(self):
        # Test null/None values
        obj = {"name": "John", "age": None, "city": "NYC"}
        result = flatten_nested_object(obj)
        assert result == {"name": "John", "age": None, "city": "NYC"}


class TestJsonlProcessing:

    def test_convert_jsonl_to_sqlite_simple_structure(self, test_db):
        # Test basic JSONL with flat objects
        jsonl_data = b'{"name": "John", "age": 25}\n{"name": "Jane", "age": 30}\n{"name": "Bob", "age": 35}'
        table_name = "simple_users"

        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result

        # Verify data
        assert result['row_count'] == 3
        assert len(result['sample_data']) == 3

        # Verify schema
        assert 'name' in result['schema']
        assert 'age' in result['schema']

    def test_convert_jsonl_to_sqlite_nested_objects(self, test_db):
        # Test JSONL with nested objects
        jsonl_data = b'{"user": {"name": "John", "age": 25}}\n{"user": {"name": "Jane", "age": 30}}'
        table_name = "nested_users"

        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify flattened column names use __ delimiter
        assert 'user__name' in result['schema']
        assert 'user__age' in result['schema']

        # Verify data is correct
        assert result['row_count'] == 2
        john_data = next((item for item in result['sample_data'] if item['user__name'] == 'John'), None)
        assert john_data is not None
        assert john_data['user__age'] == 25

    def test_convert_jsonl_to_sqlite_nested_arrays(self, test_db):
        # Test JSONL with arrays
        jsonl_data = b'{"name": "John", "tags": ["python", "sql"]}\n{"name": "Jane", "tags": ["java", "docker"]}'
        table_name = "users_with_tags"

        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify indexed columns for arrays
        assert 'name' in result['schema']
        assert 'tags_0' in result['schema']
        assert 'tags_1' in result['schema']

        # Verify data
        assert result['row_count'] == 2
        john_data = next((item for item in result['sample_data'] if item['name'] == 'John'), None)
        assert john_data is not None
        assert john_data['tags_0'] == 'python'
        assert john_data['tags_1'] == 'sql'

    def test_convert_jsonl_to_sqlite_varying_schemas(self, test_db):
        # Test JSONL where different records have different fields
        jsonl_data = b'{"name": "John", "age": 25}\n{"name": "Jane", "city": "NYC"}\n{"name": "Bob", "age": 35, "city": "LA"}'
        table_name = "varying_schema"

        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # All fields should be discovered
        assert 'name' in result['schema']
        assert 'age' in result['schema']
        assert 'city' in result['schema']

        # Records should have None for missing fields
        assert result['row_count'] == 3
        jane_data = next((item for item in result['sample_data'] if item['name'] == 'Jane'), None)
        assert jane_data is not None
        assert jane_data['age'] is None
        assert jane_data['city'] == 'NYC'

    def test_convert_jsonl_to_sqlite_mixed_nesting(self, test_db, test_assets_dir):
        # Test complex nested structures using test files
        jsonl_file = test_assets_dir / "test_api_responses.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "api_responses"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify nested object fields
        assert 'customer__name' in result['schema']
        assert 'customer__email' in result['schema']

        # Verify array of objects are flattened
        assert 'items_0__sku' in result['schema']
        assert 'items_0__qty' in result['schema']
        assert 'items_0__price' in result['schema']

        # Verify data integrity
        assert result['row_count'] == 7
        order_1001 = next((item for item in result['sample_data'] if item['order_id'] == 1001), None)
        assert order_1001 is not None
        assert order_1001['customer__name'] == 'Alice Brown'
        assert order_1001['items_0__sku'] == 'WIDGET-001'
        assert order_1001['items_0__qty'] == 2

    def test_convert_jsonl_to_sqlite_logs_file(self, test_db, test_assets_dir):
        # Test with log file containing varying nested structures
        jsonl_file = test_assets_dir / "test_logs.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "logs"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify nested fields are flattened
        assert 'user__id' in result['schema']
        assert 'user__name' in result['schema']
        assert 'error__code' in result['schema']
        assert 'error__message' in result['schema']

        # Verify array fields
        assert 'error__stack_0' in result['schema']
        assert 'error__stack_1' in result['schema']

        # Verify data
        assert result['row_count'] == 8

    def test_convert_jsonl_to_sqlite_empty_file(self, test_db):
        # Test empty JSONL file
        jsonl_data = b''
        table_name = "empty_table"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "JSONL file is empty" in str(exc_info.value)

    def test_convert_jsonl_to_sqlite_malformed_json(self, test_db):
        # Test JSONL with some invalid JSON lines
        jsonl_data = b'{"name": "John", "age": 25}\ninvalid json line\n{"name": "Jane", "age": 30}'
        table_name = "partial_valid"

        # Should skip invalid lines and process valid ones
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Should only have 2 valid records
        assert result['row_count'] == 2
        assert len(result['sample_data']) == 2

    def test_convert_jsonl_to_sqlite_all_malformed(self, test_db):
        # Test JSONL with all invalid lines
        jsonl_data = b'invalid line 1\ninvalid line 2\ninvalid line 3'
        table_name = "all_invalid"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "No valid JSON objects found" in str(exc_info.value)

    def test_convert_jsonl_to_sqlite_single_line(self, test_db):
        # Test JSONL with single line
        jsonl_data = b'{"name": "John", "age": 25}'
        table_name = "single_record"

        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert result['row_count'] == 1
        assert result['sample_data'][0]['name'] == 'John'
        assert result['sample_data'][0]['age'] == 25

    def test_convert_jsonl_to_sqlite_column_sanitization(self, test_db):
        # Test that column names are sanitized
        jsonl_data = b'{"user-name": "John", "user age": 25}\n{"user-name": "Jane", "user age": 30}'
        table_name = "sanitized_columns"

        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Column names should be cleaned
        assert 'user_name' in result['schema']
        assert 'user_age' in result['schema']

        # Data should still be accessible
        assert result['row_count'] == 2