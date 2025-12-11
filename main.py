#!/usr/bin/env python3
"""
Main script to continuously fetch visa slot images and clean up old files.
"""

import time
import os
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from PIL import Image, ImageFilter, ImageEnhance, ImageOps
import pytesseract
import numpy as np
from download_visa_images import fetch_visa_data, download_image


def delete_old_images(output_dir, max_age_minutes=5):
    """Delete images older than max_age_minutes."""
    output_path = Path(output_dir)
    if not output_path.exists():
        return 0
    
    cutoff_time = datetime.now() - timedelta(minutes=max_age_minutes)
    deleted_count = 0
    
    for file_path in output_path.glob("*"):
        if file_path.is_file():
            # Get file modification time
            file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
            
            if file_mtime < cutoff_time:
                try:
                    file_path.unlink()
                    print(f"Deleted old image: {file_path.name}")
                    deleted_count += 1
                except OSError as e:
                    print(f"Error deleting {file_path.name}: {e}")
    
    return deleted_count


def preprocess_image_for_ocr(img, strategy='default'):
    """
    Apply different preprocessing strategies to enhance image for OCR.
    
    Args:
        img: PIL Image (grayscale)
        strategy: Preprocessing strategy ('default', 'aggressive', 'conservative', 'threshold_otsu', 'edge_enhance')
    
    Returns:
        PIL Image: Preprocessed image
    """
    original_size = img.size
    img = img.copy()
    
    # Scale up 2x for all strategies
    img = img.resize((original_size[0] * 2, original_size[1] * 2), Image.LANCZOS)
    
    if strategy == 'default':
        # Sharpening + contrast enhancement
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=150, threshold=3))
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(1.2)
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(3.0)
        img = ImageOps.equalize(img)
        img_array = np.array(img)
        threshold_value = int(np.mean(img_array))
        binary = np.where(img_array < threshold_value, 0, 255).astype(np.uint8)
        img = Image.fromarray(binary)
        img = img.filter(ImageFilter.SHARPEN)
        
    elif strategy == 'aggressive':
        # More aggressive contrast and brightness
        img = img.filter(ImageFilter.UnsharpMask(radius=1.5, percent=200, threshold=2))
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(1.5)
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(4.5)
        img = ImageOps.equalize(img)
        img_array = np.array(img)
        # Use percentile-based threshold (more aggressive for grey text)
        threshold_value = int(np.percentile(img_array, 60))
        binary = np.where(img_array < threshold_value, 0, 255).astype(np.uint8)
        img = Image.fromarray(binary)
        img = img.filter(ImageFilter.SHARPEN)
        
    elif strategy == 'conservative':
        # Gentler approach - might work if text is already somewhat visible
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=120, threshold=3))
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(1.1)
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(2.5)
        img = ImageOps.autocontrast(img, cutoff=2)
        img_array = np.array(img)
        threshold_value = int(np.percentile(img_array, 45))
        binary = np.where(img_array < threshold_value, 0, 255).astype(np.uint8)
        img = Image.fromarray(binary)
        
    elif strategy == 'threshold_otsu':
        # Use proper Otsu's method approximation
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=150, threshold=3))
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(3.5)
        img_array = np.array(img)
        # Otsu's method: find threshold that minimizes intra-class variance
        hist, bins = np.histogram(img_array.flatten(), bins=256, range=[0, 256])
        hist = hist.astype(float)
        # Calculate probabilities
        prob = hist / hist.sum()
        # Find optimal threshold
        variance = []
        for t in range(256):
            w0 = prob[:t].sum()
            w1 = prob[t:].sum()
            if w0 == 0 or w1 == 0:
                variance.append(float('inf'))
                continue
            m0 = np.sum(np.arange(t) * prob[:t]) / w0 if w0 > 0 else 0
            m1 = np.sum(np.arange(t, 256) * prob[t:]) / w1 if w1 > 0 else 0
            variance.append(w0 * w1 * ((m0 - m1) ** 2))
        optimal_threshold = np.argmax(variance)
        binary = np.where(img_array < optimal_threshold, 0, 255).astype(np.uint8)
        img = Image.fromarray(binary)
        img = img.filter(ImageFilter.SHARPEN)
        
    elif strategy == 'edge_enhance':
        # Focus on edge enhancement
        img = img.filter(ImageFilter.EDGE_ENHANCE_MORE)
        img = img.filter(ImageFilter.UnsharpMask(radius=1, percent=180, threshold=2))
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(1.3)
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(3.5)
        img = ImageOps.equalize(img)
        img_array = np.array(img)
        threshold_value = int(np.percentile(img_array, 55))
        binary = np.where(img_array < threshold_value, 0, 255).astype(np.uint8)
        img = Image.fromarray(binary)
        img = img.filter(ImageFilter.SHARPEN)
    
    return img


def play_loud_sound():
    """
    Play a very loud sound to alert the user.
    Uses macOS system sounds at maximum volume.
    """
    try:
        # Use afplay to play a loud system sound at maximum volume
        # Play multiple times for extra loudness
        sound_file = "/System/Library/Sounds/Glass.aiff"
        if os.path.exists(sound_file):
            # Play the sound 30 times for extra loudness
            for _ in range(30):
                subprocess.run(
                    ["afplay", sound_file],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                time.sleep(0.1)  # Small delay between plays
        else:
            # Fallback: use system beep
            os.system('osascript -e "set volume output volume 100"')
            for _ in range(3):
                print("\a", end="", flush=True)  # System beep
                time.sleep(0.1)
    except Exception as e:
        print(f"Error playing sound: {e}")
        # Fallback to simple beep
        for _ in range(3):
            print("\a", end="", flush=True)
            time.sleep(0.1)


def check_image_for_text(image_path, search_text="No Slots Available"):
    """
    Load an image and check if the search text is present using OCR.
    Uses multiple preprocessing strategies and OCR configurations for robustness.
    
    Args:
        image_path: Path to the image file
        search_text: Text to search for (default: "No Slots Available")
    
    Returns:
        bool: True if text is found, False otherwise
    """
    try:
        # Load and convert to grayscale
        img = Image.open(image_path)
        img_gray = img.convert('L')
        
        # Try multiple preprocessing strategies
        strategies = ['default', 'aggressive', 'conservative', 'threshold_otsu', 'edge_enhance']
        
        # Try multiple OCR configurations
        ocr_configs = [
            r'--oem 3 --psm 6',  # Uniform block of text
            r'--oem 3 --psm 11',  # Sparse text
            r'--oem 3 --psm 12',  # OSD sparse text
            r'--oem 3 --psm 13',  # Raw line
            r'--oem 3 --psm 8',   # Single word
        ]
        
        search_text_lower = search_text.lower()
        
        # Try each strategy with each OCR config
        for strategy in strategies:
            try:
                processed_img = preprocess_image_for_ocr(img_gray, strategy)
                
                for config in ocr_configs:
                    try:
                        extracted_text = pytesseract.image_to_string(processed_img, config=config)
                        if search_text_lower in extracted_text.lower():
                            return True
                    except Exception:
                        continue
            except Exception:
                continue
        
        # If all strategies failed, return False
        return False
        
    except Exception as e:
        print(f"Error processing {image_path}: {e}")
        return False


def run_download_cycle(output_dir):
    """Run a single download cycle."""
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting download cycle...")
    
    # Delete old images first
    deleted = delete_old_images(output_dir, max_age_minutes=1)
    if deleted > 0:
        print(f"Cleaned up {deleted} old image(s)")
    
    # Fetch and download new images
    data = fetch_visa_data()
    
    if data is None:
        print("Failed to fetch data. Skipping this cycle.")
        return
    
    print(f"Received {len(data)} entries")
    
    downloaded_count = 0
    downloaded_images = []
    
    for entry in data:
        img_url = entry.get("img_url")
        visa_location = entry.get("visa_location", "unknown")
        createdon = entry.get("createdon", "unknown")
        
        if img_url:
            result = download_image(img_url, output_dir, visa_location, createdon)
            if result:
                downloaded_count += 1
                downloaded_images.append(Path(result))
    
    print(f"Downloaded {downloaded_count} out of {len(data)} images.")
    
    # Check each downloaded image for "No Slots Available"
    if downloaded_images:
        print("\nChecking downloaded images for 'No Slots Available'...")
        is_found = False
        for image_path in downloaded_images:
            if check_image_for_text(image_path):
                print(f"⚠️  'No Slots Available' FOUND in: {image_path.name}")
            else:
                print(f"✓ No slots message not found in: {image_path.name}")
                is_found = True
        if is_found:
            print(f"🔊 Playing loud alert sound...")
            play_loud_sound()
            raise Exception("Slots found. Exiting...")  
    


def main():
    """Main function to run the download loop."""
    output_dir = Path("visa_images")
    output_dir.mkdir(exist_ok=True)
    
    print("Starting visa agent - running in continuous loop...")
    print("Images older than 5 minutes will be automatically deleted.")
    print("Press Ctrl+C to stop.\n")
    
    try:
        while True:
            run_download_cycle(output_dir)
            
            # Wait before next cycle (adjust interval as needed)
            print("\nWaiting 60 seconds before next cycle...")
            time.sleep(60)
            
    except KeyboardInterrupt:
        print("\n\nStopped by user. Exiting.")


if __name__ == "__main__":
    main()
