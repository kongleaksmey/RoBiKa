# Individual Role Specification: Sao Sochealika
## Role: Validation Engine & Business Logic Specialist

### Core Responsibilities
1. **Pydantic Validation Schemas (`src/schemas/report.py`):**
   * Define Pydantic models for report input validation.
   * Enforce data types: decimals ($\ge 0$), integers ($\ge 0$), valid ISO dates, and non-empty text fields.
2. **Four-Tier Validation Engine (`src/services/validator.py`):**
   * *Level 1 (Format):* Check structural integrity and required labels.
   * *Level 2 (Data Type):* Validate decimal and date formats.
   * *Level 3 (Business Rules):* Check non-negative constraints, employee registration, and duplicate submissions.
   * *Level 4 (Group Config):* Verify active group templates and workbook mappings.
3. **Error Management & Code Mapping (`validation_errors`):**
   * Map validation failures to standardized error codes (`E001` through `E009`).
   * Generate clear, actionable correction guidance for employees.

### Key Deliverables
* `src/schemas/report.py`
* `src/schemas/telegram.py`
* `src/services/validator.py`
