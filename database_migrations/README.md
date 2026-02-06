# Database Migrations

## What are Database Migrations?

Database Migrations allow us to keep track of our current schema version. Without them, how would we know what schema our database has (without going to manually check, ugh)? They allow functionality like upgrading (moving up a version) and downgrading (moving down a version) to confidently test at all stages of development. For python in particular, we use `alembic`.

### **IMPORTANT: ONLY perform the below if you are not using docker compose to run this app.**

## Prerequisites

Make sure you have `alembic`. (you should if you install requirements.txt)

```bash
pip install alembic
```

## Setting Up PostgreSQL Container

We are using PostgreSQL as our database and before we use alembic, we need to make sure we have an instance of our DB up and running. To do this, make sure you have `docker` by visiting [here](https://docs.docker.com/get-started/get-docker/) and installing the right version for your machine. Once you have that installed, you should be able to get the latest PostgreSQL image by running:

```bash
docker pull postgres
```

### Starting the Container

Before running, we need to make sure some flags are set. Start your container with the following flags:

```bash
docker run --name sdp-13-test-db -e POSTGRES_PASSWORD=sdp13 -e POSTGRES_DB=SDP-13-test -p 5432:5432 -d postgres
```

- `--name` - the name of the container
- `-e` - environment variable
- `-p` - the port were exposing (Postgres runs on 5432)
- `-d` - specifying we want to run the container in the background

and finally, postgres to signify were using that image.

### Stopping the Container

To stop our container, you can either do so on Docker Desktop, or run:

```bash
docker ps # to get containers running

docker stop [container_id_or_name]
```

## Running Migrations

### Creating a New Migration

Before you create a new migration, you need to be aware of our `db_models` directory. This directory (under backend) holds our models and is where the main changes will need to be performed. If you are adding a new model into that directory, make sure you update `env.py` to contain your models metadata in the `target_metadata` variable.

Once all the above is done, you can generate a migration using:

```bash
alembic revision --autogenerate -m "<sample migration message>"
```

**NOTE**: you should be looking over the generated revisions as it is not perfect.

### Applying Migrations (Upgrade)

Upgrading will apply your migrations to the database. (make sure postgres is running)

```bash
alembic upgrade head # to apply all revisions up to most recent version

alembic upgrade +1 # to go up a level
```

### Reverting Migrations (Downgrade)

Downgrading goes down a level of migrations.

```bash
alembic downgrade -1 # goes down one version

alembic downgrade base # completely reverts all migrations
```

## Best Practices

- Make changes to `db_model` models
- autogenerate migrations and verify them manually
- test them and ensure functionality before applying

## Nice to know:

- `script.py.mako` - the file containing the structure of the generated migrations
- `env.py` - code used to apply migrations and to let alembic know where metadata is located
- `alembic.ini` - contains the url alembic uses to connect to our db
