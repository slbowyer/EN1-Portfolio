# ===== handheld.py: the HAND-HELD hub =====
# Hold this hub flat, like a tray, with the light matrix facing up.
# It measures tilt and broadcasts the readings to the plate hub.
# Assumes spikecomm is installed and this program is started from the REPL.

from spikecomm import Beacon
from hub import motion_sensor, button, light_matrix
import time

# This channel name must match PREFIX in plate.py.
PREFIX = "!MS"

# Change these if the hub is held in a different orientation.
SWAP_AXES = False
FLIP_FRONT_BACK = False
FLIP_LEFT_RIGHT = False

# Set how often to send and print tilt readings, in milliseconds.
SEND_EVERY_MS = 100
PRINT_EVERY_MS = 500

# Read the hub's tilt and return front/back and left/right values.
def read_tilt():
    # The sensor reports angles in tenths of a degree.
    yaw, pitch, roll = motion_sensor.tilt_angles()
    front_back = round(pitch / 10)
    left_right = round(roll / 10)

    # Apply the orientation settings above.
    if SWAP_AXES:
        front_back, left_right = left_right, front_back
    if FLIP_FRONT_BACK:
        front_back = -front_back
    if FLIP_LEFT_RIGHT:
        left_right = -left_right

    return front_back, left_right


# Start broadcasting and show an arrow pointing up on the hub.
beacon = Beacon(PREFIX)
light_matrix.show_image(light_matrix.IMAGE_ARROW_N)
print("Hand-held hub ready. Tilt me! Press LEFT to set the current tilt as level.")

# Start with the hub lying flat as the level position.
level_front_back = 0
level_left_right = 0
last_print = time.ticks_ms()

# Keep reading tilt and broadcasting until the program is stopped.
while True:
    front_back, left_right = read_tilt()

    # Press LEFT to make the current position the new level.
    if button.pressed(button.LEFT):
        level_front_back = front_back
        level_left_right = left_right
        print("New level set:", level_front_back, level_left_right)

        # Briefly show confirmation, then return to the arrow.
        light_matrix.show_image(light_matrix.IMAGE_YES)
        time.sleep_ms(500)
        light_matrix.show_image(light_matrix.IMAGE_ARROW_N)

    # Send tilt relative to the selected level position.
    front_back = front_back - level_front_back
    left_right = left_right - level_left_right
    beacon.broadcast(front_back, left_right)

    # Print readings occasionally for checking in the console.
    if time.ticks_diff(time.ticks_ms(), last_print) >= PRINT_EVERY_MS:
        print("front_back:", front_back, "  left_right:", left_right)
        last_print = time.ticks_ms()

    # Wait briefly before reading tilt again.
    time.sleep_ms(SEND_EVERY_MS)
