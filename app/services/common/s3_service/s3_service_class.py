from botocore.exceptions import ClientError
import boto3
import requests
from io import BytesIO
from app.config.env import CLOUD_STORAGE_ACCESS_KEY_ID, CLOUD_STORAGE_SECRET_ACCESS_KEY, CLOUD_STORAGE_REGION, CLOUD_STORAGE_BUCKET



class S3Service:
    """Service class for handling S3 operations."""
    
    s3_client = boto3.client(
        "s3",
        aws_access_key_id=CLOUD_STORAGE_ACCESS_KEY_ID,
        aws_secret_access_key=CLOUD_STORAGE_SECRET_ACCESS_KEY,
        region_name=CLOUD_STORAGE_REGION
    )

    def __init__(self, s3_client=s3_client):
        self.s3_client = s3_client
        
    async def upload_file_from_url(self, file_url, name):
        """
        Upload a file from a URL to S3.
        Downloads the file from the provided URL and uploads it to S3.
        
        Args:
            file_url (str): The URL of the file to download
            name (str): The name/key for the file in S3
        
        Returns:
            dict: Success message and S3 key
        """
        try:
            # Download file from URL
            response = requests.get(file_url, timeout=10)
            response.raise_for_status()
            
            # Convert to BytesIO stream
            file_stream = BytesIO(response.content)
            file_size = len(response.content)
            file_type = response.headers.get('Content-Type', 'application/octet-stream')
            
            # Upload to S3 with public read access
            self.s3_client.upload_fileobj(
                file_stream,
                CLOUD_STORAGE_BUCKET,
                name,
                ExtraArgs={
                    "ContentType": file_type,
                    "ContentDisposition": "inline",
                    "ACL": "public-read"  # Make publicly accessible
                }
            )
            
            # Generate public URL (never expires)
            public_url = f"https://{CLOUD_STORAGE_BUCKET}.s3.{CLOUD_STORAGE_REGION}.amazonaws.com/{name}"
            
            return {
                "message": "Upload successful",
                "key": name,
                "size": file_size,
                "url": public_url
            }
        except requests.RequestException as e:
            raise Exception(f"Error downloading file from URL: {e}")
        except ClientError as e:
            raise Exception(f"S3 Upload Error: {e}")

    async def upload_file(self, file, bucket=CLOUD_STORAGE_BUCKET, object_name=None):
        """
        Upload FastAPI UploadFile to S3
        """
        if object_name is None:
            object_name = file.filename

        try:
            self.s3_client.upload_fileobj(
                file.file,   # IMPORTANT: use file.file
                bucket,
                object_name,
                ExtraArgs={
                    "ContentType": file.content_type,
                    "ACL": "public-read"  # Make publicly accessible
                }
            )
            
            # Generate public URL (never expires)
            public_url = self.get_public_url(bucket, object_name)
            
            return {
                "message": "Upload successful",
                "key": object_name,
                "url": public_url
            }

        except ClientError as e:
            raise Exception(f"S3 Upload Error: {e}")

    def download_file(self, bucket, object_name, file_name):
        try:
            self.s3_client.download_file(bucket, object_name, file_name)
            return {"message": "Download successful"}
        except ClientError as e:
            raise Exception(f"S3 Download Error: {e}")

    def delete_file(self, bucket, object_name):
        try:
            self.s3_client.delete_object(Bucket=bucket, Key=object_name)
            return {"message": "Delete successful"}
        except ClientError as e:
            raise Exception(f"S3 Delete Error: {e}")

    def generate_presigned_url(self, bucket, object_name, expires=604800):
        try:
            url = self.s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": object_name},
                ExpiresIn=expires  # Default 7 days (max allowed)
            )
            return url
        except ClientError as e:
            raise Exception(f"Presigned URL Error: {e}")
    def delete_folder(self, bucket, folder_name):
        try:
            # List all objects in the folder
            response = self.s3_client.list_objects_v2(Bucket=bucket, Prefix=folder_name)
            if "Contents" in response:
                objects_to_delete = [{"Key": obj["Key"]} for obj in response["Contents"]]
                # Delete all objects in the folder
                self.s3_client.delete_objects(Bucket=bucket, Delete={"Objects": objects_to_delete})
            return {"message": "Folder delete successful"}
        except ClientError as e:
            raise Exception(f"S3 Folder Delete Error: {e}")
    def get_public_url(self, bucket, object_name):
        return f"https://{bucket}.s3.{CLOUD_STORAGE_REGION}.amazonaws.com/{object_name}"
    