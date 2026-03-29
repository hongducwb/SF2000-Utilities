import os
import sys

# Configuration
# Configuration (Set automatically if run from the SD root or folder containing 'sdcard')
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# Search for the SD card directory
def find_sdcard_root():
    # Priority 1: Current directory (running from the SD root itself)
    if os.path.exists(os.path.join(SCRIPT_DIR, "cores")):
        return SCRIPT_DIR
    # Priority 2: Subfolder named 'sdcard' (common in FrogUI downloads)
    if os.path.exists(os.path.join(SCRIPT_DIR, "sdcard", "cores")):
        return os.path.join(SCRIPT_DIR, "sdcard")
    # Priority 3: Parent/Child logic
    return SCRIPT_DIR

SD_ROOT = find_sdcard_root()
CORES_DIR = os.path.join(SD_ROOT, "cores")
OLD_PATTERN = b"/mnt/sda1/%s_screenshot_%d.bmp"
OLD_PATTERN_ALT = b"%s_screenshot_%d.bmp"

def patch_core(platform):
    core_path = os.path.join(CORES_DIR, platform, "core_87000000")
    if not os.path.exists(core_path):
        return False, "Not found"

    with open(core_path, "rb") as f:
        data = f.read()

    # Search for the string
    index = data.find(OLD_PATTERN)
    if index == -1:
        # Try finding the shorter version just in case
        index = data.find(OLD_PATTERN_ALT)
        if index == -1:
            return False, "Pattern not found"
        target_len = len(OLD_PATTERN_ALT)
    else:
        target_len = len(OLD_PATTERN)

    # 30 bytes is the usual constant length for this string in multicore
    # We should detect the actual null-terminated length or assume 30
    actual_len = 30 
    
    # Construct new path: /mnt/sda1/ROMS/{platform}/%s.bmp
    new_path = f"/mnt/sda1/ROMS/{platform}/%s.bmp"
    
    # Check length
    if len(new_path) >= actual_len:
        # Try relative path if absolute is too long
        new_path = f"ROMS/{platform}/%s.bmp"
        if len(new_path) >= actual_len:
             # Last resort: put in ROMS root if the platform name is unusually long
             new_path = f"/mnt/sda1/ROMS/%s.bmp"

    # Pad with nulls
    patch_bytes = new_path.encode('ascii')
    patch_bytes += b"\x00" * (actual_len - len(patch_bytes))
    
    # Verify we aren't length-breaking
    if len(patch_bytes) > actual_len:
        return False, f"Replacement too long ({len(patch_bytes)} bytes)"

    # Apply patch
    new_data = data[:index] + patch_bytes[:actual_len] + data[index + actual_len:]
    
    with open(core_path, "wb") as f:
        f.write(new_data)
        
    return True, f"Patched to: {new_path}"

def main():
    print(f"--- SF2000 Core Screenshot Patcher ---")
    
    if not os.path.exists(CORES_DIR):
        print(f"Error: Could not find 'cores' folder at {CORES_DIR}")
        print("Please place this script where the 'sdcard' or 'cores' folder is located.")
        return

    platforms = [d for d in os.listdir(CORES_DIR) if os.path.isdir(os.path.join(CORES_DIR, d))]
    print(f"Found {len(platforms)} platforms. Starting patch...")
    
    success_count = 0
    fail_count = 0
    
    for p in platforms:
        if p.lower() in ["config", "js2000", "resources"]: continue
        ok, msg = patch_core(p)
        if ok:
            print(f"[{p}] {msg}")
            success_count += 1
        else:
            # We don't report "Not found" as error, just silent skip
            if msg == "Not found": continue
            print(f"[{p}] Skip: {msg}")
            fail_count += 1
            
    print(f"\nDone! Success: {success_count}, Failed/Skipped: {fail_count}")
    print("Screenshots will now save to ROM folders (e.g., /ROMS/gba/turtle.bmp)")


if __name__ == "__main__":
    main()
