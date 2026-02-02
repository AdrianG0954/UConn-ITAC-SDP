#!/bin/bash

echo "🧪 Testing S3 Persistence"

# Clean up
docker-compose down -v 2>/dev/null
rm -rf localstack_data
mkdir -p localstack_data

echo "1. Starting LocalStack..."
docker-compose up -d

echo "2. Waiting for health..."
sleep 20

echo "3. Creating test data..."
aws --endpoint-url=http://localhost:4566 s3 mb s3://my-persistent-bucket --region us-east-1
echo "This data should persist" > test-file.txt
aws --endpoint-url=http://localhost:4566 s3 cp test-file.txt s3://my-persistent-bucket/

echo "4. Verifying initial data..."
aws --endpoint-url=http://localhost:4566 s3 ls s3://my-persistent-bucket/

echo "5. Checking what's in the mounted directory..."
ls -la localstack_data/
find localstack_data -type f | head -10

echo "6. Stopping container (waiting for graceful shutdown)..."
docker-compose stop
sleep 10

echo "7. Starting container again..."
docker-compose up -d
sleep 20

echo "8. Testing persistence..."
if aws --endpoint-url=http://localhost:4566 s3 ls s3://my-persistent-bucket/ 2>/dev/null; then
    echo "✅ SUCCESS: Data persisted!"
    echo "Downloading file to verify..."
    aws --endpoint-url=http://localhost:4566 s3 cp s3://my-persistent-bucket/test-file.txt downloaded.txt
    echo "File content:"
    cat downloaded.txt
    rm downloaded.txt
else
    echo "❌ FAILED: Data not persisted"
    echo "Debug info:"
    docker-compose logs --tail=30
    echo "Contents of localstack_data:"
    find localstack_data -type f | head -20
fi

# Cleanup
rm -f test-file.txt