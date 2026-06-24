import asyncio
from app.services.common.s3_service.s3_service_class import S3Service
from app.config.env import CLOUD_STORAGE_BUCKET


async def test_upload_from_url():
    """
    Test uploading a file from URL to S3.
    """
    print("\n" + "=" * 70)
    print(" S3 UPLOAD FROM URL - TEST")
    print("=" * 70)
    
    # Test data
    test_url = "https://picsum.photos/200/300"
    test_filename = "test_image_upload.jpg"
    
    print(f"\nTest Configuration:")
    print(f"  - Source URL: {test_url}")
    print(f"  - S3 Bucket: {CLOUD_STORAGE_BUCKET}")
    print(f"  - Filename: {test_filename}")
    print("\n" + "-" * 70)
    
    try:
        # Initialize S3 Service
        print("\n[1/3] Initializing S3 Service...")
        s3_service = S3Service()
        print("      ✓ S3 Service ready")
        
        # Upload file from URL
        print(f"\n[2/3] Uploading file from URL...")
        result = await s3_service.upload_file_from_url(test_url, test_filename)
        
        print(f"      ✓ Upload successful")
        print(f"      ✓ S3 Key: {result['key']}")
        print(f"      ✓ File Size: {result['size']} bytes")
        
        # Generate presigned URL
        print(f"\n[3/3] Generating presigned URL...")
        presigned_url = s3_service.generate_presigned_url(
            CLOUD_STORAGE_BUCKET,
            test_filename,
            expires=300
        )
        print(f"      ✓ URL generated (expires in 5 minutes)")
        print(f"\n      Access URL:\n      {presigned_url}")
        
        # Success summary
        print("\n" + "=" * 70)
        print(" ✓ TEST PASSED - All operations completed successfully!")
        print("=" * 70 + "\n")
        
        return True
        
    except Exception as e:
        print("\n" + "=" * 70)
        print(f" ✗ TEST FAILED")
        print("=" * 70)
        print(f"\nError: {str(e)}\n")
        return False


async def test_custom_url():
    """
    Test uploading a file from custom URL provided by user.
    """
    print("\n" + "=" * 70)
    print(" S3 UPLOAD FROM CUSTOM URL - TEST")
    print("=" * 70)
    
    # Get user input
    print("\nEnter upload details:")
    file_url = input("  File URL: ").strip()
    filename = input("  S3 Filename: ").strip()
    
    if not file_url or not filename:
        print("\n✗ Error: Both URL and filename are required!\n")
        return False
    
    print("\n" + "-" * 70)
    
    try:
        # Initialize and upload
        print("\n[1/2] Uploading file from URL...")
        s3_service = S3Service()
        result = await s3_service.upload_file_from_url(file_url, filename)
        
        print(f"      ✓ Upload successful")
        print(f"      ✓ S3 Key: {result['key']}")
        print(f"      ✓ File Size: {result['size']} bytes")
        
        # Generate presigned URL
        print(f"\n[2/2] Generating presigned URL...")
        presigned_url = s3_service.generate_presigned_url(
            CLOUD_STORAGE_BUCKET,
            filename,
            expires=300
        )
        print(f"      ✓ URL generated")
        print(f"\n      Access URL:\n      {presigned_url}")
        
        # Success summary
        print("\n" + "=" * 70)
        print(" ✓ TEST PASSED - Upload completed successfully!")
        print("=" * 70 + "\n")
        
        return True
        
    except Exception as e:
        print("\n" + "=" * 70)
        print(f" ✗ TEST FAILED")
        print("=" * 70)
        print(f"\nError: {str(e)}\n")
        return False


async def run_all_tests():
    """
    Run all test cases sequentially.
    """
    print("\n" + "=" * 70)
    print(" RUNNING ALL TESTS")
    print("=" * 70)
    
    results = []
    
    # Test 1: Automatic test
    result1 = await test_upload_from_url()
    results.append(("Automatic URL Upload", result1))
    
    # Test 2: Custom URL test
    result2 = await test_custom_url()
    results.append(("Custom URL Upload", result2))
    
    # Summary
    print("\n" + "=" * 70)
    print(" TEST SUMMARY")
    print("=" * 70)
    for test_name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"  {test_name}: {status}")
    print("=" * 70 + "\n")


def main():
    """
    Main entry point for test suite.
    """
    print("\n" + "=" * 70)
    print(" S3 FILE UPLOAD FROM URL - TEST SUITE")
    print("=" * 70)
    print("\nChoose a test mode:")
    print("  1. Automatic test (uses sample image URL)")
    print("  2. Custom URL test (enter your own URL)")
    print("  3. Run all tests")
    print("  0. Exit")
    
    choice = input("\nEnter your choice (0-3): ").strip()
    
    if choice == "1":
        asyncio.run(test_upload_from_url())
    elif choice == "2":
        asyncio.run(test_custom_url())
    elif choice == "3":
        asyncio.run(run_all_tests())
    elif choice == "0":
        print("\nExiting...\n")
    else:
        print("\n✗ Invalid choice! Please select 0-3.\n")


if __name__ == "__main__":
    main()
