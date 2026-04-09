from backend.config import get_bucket_name

async def delete_images(s3_client, object_key: str) -> None:
    """ 
    Deletes an image from s3
    """
    try:
        await s3_client.delete_object(Bucket=get_bucket_name(), Key=object_key)
    except Exception as e:
        raise Exception(f"Failed to delete image with key {object_key} from S3: {str(e)}")
