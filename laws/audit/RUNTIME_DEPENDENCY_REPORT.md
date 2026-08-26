# RUNTIME DEPENDENCY REPORT
Host OS: Windows / WSL Ubuntu 24.04 LTS (Inactive)
Python: 3.14.2 (Windows Host)

## Core ML
- torch (2.9.0+cpu)
- numpy (2.4.1)
- scipy (1.17.0)
- pandas (2.3.3)
- h5py (3.16.0)
- scikit-learn (1.8.0)
- lightgbm (4.6.0)
- joblib (1.5.3)

## API & Services
- fastapi (0.137.1)
- uvicorn (0.49.0)

## System Services
- docker / docker-compose: Not found on Windows host.
- PostgreSQL: Not running locally on Windows host. Config points to `localhost:5432`.

## Execution Environment
Windows host contains all dependencies. WSL environment lacks Python packages and Postgres.
