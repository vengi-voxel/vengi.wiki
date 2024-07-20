#!/usr/bin/env python3

import os
import re
import logging
import argparse
from datetime import datetime
from PIL import Image

# ==========================
# Configuration
# ==========================
DATE_SUFFIX_REGEX = re.compile(r"_(\d{4}-\d{2}-\d{2})$")  # Matches _YYYY-MM-DD
MONTH_YEAR_REGEX = re.compile(r"_(\d{2}_\d{4})$")  # Matches _MM_YYYY
LOG_FILE = "rename_png_with_date.log"

# Logging configuration
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
console = logging.StreamHandler()
console.setLevel(logging.INFO)
formatter = logging.Formatter("%(message)s")
console.setFormatter(formatter)
logging.getLogger("").addHandler(console)

GERMAN_MONTHS = {
    "Jan": 1, "Feb": 2, "Mär": 3, "Apr": 4, "Mai": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Okt": 10, "Nov": 11, "Dez": 12
}

def parse_gnome_creation_time(ctime_str):
    """
    Parse GNOME Screenshot 'Creation Time' like:
    'Mi 19 Mär 2025 22:29:18 CET'
    Returns a YYYY-MM-DD string.
    """
    try:
        parts = ctime_str.split()
        if len(parts) < 5:
            return None
        # parts: [weekday, day, month, year, time, tz]
        day = int(parts[1])
        month = GERMAN_MONTHS.get(parts[2])
        year = int(parts[3])
        if month is None:
            return None
        return datetime(year, month, day).strftime("%Y-%m-%d")
    except Exception:
        return None

def get_png_creation_date(filepath):
    """
    Attempt to extract the creation date from PNG metadata.
    Returns the date in YYYY-MM-DD format if available, otherwise None.
    """
    try:
        with Image.open(filepath) as img:
            metadata = img.info
            if not metadata:
                logging.warning(f"No metadata found for {filepath}")
                return None
            if "Creation Time" in metadata:
                dt = parse_gnome_creation_time(metadata["Creation Time"])
                if dt:
                    return dt

            for key in ["Creation Time", "creation_time", "date:create", "date:modify"]:
                if key in metadata:
                    try:
                        dt = datetime.fromisoformat(metadata[key].replace("Z", "+00:00"))
                        return dt.strftime("%Y-%m-%d")
                    except ValueError:
                        try:
                            dt = datetime.strptime(metadata[key], "%Y-%m-%dT%H:%M:%S")
                            return dt.strftime("%Y-%m-%d")
                        except:
                            pass
    except Exception as e:
        logging.warning(f"Error reading {filepath}: {e}")
    return None

def clean_filename(basename):
    """
    Remove any month_year patterns (MM_YYYY) from the filename.
    Example: 'photo_08_2023' -> 'photo'
    """
    cleaned = MONTH_YEAR_REGEX.sub("", basename)
    return cleaned.rstrip("_")  # Remove trailing underscore if present

def process_file(filepath, dry_run=False):
    """
    Check and rename a PNG file if necessary.
    Adds the date at the end of the filename in format _YYYY-MM-DD.
    """
    filename = os.path.basename(filepath)
    dirpath = os.path.dirname(filepath)
    basename = filename[:-4]  # remove .png

    # Remove any mm_YYYY pattern from the name
    basename = clean_filename(basename)

    file_date = get_png_creation_date(filepath)

    if not file_date:
        logging.info(f"No creation date found for {filename}, skipping...")
        return

    # Check if filename already ends with a proper date
    match = DATE_SUFFIX_REGEX.search(basename)
    if match:
        existing_date = match.group(1)
        if existing_date == file_date:
            logging.info(f"{filename} already has the correct date, skipping...")
        else:
            logging.info(f"{filename} has a different date ({existing_date}), skipping...")
        return

    # New name
    newname = f"{basename}_{file_date}.png"
    newpath = os.path.join(dirpath, newname)

    if not os.path.exists(newpath):
        if dry_run:
            logging.info(f"[DRY RUN] Would rename: {filename} -> {newname}")
        else:
            os.rename(filepath, newpath)
            logging.info(f"Renamed: {filename} -> {newname}")
    else:
        logging.warning(f"Target name {newname} already exists, skipping...")

def walk_directory(start_dir, dry_run=False):
    """
    Recursively walk through all subdirectories and process PNG files.
    """
    for root, dirs, files in os.walk(start_dir):
        for file in files:
            if file.lower().endswith(".png"):
                process_file(os.path.join(root, file), dry_run=dry_run)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Rename PNG files by adding creation date in YYYY-MM-DD format.")
    parser.add_argument("directory", nargs="?", default=".", help="Starting directory (default: current directory)")
    parser.add_argument("--dry-run", action="store_true", help="Simulate renaming without making changes")
    args = parser.parse_args()

    logging.info("Starting processing...")
    if args.dry_run:
        logging.info("Dry run mode enabled. No files will be renamed.")
    walk_directory(args.directory, dry_run=args.dry_run)
    logging.info("Done!")
