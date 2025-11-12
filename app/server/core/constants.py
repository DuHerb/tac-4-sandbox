"""
Configuration constants for file processing.

This module contains constants used for flattening nested JSON structures
in JSONL files when converting to SQLite tables.

Flattening Strategy:
-------------------
Nested objects are flattened using a delimiter to create flat column names.
Arrays are flattened by creating separate columns for each index position.

Examples:
---------
Nested object:
  {"user": {"name": "John", "address": {"city": "NYC"}}}
  Becomes: {"user__name": "John", "user__address__city": "NYC"}

Nested array:
  {"tags": ["python", "sql", "data"]}
  Becomes: {"tags_0": "python", "tags_1": "sql", "tags_2": "data"}

Mixed nesting:
  {"user": {"tags": ["admin", "vip"]}}
  Becomes: {"user__tags_0": "admin", "user__tags_1": "vip"}
"""

# Delimiter for nested object fields (e.g., user.name becomes user__name)
NESTED_FIELD_DELIMITER = "__"

# Delimiter for array index notation (e.g., tags[0] becomes tags_0)
LIST_ITEM_DELIMITER = "_"
