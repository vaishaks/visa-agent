#!/usr/bin/env python3
"""
Script to check each downloaded visa image for "No Slots Available" text using OCR.
"""

import os
from pathlib import Path
from PIL import Image
import pytesseract


def check_image_for_text(image_path, search_text="No Slots Available"):
    """
    Load an image and check if the search text is present using OCR.
    
    Args:
        image_path: Path to the image file
        search_text: Text to search for (default: "No Slots Available")
    
    Returns:
        bool: True if text is found, False otherwise
    """
    try:
        # Load the image
        img = Image.open(image_path)
        
        # Extract text using OCR
        extracted_text = pytesseract.image_to_string(img)
        
        # Check if search text is present (case-insensitive)
        if search_text.lower() in extracted_text.lower():
            return True, extracted_text
        return False, extracted_text
        
    except Exception as e:
        print(f"Error processing {image_path}: {e}")
        return False, None


def main():
    """Main function to check all images in the visa_images directory."""
    image_dir = Path("visa_images")
    
    if not image_dir.exists():
        print(f"Directory '{image_dir}' does not exist.")
        return
    
    # Get all image files
    image_files = sorted([f for f in image_dir.iterdir() if f.is_file() and f.suffix.lower() in ['.png', '.jpg', '.jpeg']])
    
    if not image_files:
        print(f"No image files found in '{image_dir}' directory.")
        return
    
    print(f"Checking {len(image_files)} image(s) for 'No Slots Available'...\n")
    
    found_count = 0
    for image_path in image_files:
        found, extracted_text = check_image_for_text(image_path)
        
        if found:
            found_count += 1
            print(f"✓ FOUND in: {image_path.name}")
            print(f"  Location: {image_path}")
            print()
        else:
            print(f"✗ Not found in: {image_path.name}")
    
    print(f"\nSummary: Found 'No Slots Available' in {found_count} out of {len(image_files)} image(s).")


if __name__ == "__main__":
    main()

