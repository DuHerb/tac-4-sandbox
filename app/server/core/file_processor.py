import json
import pandas as pd
import sqlite3
import io
import re
from typing import Dict, Any, List, Union
from .sql_security import (
    execute_query_safely,
    validate_identifier,
    SQLSecurityError
)
from .constants import NESTED_FIELD_DELIMITER, LIST_ITEM_DELIMITER

def sanitize_table_name(table_name: str) -> str:
    """
    Sanitize table name for SQLite by removing/replacing bad characters
    and validating against SQL injection
    """
    # Remove file extension if present
    if '.' in table_name:
        table_name = table_name.rsplit('.', 1)[0]
    
    # Replace bad characters with underscores
    sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', table_name)
    
    # Ensure it starts with a letter or underscore
    if sanitized and not sanitized[0].isalpha() and sanitized[0] != '_':
        sanitized = '_' + sanitized
    
    # Ensure it's not empty
    if not sanitized:
        sanitized = 'table'
    
    # Validate the sanitized name
    try:
        validate_identifier(sanitized, "table")
    except SQLSecurityError:
        # If validation fails, use a safe default
        sanitized = f"table_{hash(table_name) % 100000}"
    
    return sanitized

def convert_csv_to_sqlite(csv_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert CSV file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Read CSV into pandas DataFrame
        df = pd.read_csv(io.BytesIO(csv_content))
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting CSV to SQLite: {str(e)}")

def convert_json_to_sqlite(json_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSON file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Parse JSON
        data = json.loads(json_content.decode('utf-8'))
        
        # Ensure it's a list of objects
        if not isinstance(data, list):
            raise ValueError("JSON must be an array of objects")
        
        if not data:
            raise ValueError("JSON array is empty")
        
        # Convert to pandas DataFrame
        df = pd.DataFrame(data)
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting JSON to SQLite: {str(e)}")

def flatten_nested_object(
    obj: Union[Dict, List, Any],
    parent_key: str = "",
    delimiter: str = NESTED_FIELD_DELIMITER
) -> Dict[str, Any]:
    """
    Flatten a nested dictionary or list into a flat dictionary with delimited keys.

    Args:
        obj: The object to flatten (dict, list, or primitive)
        parent_key: The parent key prefix for nested items
        delimiter: Delimiter to use for nested object fields (default: NESTED_FIELD_DELIMITER)

    Returns:
        A flat dictionary with all nested paths as keys

    Examples:
        >>> flatten_nested_object({"user": {"name": "John"}})
        {"user__name": "John"}

        >>> flatten_nested_object({"tags": ["python", "sql"]})
        {"tags_0": "python", "tags_1": "sql"}

        >>> flatten_nested_object({"user": {"tags": ["admin"]}})
        {"user__tags_0": "admin"}
    """
    items = {}

    if isinstance(obj, dict):
        for key, value in obj.items():
            # Build the new key
            new_key = f"{parent_key}{delimiter}{key}" if parent_key else key

            # Recursively flatten nested structures
            if isinstance(value, (dict, list)):
                items.update(flatten_nested_object(value, new_key, delimiter))
            else:
                items[new_key] = value

    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            # Use index notation for arrays
            new_key = f"{parent_key}{LIST_ITEM_DELIMITER}{idx}" if parent_key else str(idx)

            # Recursively flatten nested structures
            if isinstance(item, (dict, list)):
                items.update(flatten_nested_object(item, new_key, delimiter))
            else:
                items[new_key] = item

    else:
        # Primitive value
        if parent_key:
            items[parent_key] = obj

    return items

def convert_jsonl_to_sqlite(jsonl_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSONL (JSON Lines) file content to SQLite table.

    JSONL files contain one valid JSON object per line. This function:
    1. Scans all lines to discover the complete schema (two-pass processing)
    2. Flattens nested objects and arrays using delimiters
    3. Creates a SQLite table with all discovered fields

    Args:
        jsonl_content: Raw bytes content of the JSONL file
        table_name: Name for the SQLite table

    Returns:
        Dictionary with table_name, schema, row_count, and sample_data

    Raises:
        Exception: If JSONL is malformed or processing fails
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)

        # Decode content
        content = jsonl_content.decode('utf-8')
        lines = content.strip().split('\n')

        if not lines or (len(lines) == 1 and not lines[0].strip()):
            raise ValueError("JSONL file is empty")

        # Pass 1: Schema discovery - collect all unique field names
        all_fields = set()
        valid_lines = []

        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue

            try:
                obj = json.loads(line)
                flattened = flatten_nested_object(obj)
                all_fields.update(flattened.keys())
                valid_lines.append(obj)
            except json.JSONDecodeError as e:
                # Log malformed line but continue
                print(f"Warning: Skipping malformed JSON at line {line_num}: {e}")
                continue

        if not valid_lines:
            raise ValueError("No valid JSON objects found in JSONL file")

        # Pass 2: Normalize all records with complete schema
        normalized_records = []
        for obj in valid_lines:
            flattened = flatten_nested_object(obj)
            # Ensure all fields exist in this record (fill missing with None)
            normalized_record = {field: flattened.get(field, None) for field in all_fields}
            normalized_records.append(normalized_record)

        # Convert to pandas DataFrame
        df = pd.DataFrame(normalized_records)

        # Clean column names (lowercase, replace spaces/hyphens)
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]

        # Validate column names against SQL security rules
        for col in df.columns:
            try:
                validate_identifier(col, "column")
            except SQLSecurityError as e:
                raise Exception(f"Invalid column name '{col}' after sanitization: {str(e)}")

        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")

        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)

        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()

        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type

        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]

        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]

        conn.close()

        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }

    except Exception as e:
        raise Exception(f"Error converting JSONL to SQLite: {str(e)}")