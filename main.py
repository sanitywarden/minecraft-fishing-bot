import random
import time
import cv2
import numpy
import mss
import yaml
import platform
import numpy as np
import pyautogui

# Get the operating system
# Windows: 'Windows'
# Linux:   'Linux'
# macOS:   'Darwin'
def os():
    return platform.system()

# System specific libraries
# Windows clicking is done with Windows system API
if os() == "Windows":
    import win32api
    import win32con
    import ctypes
    import keyboard

# macOS clicking is done with native Quartz framework
elif os() == "Darwin":
    import Quartz.CoreGraphics as CG

# Attempt to load the config.yaml file in the project folder
# Returns the config or None
def load_yaml_settings():
    try:
        with open('./config.yaml', 'r') as file:
            config = yaml.safe_load(file)
            return config 
    except:
        return None
    return None

# Attempt to load the version.txt file in the project folder
# Returns version or error string
def load_version(): 
    try:
        with open('./version.txt', 'r') as file:
            version = file.read()
            return version
    except:
        return "error reading version.txt file"
    return "version.txt file not found"

config = load_yaml_settings()
if config is None:
    print_with_time("Roblox bloxburg fishing bot requires the 'config.yaml' file but it doesn't exist")
    exit(1)

debug_mode               = int(config['debug_mode'])
start_script_countdown_s = int(config['start_script_countdown_s'])
quit_script_hotkey       = config['quit_script_hotkey']
pause_script_hotkey      = config['pause_script_hotkey']
catch_fish_click_min_s   = float(config['catch_fish_click_min_s'])
catch_fish_click_max_s   = float(config['catch_fish_click_max_s'])

# macOS with it's Retina screen has some shenanigans going on
# and when detecting stuff on screen it's required to adjust scale
# because of that 
def get_screenshot_scale():
    with mss.mss() as screenshot:
        monitor = screenshot.monitors[1]

        test_image = np.array(screenshot.grab(monitor))
        scale = test_image.shape[1] / monitor['width']
        return scale
    return 1

def get_screen_size():
    return pyautogui.size()

    if os() == "Windows":
        user32 = ctypes.windll.user32
        return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    else:
        return pyautogui.size()

def get_key_code(key):
    key = key.upper()

    # Key codes that are important for us
    mac_codes = { 'Q': 12, 'P': 35 }

    if os() == "Windows":
        # This doesn't support special keys
        if len(key) == 1:
            return ord(key)
        return 0

    elif os() == "Darwin":
        return mac_codes.get(key, -1)
    
    return 0

def is_key_pressed(key_name):
    if os() == "Windows":
        return keyboard.is_pressed(key_name)

    elif os() == "Darwin":
        return CG.CGEventSourceKeyState(CG.kCGEventSourceStateCombinedSessionState, get_key_code(key_name))

    return False

def use_rod():
    if os() == "Windows":
        MOUSEEVENTF_RIGHTDOWN = 0x0008
        MOUSEEVENTF_RIGHTUP = 0x0010

        ctypes.windll.user32.mouse_event(MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
        time.sleep(random.uniform(catch_fish_click_min_s, catch_fish_click_max_s))
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
        time.sleep(0.1)

    elif os() == "Darwin":
        current_pos = CG.CGEventGetLocation(CG.CGEventCreate(None))
        
        right_down = CG.CGEventCreateMouseEvent(None, CG.kCGEventRightMouseDown, current_pos, CG.kCGMouseButtonRight)
        right_up = CG.CGEventCreateMouseEvent(None, CG.kCGEventRightMouseUp, current_pos, CG.kCGMouseButtonRight)

        CG.CGEventPost(CG.kCGHIDEventTap, right_down)
        time.sleep(random.uniform(catch_fish_click_min_s, catch_fish_click_max_s))
        CG.CGEventPost(CG.kCGHIDEventTap, right_up)
        time.sleep(0.1)

def print_with_time(message):
    print(f"[{time.strftime('%H:%M:%S')}] {message}")

def print_with_time_debug(message):
    if debug_mode: 
        print_with_time(f"[debug] {message}")

is_fishing = False
paused_script = False
time_before_attempt = 0

width, height = get_screen_size()
search_area = { 
    "top":    int(height * float(config['align_window_top'])), 
    "left":   int(width  * float(config['align_window_left'])), 
    "width":  int(width  * float(config['align_window_width'])), 
    "height": int(height * float(config['align_window_height']))
}

if debug_mode:
    print_with_time_debug(f"minecraft-fishing-bot debug automation script {load_version()} by Vivit")
else:
    print_with_time(f"minecraft-fishing-bot automation script {load_version()} by Vivit")

print_with_time(f"Press and hold '{quit_script_hotkey}' to stop the script")
print_with_time(f"Press and hold '{pause_script_hotkey}' to pause the script")
print_with_time(f"You have {start_script_countdown_s} seconds to prepare Minecraft and a fishing rod\n")
time.sleep(3)

# Countdown to start
for second in range(0, start_script_countdown_s):
    time_left = start_script_countdown_s - second
    if time_left <= 5:
        print_with_time(f"Starting script in {time_left} seconds")
    time.sleep(1)

# For pretty terminal formatting
print("")

while True:
    if cv2.waitKey(1) & 0xFF == ord(quit_script_hotkey.lower()):
        cv2.destroyAllWindows()
        time.sleep(1)
        break

    if is_key_pressed(quit_script_hotkey):
        cv2.destroyAllWindows()
        time.sleep(1)
        break

    if is_key_pressed(pause_script_hotkey):
        paused_script = not paused_script
        print_with_time("Paused the script" if paused_script else "Unpaused the script")
        time.sleep(1)
        continue

    if paused_script:
        time.sleep(1)
        continue

    else:
        if not is_fishing and time_before_attempt == 0:
            is_fishing = True
            use_rod()
            time.sleep(1)

        with mss.mss() as screenshot:
            image = np.array(screenshot.grab(search_area))
            cv2.imshow("Place the hook in the image", image)

            hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
            h, s, v = cv2.split(hsv)

            # Enhance lightness 
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            v_enhanced = clahe.apply(v)

            # Combine enhance
            hsv_enhanced = cv2.merge([h, s, v_enhanced])

            # Try to detect the hook during the day
            day_red_lower = np.array([115, 180, 90])
            day_red_upper = np.array([235, 245, 150])
            day_mask = cv2.inRange(hsv, day_red_lower, day_red_upper)

            # Try to detect the hook during the night
            night_red_lower = np.array([30, 190, 110])
            night_red_upper = np.array([140, 230, 140])
            night_mask = cv2.inRange(hsv_enhanced, night_red_lower, night_red_upper)

            combined = cv2.bitwise_or(day_mask, night_mask)
            dilated = cv2.dilate(combined, kernel=np.ones((6,6), np.uint8), iterations=1)

            if debug_mode:
                cv2.imshow("What the bot sees", dilated)

            average_brightness = np.mean(dilated)
            if not paused_script and is_fishing and average_brightness == 0:
                if not paused_script:
                    is_fishing = False
                    use_rod()
                    time.sleep(1)
