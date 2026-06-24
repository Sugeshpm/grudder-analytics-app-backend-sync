import sys
import requests
import boto3
import tempfile
import cv2
import os
import shutil
from urllib.parse import urlparse
from io import BytesIO
from PIL import Image
import imagehash
from app.config.env import CLOUD_STORAGE_ACCESS_KEY_ID, CLOUD_STORAGE_SECRET_ACCESS_KEY, CLOUD_STORAGE_REGION

# Setup S3 client
s3_client = boto3.client(
    "s3",
    aws_access_key_id=CLOUD_STORAGE_ACCESS_KEY_ID,
    aws_secret_access_key=CLOUD_STORAGE_SECRET_ACCESS_KEY,
    region_name=CLOUD_STORAGE_REGION
)

def get_frame_from_video(video_path):
    """
    Extracts the middle frame from a video file.
    """
    try:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return None
        
        # Get total frame count
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Set to middle frame
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_count // 2)
        
        ret, frame = cap.read()
        cap.release()
        
        if ret:
            # Convert BGR (OpenCV) to RGB (PIL)
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            return Image.fromarray(frame_rgb)
        return None
    except Exception as e:
        print(f"Error extracting frame from video: {e}")
        return None

def download_to_temp_file(content_stream, suffix=".mp4"):
    """
    Writes BytesIO or content stream to a temporary file.
    Returns path to temp file.
    """
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tfile:
        tfile.write(content_stream.read())
        return tfile.name

def get_media_from_s3(bucket, key):
    try:
        response = s3_client.get_object(Bucket=bucket, Key=key)
        content_type = response.get('ContentType', '')
        body = response['Body']
        
        # Check if video based on content type or extension
        is_video = 'video' in content_type or key.lower().endswith(('.mp4', '.mov', '.avi', '.mkv'))
        
        if is_video:
            print(f"Detected video: {key}. Downloading to temp file...")
            temp_path = download_to_temp_file(body, suffix=os.path.splitext(key)[1])
            image = get_frame_from_video(temp_path)
            os.unlink(temp_path) # Clean up temp file
            return image
        else:
            val = body.read()
            return Image.open(BytesIO(val))
            
    except Exception as e:
        print(f"Error downloading from S3 {bucket}/{key}: {e}")
        return None

def get_media_from_url(url):
    parsed = urlparse(url)
    if parsed.scheme == 's3':
        return get_media_from_s3(parsed.netloc, parsed.path.lstrip('/'))
    
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        content_type = response.headers.get('Content-Type', '')
        is_video = 'video' in content_type or parsed.path.lower().endswith(('.mp4', '.mov', '.avi', '.mkv'))

        if is_video:
            print(f"Detected video from URL. Downloading to temp file...")
            # Use raw stream for temp file
            # Create a true temp file on disk
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tfile:
                for chunk in response.iter_content(chunk_size=8192):
                     tfile.write(chunk)
                tfile_path = tfile.name
            
            image = get_frame_from_video(tfile_path)
            os.unlink(tfile_path)
            return image
        else:
            return Image.open(BytesIO(response.content))
            
    except Exception as e:
        print(f"Error downloading or opening media from {url}: {e}")
        return None

def calculate_phash(image):
    if image:
        return imagehash.phash(image)
    return None

def main():
    # Example video or image URLs
    url1 = "https://ga-prototype-dev-assets.s3.us-east-2.amazonaws.com/69943b9e845380e335006acf/videos/1603386407311122.mp4"
    url2 = "https://ga-prototype-dev-assets.s3.us-east-2.amazonaws.com/69943b9e845380e335006acf/videos/2309906956178265.mp4"
    
    if len(sys.argv) > 2:
        url1 = sys.argv[1]
        url2 = sys.argv[2]
    
    print(f"Processing URL 1: {url1}")
    image1 = get_media_from_url(url1)
    phash1 = calculate_phash(image1)

    print(f"Processing URL 2: {url2}")
    image2 = get_media_from_url(url2)
    phash2 = calculate_phash(image2)    

    if phash1 and phash2:
        print(f"\npHash for Image 1: {phash1}")
        print(f"pHash for Image 2: {phash2}")
        
        # Calculate hamming distance
        distance = phash1 - phash2
        print(f"Hamming Distance: {distance}")
        
        # Similarity threshold (commonly <= 5 for similar images)
        if distance <= 5:
            print("Images are VERY similar.")
        elif distance <= 10:
             print("Images are somewhat similar.")
        else:
            print("Images are different.")
    else:
        print("Could not calculate pHash for one or both images.")

if __name__ == "__main__":
    main()
