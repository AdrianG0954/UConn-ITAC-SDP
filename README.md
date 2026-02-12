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

Run all tests:

```bash
python -m pytest tests/ -v
```

Run specific test file:

```bash
python -m pytest tests/backend/core/test_bill_parser.py -v
```

Run specific test:

```bash
python -m pytest tests/backend/core/test_bill_parser.py::test_find_account_number -v
```

**Options:**

- `-v` - Verbose output (shows each test name)
- `-s` - Show print statements
- `-x` - Stop on first failure
