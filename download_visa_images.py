#!/usr/bin/env python3
"""
Script to fetch visa slot data and download all images from the response.
"""

import json
import os
import requests
from urllib.parse import urlparse, unquote
from pathlib import Path


def fetch_visa_data():
    """Make the API request and return the JSON response."""
    url = "https://app.checkvisaslots.com/retrieve/v1"
    
    headers = {
        "accept": "*/*",
        "accept-language": "en-US,en;q=0.9",
        "origin": "https://checkvisaslots.com",
        "priority": "u=1, i",
        "referer": "https://checkvisaslots.com/",
        "sec-ch-ua": '"Chromium";v="142", "Google Chrome";v="142", "Not_A Brand";v="99"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36",
        "x-api-key": "<YOUR_API_KEY>"
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data: {e}")
        return None


def sanitize_filename(filename):
    """Sanitize filename by removing invalid characters."""
    # Replace spaces and invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename


def download_image(img_url, output_dir, visa_location, createdon):
    """Download an image from the given URL."""
    try:
        response = requests.get(img_url, stream=True, timeout=30)
        response.raise_for_status()
        
        # Extract file extension from URL or Content-Type
        parsed_url = urlparse(img_url)
        path = unquote(parsed_url.path)
        
        # Get extension from path
        ext = os.path.splitext(path)[1] or '.png'
        
        # Create filename from visa_location and createdon
        # Format: LOCATION_TIMESTAMP.ext
        timestamp = createdon.replace(' ', '_').replace(':', '-').replace(',', '')
        safe_location = sanitize_filename(visa_location)
        filename = f"{safe_location}_{timestamp}{ext}"
        filepath = os.path.join(output_dir, filename)
        
        # Download the image
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        print(f"Downloaded: {filename}")
        return filepath
    except requests.exceptions.RequestException as e:
        print(f"Error downloading {img_url}: {e}")
        return None


def main():
    """Main function to fetch data and download images."""
    # Create output directory
    output_dir = Path("visa_images")
    output_dir.mkdir(exist_ok=True)
    
    print("Fetching visa slot data...")
    data = fetch_visa_data()
    
    if data is None:
        print("Failed to fetch data. Exiting.")
        return
    
    print(f"Received {len(data)} entries")
    print("\nParsed data:")
    print(json.dumps(data, indent=2))
    
    print(f"\nDownloading {len(data)} images to '{output_dir}' directory...")
    
    downloaded_count = 0
    for entry in data:
        img_url = entry.get("img_url")
        visa_location = entry.get("visa_location", "unknown")
        createdon = entry.get("createdon", "unknown")
        
        if img_url:
            result = download_image(img_url, output_dir, visa_location, createdon)
            if result:
                downloaded_count += 1
    
    print(f"\nDownloaded {downloaded_count} out of {len(data)} images.")


if __name__ == "__main__":
    main()

