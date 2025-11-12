# Feature: JSONL File Upload Support

## Feature Description
Add support for uploading JSONL (JSON Lines) files to the Natural Language SQL Interface. JSONL files contain one valid JSON object per line, making them ideal for streaming large datasets. This feature will parse JSONL files, handle nested objects and arrays by flattening them with a configurable delimiter (`__`), and create SQLite tables just like the existing CSV and JSON upload functionality. List items within nested structures will be denoted with index suffixes (e.g., `_0`, `_1`, `_2`).

## User Story
As a data analyst
I want to upload JSONL files containing structured log data or API responses
So that I can query complex nested data structures using natural language without manually flattening the data

## Problem Statement
Currently, the application only supports CSV and JSON array uploads. Many real-world data sources (logs, API responses, data exports) use JSONL format because it's more memory-efficient for large datasets and supports streaming. Users with JSONL files must manually convert them before uploading, creating friction and limiting the tool's usefulness for common data engineering workflows.

Additionally, nested JSON structures (objects within objects, arrays within objects) are common in modern data but are not easily queryable in flat SQL tables. Users need an automatic way to flatten these structures into SQL-compatible column names while maintaining the ability to trace back to the original structure.

## Solution Statement
Implement a JSONL file parser that:
1. Reads JSONL files line-by-line to handle large files efficiently
2. Scans the entire file to discover all possible fields across all records (since JSONL records can have varying schemas)
3. Flattens nested objects using double underscore (`__`) as a delimiter (e.g., `user.address.city` becomes `user__address__city`)
4. Flattens nested arrays by creating separate columns for each index (e.g., `tags[0]`, `tags[1]` become `tags_0`, `tags_1`)
5. Stores the delimiter configuration in a constants file for easy updates
6. Creates a SQLite table with all discovered columns, using the same security and validation patterns as existing file uploads
7. Updates the frontend UI to indicate JSONL support
8. Provides test JSONL files for validation

This approach maintains consistency with existing CSV/JSON handling while extending functionality to handle more complex data structures.

## Relevant Files
Use these files to implement the feature:

- **app/server/core/file_processor.py** - Contains `convert_csv_to_sqlite()` and `convert_json_to_sqlite()`. Add new `convert_jsonl_to_sqlite()` function here following the same pattern.

- **app/server/server.py** - Contains the `/api/upload` endpoint at line 72. Update file type validation to accept `.jsonl` files and route to the new conversion function.

- **app/server/core/sql_security.py** - Security utilities for safe SQL operations. Use `validate_identifier()` and `sanitize_table_name()` for column name validation after flattening.

- **app/server/tests/core/test_file_processor.py** - Test suite for file processing. Add comprehensive tests for JSONL parsing including nested structures and edge cases.

- **app/client/src/main.ts** - Frontend upload handling logic. Update file validation and user messaging to include `.jsonl` support.

- **index.html** (referenced in main.ts) - Contains the upload modal UI. Update text to indicate JSONL file support.

### New Files

- **app/server/core/constants.py** - New configuration file to store the nested field delimiter (`NESTED_FIELD_DELIMITER = "__"`) and list item delimiter (`LIST_ITEM_DELIMITER = "_"`). This allows easy configuration changes without modifying core logic.

- **app/server/tests/assets/test_logs.jsonl** - Test file with nested objects simulating application logs with user metadata and error details.

- **app/server/tests/assets/test_api_responses.jsonl** - Test file with nested arrays simulating API responses with multiple nested structures (e.g., e-commerce orders with line items).

## Implementation Plan

### Phase 1: Foundation
Create the constants configuration file and establish the flattening strategy. This provides a single source of truth for delimiter configuration and ensures consistency across the codebase. Define helper functions for flattening nested structures that will be reused by the JSONL processor.

### Phase 2: Core Implementation
Implement the JSONL parser with two-pass processing: first pass scans all records to discover the complete schema (since JSONL records can have varying fields), second pass normalizes all records to match the complete schema. Build the flattening logic for nested objects and arrays, ensuring proper column name sanitization and validation using existing security utilities.

### Phase 3: Integration
Update the FastAPI endpoint to accept JSONL files, modify frontend validation and UI messaging, create comprehensive test files and test cases, and validate end-to-end functionality including security, edge cases, and user experience.

## Step by Step Tasks

### Create Constants Configuration
- Create `app/server/core/constants.py` file
- Define `NESTED_FIELD_DELIMITER = "__"` constant for nested object field separation
- Define `LIST_ITEM_DELIMITER = "_"` constant for array index notation (e.g., `tags_0`, `tags_1`)
- Add docstring explaining the flattening strategy and examples
- Import constants in `file_processor.py` for use in JSONL processing

### Implement JSONL Flattening Utilities
- Create helper function `flatten_nested_object(obj: dict, parent_key: str = "", delimiter: str = "__") -> dict` in `file_processor.py`
- Handle nested dictionaries by recursively building keys (e.g., `{"user": {"name": "John"}}` → `{"user__name": "John"}`)
- Handle nested arrays by creating separate columns with index suffixes (e.g., `{"tags": ["python", "sql"]}` → `{"tags_0": "python", "tags_1": "sql"}`)
- Handle mixed nested structures (arrays of objects, objects with arrays)
- Return a flat dictionary with all nested paths as keys
- Write unit tests for flattening function covering various nesting scenarios

### Implement JSONL to SQLite Conversion
- Create `convert_jsonl_to_sqlite(jsonl_content: bytes, table_name: str) -> Dict[str, Any]` function in `file_processor.py`
- Implement two-pass processing:
  - **Pass 1 (Schema Discovery)**: Iterate through all lines, parse each JSON object, flatten it, collect all unique field names across all records
  - **Pass 2 (Data Normalization)**: Re-iterate through lines, flatten each record, ensure all records have all discovered fields (fill missing fields with `None`)
- Convert the normalized records to a pandas DataFrame
- Clean column names using existing sanitization logic (lowercase, replace spaces/hyphens)
- Validate column names against SQL security rules using `validate_identifier()`
- Use `pd.to_sql()` to create the SQLite table with `if_exists='replace'`
- Return schema, row count, and sample data in the same format as CSV/JSON converters
- Handle malformed JSONL (skip invalid lines with logging, or raise error if too many invalid lines)

### Update Server Endpoint
- Modify `upload_file()` function in `app/server/server.py` at line 72
- Update file type validation from `('.csv', '.json')` to `('.csv', '.json', '.jsonl')`
- Add routing logic: if filename ends with `.jsonl`, call `convert_jsonl_to_sqlite()`
- Ensure error handling covers JSONL-specific errors (malformed JSON lines, schema discovery failures)
- Test endpoint with JSONL files using manual API calls

### Update Frontend File Upload UI
- Modify `handleFileUpload()` function in `app/client/src/main.ts` to accept `.jsonl` files
- Update file input `accept` attribute in the HTML to include `.jsonl`
- Locate the upload modal text in `index.html` (search for "drag and drop" or "Upload Data" modal)
- Update modal description text from "drag and drop your own .csv or .json files" to "drag and drop your own .csv, .json, or .jsonl files"
- Update any other UI text mentioning supported file formats
- Test drag-and-drop and browse functionality with `.jsonl` files

### Create Test JSONL Files
- Create `app/server/tests/assets/test_logs.jsonl` with nested application logs
  - Include 5-10 log entries with varying nested structures
  - Example structure: `{"timestamp": "...", "level": "error", "user": {"id": 123, "name": "John"}, "error": {"code": 500, "message": "...", "stack": ["line1", "line2"]}}`
  - Ensure some records have more fields than others (testing schema discovery)
- Create `app/server/tests/assets/test_api_responses.jsonl` with API response data
  - Include 5-10 e-commerce orders with line items
  - Example structure: `{"order_id": 1, "customer": {"name": "...", "email": "..."}, "items": [{"sku": "...", "qty": 2, "price": 19.99}, {...}]}`
  - Include nested arrays of objects and arrays of primitives
- Validate both files are valid JSONL format (one JSON object per line, no trailing commas)

### Write Comprehensive Tests
- Add test class `TestJsonlProcessing` in `app/server/tests/core/test_file_processor.py`
- Test `test_convert_jsonl_to_sqlite_simple_structure()`: Basic JSONL with flat objects, verify table creation and schema
- Test `test_convert_jsonl_to_sqlite_nested_objects()`: JSONL with nested objects, verify column names use `__` delimiter correctly
- Test `test_convert_jsonl_to_sqlite_nested_arrays()`: JSONL with arrays, verify indexed columns (`_0`, `_1`, etc.)
- Test `test_convert_jsonl_to_sqlite_varying_schemas()`: JSONL where different records have different fields, verify schema discovery captures all fields
- Test `test_convert_jsonl_to_sqlite_mixed_nesting()`: Complex nested structures (arrays of objects, objects with arrays)
- Test `test_convert_jsonl_to_sqlite_empty_file()`: Empty JSONL file should raise appropriate error
- Test `test_convert_jsonl_to_sqlite_malformed_json()`: Lines with invalid JSON should be handled gracefully
- Test `test_flatten_nested_object()`: Unit tests for the flattening utility function
- Run all tests: `cd app/server && uv run pytest tests/core/test_file_processor.py -v`

### Validate Column Name Sanitization
- Test that flattened column names comply with SQL identifier rules
- Test that nested field names with special characters are sanitized (e.g., `user.first-name` → `user__first_name`)
- Test that reserved SQL keywords in nested paths are handled safely
- Test extremely deep nesting (10+ levels) produces valid column names
- Verify all sanitized names pass `validate_identifier()` from `sql_security.py`

### End-to-End Integration Testing
- Start the server: `cd app/server && uv run python server.py`
- Start the client: `cd app/client && npm run dev`
- Upload `test_logs.jsonl` via the UI
- Verify table is created with flattened columns (check schema in UI)
- Run a natural language query against the uploaded JSONL data
- Verify query results are correct and columns are properly named
- Upload `test_api_responses.jsonl` and repeat verification
- Test uploading a JSONL file with the same name (verify table replacement works)
- Test removing a JSONL-created table via the UI

### Update Documentation
- Update `README.md` to mention `.jsonl` support in the features list (line 8)
- Update usage instructions (line 86) to include `.jsonl` in supported formats
- Add a brief explanation of the flattening strategy in a new "JSONL Flattening" section
- Document the delimiter constants and how to change them if needed
- Add examples of how nested structures map to column names

## Testing Strategy

### Unit Tests
- **Flattening Logic**: Test `flatten_nested_object()` with various input structures (nested objects, arrays, mixed types, primitives, null values, empty objects/arrays)
- **JSONL Parsing**: Test line-by-line parsing with valid and malformed JSON
- **Schema Discovery**: Test that all fields across varying records are discovered
- **Column Name Sanitization**: Test that generated column names are SQL-safe
- **Edge Cases**: Empty files, single-line files, files with only malformed lines

### Integration Tests
- **Database Creation**: Verify SQLite tables are created correctly with proper column types
- **Data Integrity**: Verify all data from JSONL is accurately represented in the table (no data loss during flattening)
- **Query Execution**: Verify natural language queries work against JSONL-created tables
- **File Upload Flow**: Test the complete upload flow from UI through backend to database
- **Security**: Verify column names are validated and SQL injection is prevented

### Edge Cases
- JSONL file with 0 lines (empty file)
- JSONL file with 1 line (single record)
- JSONL file where every record has a different schema (maximum schema variation)
- JSONL with extremely deep nesting (10+ levels)
- JSONL with very wide arrays (50+ items)
- JSONL with mixed data types in arrays (numbers, strings, objects)
- JSONL with null values and missing fields
- JSONL with special characters in field names (`field-name`, `field.name`, `field name`)
- JSONL with unicode characters in field names and values
- Large JSONL files (10,000+ lines) to test memory efficiency
- Malformed JSONL (some lines invalid, some valid)
- JSONL with records containing SQL injection attempts in field names

## Acceptance Criteria
- [ ] JSONL files can be uploaded via drag-and-drop or browse button
- [ ] JSONL files are parsed correctly with one JSON object per line
- [ ] All unique fields across all records are discovered and included in the schema
- [ ] Nested objects are flattened using `__` delimiter (e.g., `user__address__city`)
- [ ] Nested arrays are flattened using index notation (e.g., `tags_0`, `tags_1`)
- [ ] Delimiter constants are stored in `app/server/core/constants.py` and can be updated
- [ ] Generated column names pass SQL security validation
- [ ] SQLite tables are created with proper schema matching the flattened structure
- [ ] Sample data is returned showing the flattened structure
- [ ] UI indicates JSONL file support in upload modal
- [ ] All existing CSV and JSON functionality continues to work without regression
- [ ] Test JSONL files exist in `app/server/tests/assets/` for validation
- [ ] Comprehensive test coverage for JSONL processing (unit and integration tests)
- [ ] Natural language queries work correctly against JSONL-created tables
- [ ] Error handling is robust (malformed JSON, invalid file types, empty files)
- [ ] Documentation is updated to reflect JSONL support

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

- `cd app/server && uv run pytest tests/core/test_file_processor.py -v` - Run file processor tests including new JSONL tests
- `cd app/server && uv run pytest tests/ -v` - Run all server tests to ensure no regressions in existing functionality
- `cd app/server && uv run python server.py` - Start the server and verify it starts without errors
- `cd app/client && npm run dev` - Start the frontend and verify it loads without errors
- Manual upload test: Upload `test_logs.jsonl` via UI and verify table creation with flattened columns
- Manual upload test: Upload `test_api_responses.jsonl` via UI and verify nested array handling
- Manual query test: Run natural language query "show all records from test_logs" and verify results display correctly
- Manual query test: Run query "show customer names from test_api_responses" and verify nested object access works
- Regression test: Upload existing CSV and JSON test files to ensure those workflows still work
- Security test: Attempt to upload JSONL with malicious field names and verify they are sanitized

## Notes

### Design Decisions
1. **Two-pass processing**: The implementation uses two passes through the JSONL file - first to discover all fields, second to normalize records. This ensures a complete schema even when records have varying structures, which is common in JSONL data sources.

2. **Delimiter choice**: Using `__` (double underscore) for nesting is a common convention in data engineering tools (dbt, pandas) and is visually distinct from single underscore used in regular field names. The `_` suffix for array indices is intuitive and similar to programming language array notation.

3. **Array flattening strategy**: Arrays are flattened by creating separate columns for each index position. This works well for small, bounded arrays (e.g., top 3 tags, lat/lng coordinates). For unbounded arrays, this could create many columns. An alternative approach would be to serialize arrays as JSON strings, but that reduces queryability. The current approach prioritizes queryability for common use cases.

4. **Schema discovery**: We scan the entire file before creating the table to ensure all columns are included. For extremely large files (GB+), this could be slow. A future optimization could sample the file or provide a configuration option.

### Future Considerations
- **Large file handling**: For JSONL files over 100MB, consider streaming processing with batched DataFrame creation to reduce memory usage
- **Configuration UI**: Allow users to configure delimiters through the UI instead of requiring code changes
- **Smart array handling**: Detect when arrays are too large (50+ items) and automatically serialize them as JSON strings instead of creating 50+ columns
- **Schema preview**: Before creating the table, show users a preview of how the nested structure will be flattened
- **Reverse flattening**: Provide a utility to "unflatten" results back to nested JSON for easier consumption in other tools

### Security Considerations
- All column names generated from nested paths must pass through `validate_identifier()` to prevent SQL injection
- Field names from untrusted JSONL files could contain malicious SQL keywords or special characters - sanitization is critical
- Consider adding a maximum nesting depth limit to prevent abuse (e.g., max 10 levels)
- Consider adding a maximum field count limit to prevent memory exhaustion (e.g., max 500 columns)

### Standard Library Only
This implementation uses only Python standard library (`json`) and existing dependencies (`pandas`). No new external libraries are required, keeping the dependency footprint minimal and maintaining project simplicity.
