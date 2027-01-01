from runtime_logger import RuntimeLogger

print("=" * 60)
print("RUNTIME LOGGER TEST")
print("=" * 60)

logger = RuntimeLogger()

logger.log_success(
    station="ALR",
    checkpoint="v95.pth",
    elapsed_ms=123.45,
)

logger.log_missing(
    station="CKI",
    checkpoint="v95.pth",
)

logger.log_error(
    station="GSI",
    checkpoint="v95.pth",
    error="dummy error",
)

print("Logger OK")
