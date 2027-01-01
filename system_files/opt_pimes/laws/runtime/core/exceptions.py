from enum import Enum


class Severity(Enum):
    """Error severity levels for logging and monitoring integration."""
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class RuntimeException(Exception):
    """
    Base exception for all PIMES runtime errors.

    Every subclass carries structured metadata for the logger and monitoring
    pipeline.  The metadata fields are:

    error_code : str
        Human-readable code.  Format: ``{PREFIX}-{NNN}``
        Prefix identifies the component (CFG, HLT, BMKG, VAL, INF, FUS, ALT,
        ARC, DB, API).  Number identifies the specific error.

    component : str
        The module or class that raised the exception
        (e.g. ``"DBWriter"``).

    severity : Severity
        How critical the error is.

    recoverable : bool
        ``True``  — pipeline can continue (e.g. one station missing).
        ``False`` — pipeline must abort (e.g. database unreachable).

    Example
    -------
    >>> raise DatabaseError(
    ...     error_code="DB-001",
    ...     component="DBWriter",
    ...     message="Connection refused",
    ... )
    """

    error_code: str
    component: str
    severity: Severity
    recoverable: bool

    def __init__(
        self,
        error_code: str = "GEN-000",
        component: str = "Runtime",
        message: str = "",
        severity: Severity = Severity.ERROR,
        recoverable: bool = False,
    ):
        self.error_code = error_code
        self.component = component
        self.severity = severity
        self.recoverable = recoverable
        super().__init__(message)


# ====================================================================
# CONFIGURATION   CFG-xxx
# ====================================================================

class ConfigurationError(RuntimeException):
    """Base for configuration errors."""

    def __init__(self, error_code="CFG-000", component="ConfigLoader", message="Configuration error", **kwargs):
        super().__init__(
            error_code=error_code,
            component=component,
            message=message,
            severity=kwargs.pop("severity", Severity.CRITICAL),
            recoverable=kwargs.pop("recoverable", False),
            **kwargs,
        )


class ConfigFileNotFoundError(ConfigurationError):
    """YAML config file missing."""

    def __init__(self, path="", **kwargs):
        super().__init__(
            error_code="CFG-001",
            component="ConfigLoader",
            message=f"Configuration file not found: {path}",
            severity=Severity.CRITICAL,
            recoverable=False,
            **kwargs,
        )


class ConfigKeyError(ConfigurationError):
    """Required key missing from config."""

    def __init__(self, key="", **kwargs):
        super().__init__(
            error_code="CFG-002",
            component="ServiceConfig",
            message=f"Missing required config key: {key}",
            severity=Severity.CRITICAL,
            recoverable=False,
            **kwargs,
        )


# ====================================================================
# HEALTH CHECK   HLT-xxx
# ====================================================================

class HealthCheckError(RuntimeException):
    """Base for health check errors."""

    def __init__(self, error_code="HLT-000", component="HealthCheck", message="Health check failed", **kwargs):
        super().__init__(
            error_code=error_code,
            component=component,
            message=message,
            severity=kwargs.pop("severity", Severity.ERROR),
            recoverable=kwargs.pop("recoverable", True),
            **kwargs,
        )


class CheckpointLoadError(HealthCheckError):
    """Model checkpoint cannot be loaded."""

    def __init__(self, path="", **kwargs):
        super().__init__(
            error_code="HLT-001",
            component="HealthCheck",
            message=f"Checkpoint failed health check: {path}",
            severity=Severity.CRITICAL,
            recoverable=False,
            **kwargs,
        )


class CheckpointMissingError(HealthCheckError):
    """Checkpoint file does not exist."""

    def __init__(self, path="", **kwargs):
        super().__init__(
            error_code="HLT-002",
            component="HealthCheck",
            message=f"Checkpoint file not found: {path}",
            severity=Severity.CRITICAL,
            recoverable=False,
            **kwargs,
        )


class StationConfigMissingError(HealthCheckError):
    """Stations CSV missing or unreadable."""

    def __init__(self, path="", **kwargs):
        super().__init__(
            error_code="HLT-003",
            component="HealthCheck",
            message=f"Station config not found: {path}",
            severity=Severity.CRITICAL,
            recoverable=False,
            **kwargs,
        )


class PriorDirectoryMissingError(HealthCheckError):
    """Prior directory missing."""

    def __init__(self, path="", **kwargs):
        super().__init__(
            error_code="HLT-004",
            component="HealthCheck",
            message=f"Prior directory not found: {path}",
            severity=Severity.WARNING,
            recoverable=True,
            **kwargs,
        )


class OutputDirectoryWritableError(HealthCheckError):
    """Output directory is not writable."""

    def __init__(self, path="", **kwargs):
        super().__init__(
            error_code="HLT-005",
            component="HealthCheck",
            message=f"Output directory not writable: {path}",
            severity=Severity.ERROR,
            recoverable=False,
            **kwargs,
        )


# ====================================================================
# BMKG SYNC   BMKG-xxx
# ====================================================================

class BMKGSyncError(RuntimeException):
    """Base for BMKG synchronization errors."""

    def __init__(self, error_code="BMKG-000", component="BMKGSync", message="BMKG sync error", **kwargs):
        super().__init__(
            error_code=error_code,
            component=component,
            message=message,
            severity=kwargs.pop("severity", Severity.WARNING),
            recoverable=kwargs.pop("recoverable", True),
            **kwargs,
        )


class StationFileMissingError(BMKGSyncError):
    """Today's BMKG file missing for station."""

    def __init__(self, station="", **kwargs):
        super().__init__(
            error_code="BMKG-001",
            component="BMKGSync",
            message=f"BMKG file missing for station: {station}",
            severity=Severity.WARNING,
            recoverable=True,
            **kwargs,
        )


class StationFileCompressedError(BMKGSyncError):
    """BMKG file exists but is gzip compressed."""

    def __init__(self, station="", **kwargs):
        super().__init__(
            error_code="BMKG-002",
            component="BMKGSync",
            message=f"BMKG file compressed (needs extract): {station}",
            severity=Severity.WARNING,
            recoverable=True,
            **kwargs,
        )


# ====================================================================
# VALIDATION   VAL-xxx
# ====================================================================

class ValidationError(RuntimeException):
    """Base for input validation errors."""

    def __init__(self, error_code="VAL-000", component="Validator", message="Validation failed", **kwargs):
        super().__init__(
            error_code=error_code,
            component=component,
            message=message,
            severity=kwargs.pop("severity", Severity.ERROR),
            recoverable=kwargs.pop("recoverable", True),
            **kwargs,
        )


class InvalidTensorShapeError(ValidationError):
    """Runtime tensor does not have expected (3,128,1440) shape."""

    def __init__(self, expected=None, actual=None, **kwargs):
        super().__init__(
            error_code="VAL-001",
            component="RuntimeValidator",
            message=f"Invalid tensor shape: expected {expected}, got {actual}",
            severity=Severity.ERROR,
            recoverable=False,
            **kwargs,
        )


class InvalidTensorTypeError(ValidationError):
    """Tensor dtype is not float32."""

    def __init__(self, **kwargs):
        super().__init__(
            error_code="VAL-002",
            component="RuntimeValidator",
            message="Runtime tensor must be float32",
            severity=Severity.ERROR,
            recoverable=False,
            **kwargs,
        )


class TensorContainsNaNError(ValidationError):
    """Tensor contains NaN values."""

    def __init__(self, component="RuntimeValidator", **kwargs):
        super().__init__(
            error_code="VAL-003",
            component=component,
            message="Tensor contains NaN",
            severity=Severity.ERROR,
            recoverable=False,
            **kwargs,
        )


class TensorContainsInfError(ValidationError):
    """Tensor contains Inf values."""

    def __init__(self, component="RuntimeValidator", **kwargs):
        super().__init__(
            error_code="VAL-004",
            component=component,
            message="Tensor contains Inf",
            severity=Severity.ERROR,
            recoverable=False,
            **kwargs,
        )


# ====================================================================
# INFERENCE   INF-xxx
# ====================================================================

class InferenceError(RuntimeException):
    """Base for model inference errors."""

    def __init__(self, error_code="INF-000", component="Inference", message="Inference error", **kwargs):
        super().__init__(
            error_code=error_code,
            component=component,
            message=message,
            severity=kwargs.pop("severity", Severity.ERROR),
            recoverable=kwargs.pop("recoverable", True),
            **kwargs,
        )


class ModelLoadError(InferenceError):
    """Model checkpoint cannot be loaded."""

    def __init__(self, path="", **kwargs):
        super().__init__(
            error_code="INF-001",
            component="Inference",
            message=f"Model load failed: {path}",
            severity=Severity.CRITICAL,
            recoverable=False,
            **kwargs,
        )


class PredictionError(InferenceError):
    """Model.predict() failed."""

    def __init__(self, station="", **kwargs):
        super().__init__(
            error_code="INF-002",
            component="Inference",
            message=f"Prediction failed for station: {station}",
            severity=Severity.ERROR,
            recoverable=True,
            **kwargs,
        )


# ====================================================================
# FUSION   FUS-xxx
# ====================================================================

class FusionError(RuntimeException):
    """Base for fusion errors."""

    def __init__(self, error_code="FUS-000", component="FusionEngine", message="Fusion error", **kwargs):
        super().__init__(
            error_code=error_code,
            component=component,
            message=message,
            severity=kwargs.pop("severity", Severity.ERROR),
            recoverable=kwargs.pop("recoverable", True),
            **kwargs,
        )


# ====================================================================
# ALERT   ALT-xxx
# ====================================================================

class AlertError(RuntimeException):
    """Base for alert errors."""

    def __init__(self, error_code="ALT-000", component="AlertEngine", message="Alert error", **kwargs):
        super().__init__(
            error_code=error_code,
            component=component,
            message=message,
            severity=kwargs.pop("severity", Severity.WARNING),
            recoverable=kwargs.pop("recoverable", True),
            **kwargs,
        )


# ====================================================================
# ARCHIVE   ARC-xxx
# ====================================================================

class ArchiveError(RuntimeException):
    """Base for archive errors."""

    def __init__(self, error_code="ARC-000", component="ArchiveWriter", message="Archive error", **kwargs):
        super().__init__(
            error_code=error_code,
            component=component,
            message=message,
            severity=kwargs.pop("severity", Severity.ERROR),
            recoverable=kwargs.pop("recoverable", True),
            **kwargs,
        )


class ArchiveWriteError(ArchiveError):
    """Failed to write archive file."""

    def __init__(self, path="", **kwargs):
        super().__init__(
            error_code="ARC-001",
            component="ArchiveWriter",
            message=f"Archive write failed: {path}",
            severity=Severity.ERROR,
            recoverable=True,
            **kwargs,
        )


# ====================================================================
# DATABASE   DB-xxx
# ====================================================================

class DatabaseError(RuntimeException):
    """Base for database errors."""

    def __init__(self, error_code="DB-000", component="DBWriter", message="Database error", **kwargs):
        super().__init__(
            error_code=error_code,
            component=component,
            message=message,
            severity=kwargs.pop("severity", Severity.CRITICAL),
            recoverable=kwargs.pop("recoverable", True),
            **kwargs,
        )


class DatabaseConnectionError(DatabaseError):
    """Cannot connect to PostgreSQL."""

    def __init__(self, **kwargs):
        super().__init__(
            error_code="DB-001",
            component="DBWriter",
            message="Database connection failed",
            severity=Severity.CRITICAL,
            recoverable=False,
            **kwargs,
        )


class DatabaseWriteError(DatabaseError):
    """INSERT/UPDATE failed."""

    def __init__(self, table="", **kwargs):
        super().__init__(
            error_code="DB-002",
            component="DBWriter",
            message=f"Database write failed on table: {table}",
            severity=Severity.ERROR,
            recoverable=True,
            **kwargs,
        )


class DatabaseQueryError(DatabaseError):
    """SELECT query failed."""

    def __init__(self, **kwargs):
        super().__init__(
            error_code="DB-003",
            component="Repository",
            message="Database query failed",
            severity=Severity.ERROR,
            recoverable=True,
            **kwargs,
        )


# ====================================================================
# API   API-xxx
# ====================================================================

class APIError(RuntimeException):
    """Base for API errors."""

    def __init__(self, error_code="API-000", component="API", message="API error", **kwargs):
        super().__init__(
            error_code=error_code,
            component=component,
            message=message,
            severity=kwargs.pop("severity", Severity.ERROR),
            recoverable=kwargs.pop("recoverable", True),
            **kwargs,
        )


class APIKeyMissingError(APIError):
    """X-API-Key header missing."""

    def __init__(self, **kwargs):
        super().__init__(
            error_code="API-001",
            component="Auth",
            message="Missing API Key",
            severity=Severity.WARNING,
            recoverable=True,
            **kwargs,
        )


class APIKeyInvalidError(APIError):
    """X-API-Key header value invalid."""

    def __init__(self, **kwargs):
        super().__init__(
            error_code="API-002",
            component="Auth",
            message="Invalid API Key",
            severity=Severity.WARNING,
            recoverable=True,
            **kwargs,
        )


class APIResourceNotFoundError(APIError):
    """Requested resource not found."""

    def __init__(self, resource="", **kwargs):
        super().__init__(
            error_code="API-003",
            component="API",
            message=f"Not found: {resource}",
            severity=Severity.WARNING,
            recoverable=True,
            **kwargs,
        )
