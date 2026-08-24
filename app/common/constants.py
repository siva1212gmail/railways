"""Standard response codes and messages shared by every module."""

# ----- Response envelope codes -----
SUCCESS_CODE = "SUCCESS"
FAILURE_CODE = "FAILURE"
AUTH_FAILURE_CODE = "AUTH_FAILURE"

# ----- Standard success messages -----
SUCCESS_MESSAGE = "Request processed successfully"
CREATED_MESSAGE = "Resource created successfully"
UPDATED_MESSAGE = "Resource updated successfully"
DELETED_MESSAGE = "Resource deleted successfully"
FETCHED_MESSAGE = "Data fetched successfully"

# ----- Standard failure messages -----
FAILURE_MESSAGE = "Request failed"
NOT_FOUND_MESSAGE = "Resource not found"
VALIDATION_ERROR_MESSAGE = "Validation failed for the provided input"
UNAUTHORIZED_MESSAGE = "Authentication required or token is invalid/expired"
FORBIDDEN_MESSAGE = "You do not have permission to perform this action"
CONFLICT_MESSAGE = "Resource already exists"
INTERNAL_SERVER_ERROR_MESSAGE = "An unexpected internal server error occurred"

# ----- Module-specific standard messages -----
LOGIN_SUCCESS_MESSAGE = "Login successful"
INVALID_CREDENTIALS_MESSAGE = "Invalid email or password"
EMAIL_ALREADY_EXISTS_MESSAGE = "Email already registered"
LICENSE_ALREADY_EXISTS_MESSAGE = "License number already registered"
DOCTOR_PROFILE_EXISTS_MESSAGE = "User already has a doctor profile"
ASSIGNMENT_ALREADY_EXISTS_MESSAGE = "Doctor is already actively assigned to this patient"
