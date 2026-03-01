# SDP_13

Bill parsing and processing system with OCR capabilities.

## Setup

### 1. Install Dependencies

Required packages located in `requirements.txt`. Install using:

```bash
pip install -r requirements.txt
```

### 2. Environment Variables

**IMPORTANT:** Never commit your `.env` file to version control!

Create a `.env` file in the project root with the following variables:

```bash
# Database Configuration
DATABASE_URL=postgresql://username:password@host:port/database_name

# MinIO Configuration
MINIO_ENDPOINT=your_minio_endpoint
MINIO_ACCESS_KEY=your_minio_access_key
MINIO_SECRET_KEY=your_minio_secret_key
MINIO_BUCKET_NAME=your_bucket_name

# PostgreSQL Configuration (for docker-compose)
POSTGRES_USER=your_db_user
POSTGRES_PASSWORD=your_db_password
POSTGRES_DB=your_database_name

# OpenAI API Keys
API_KEY=your_openai_api_key_here
```

**Note:** Replace all placeholder values with your actual credentials. The `.env` file is in `.gitignore` to prevent accidental commits.

### 3. Docker Setup

**NOTE:** make sure you have `docker` installed by visiting [here](https://docs.docker.com/get-started/get-docker/) and choosing the right version for your machine.

#### Start all services:

To start this app, simply run:

```bash
docker compose up -d
```

from the root directory.

#### Stop all services:

To stop the container, either do this manually on docker desktop or run:

```bash
docker stop [container_id_or_name]

# alternatively, at root dir
docker compose down
```

#### Rebuild and restart:

When making changes to the compose file or anything related, you can rebuild using:

```bash
docker compose up --build
```

#### Run commands in containers:

In order to run commands in our containers, you will need to exec into a container and run your command of choice.

Here's some examples:

```bash
docker exec -ti sdp_13-backend-1 alembic upgrade head # upgrades
docker exec -ti sdp_13-backend-1 alembic downgrade base # downgrades

docker exec -ti sdp_13-database-1 psql -U <USERNAME> -d <DATABASE_NAME>
```

## Testing

### Prerequisites

Before running tests, ensure PostgreSQL is installed and properly configured:

#### macOS (using Homebrew):

```bash
# Install PostgreSQL
brew install postgresql@16

# Add pg_config to PATH (add to ~/.zshrc or ~/.bash_profile)
echo 'export PATH="/opt/homebrew/opt/postgresql@16/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc

# Verify installation
pg_config --version
```

#### Linux (Ubuntu/Debian):

```bash
# Install PostgreSQL
sudo apt update
sudo apt install postgresql postgresql-contrib libpq-dev

# Verify installation
pg_config --version
```

#### Windows:

1. Download PostgreSQL from [postgresql.org/download/windows](https://www.postgresql.org/download/windows/)
2. During installation, ensure "Command Line Tools" is selected
3. Add PostgreSQL bin directory to PATH:
   - Default: `C:\Program Files\PostgreSQL\16\bin`
4. Verify: `pg_config --version` in Command Prompt

**Note:** If you get `pg_config: command not found`, you need to add PostgreSQL's bin directory to your system PATH.

### Running Tests

Run all tests:

```bash
python -m pytest tests/ -v
```

Run specific test file:

```bash
python -m pytest tests/backend/endpoints/test_core_logic.py -v
```

Run specific test:

```bash
python -m pytest tests/backend/core/test_bill_parser.py::test_find_account_number -v
```

**Options:**

- `-v` - Verbose output (shows each test name)
- `-s` - Show print statements
- `-x` - Stop on first failure
- `--maxfail=N` - Stop after N failures

### Common Test Issues

**Issue:** `Error: pg_config executable not found`

- **Solution:** Install PostgreSQL and add `pg_config` to PATH (see Prerequisites above)

**Issue:** `ImportError: cannot import name 'X' from 'backend.Y'`

- **Solution:** Ensure you're running tests from the project root directory

**Issue:** Database connection errors

- **Solution:** Ensure Docker containers are running (`docker compose up -d`)
