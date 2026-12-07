# ===== plate.py: the PLATE hub =====
# Motors A and B control front/back tilt as a pair.
# Motors C and D control left/right tilt as a pair.
# Press either hub button to reset to the specified center positions.
# Assumed setup: tilt motors are connected to ports A, B, C, and D.

from spikecomm import Scanner
from hub import port, light_matrix, button
import runloop
import motor
import motor_pair
import time

# This must match PREFIX in handheld.py.
PREFIX = "!MS"

# Adjust how much the plate moves for each hand tilt.
MOTOR_DEGREES_PER_TILT = 0.5

# Maximum movement from the center position, in motor degrees.
MAX_MOTOR_DEGREES = 30

# Motor speed in degrees per second.
MOTOR_SPEED = 200

# Ignore tiny changes to reduce buzzing.
MIN_MOVE_DEGREES = 2

# Return to center after this long without a message.
LOST_SIGNAL_MS = 1000

# Settings for moving to the center positions.
RESET_SPEED = 200
RESET_ACCELERATION = 300

# Store the latest tilt values and the time they arrived.
latest = {"front_back": 0, "left_right": 0, "time": None}


# Save front/back and left/right values from each broadcast.
def on_tilt(values):
    if len(values) == 2:
        latest["front_back"] = values[0]
        latest["left_right"] = values[1]
        latest["time"] = time.ticks_ms()


# Run the plate controller.
async def main():
    # Clear pair assignments left behind by earlier runs.
    motor_pair.unpair(motor_pair.PAIR_1)
    motor_pair.unpair(motor_pair.PAIR_2)

    # Pair A+B for front/back, and C+D for left/right.
    motor_pair.pair(motor_pair.PAIR_1, port.A, port.B)
    motor_pair.pair(motor_pair.PAIR_2, port.C, port.D)

    # Hold the motors at their current positions.
    motor_pair.stop(motor_pair.PAIR_1, stop=motor.HOLD)
    motor_pair.stop(motor_pair.PAIR_2, stop=motor.HOLD)

    # Listen for tilt broadcasts.
    scanner = Scanner(PREFIX)
    scanner.listen(on_tilt)

    # Remember the last requested target for each axis.
    front_back_target = 0
    left_right_target = 0
    was_hearing = False

    # Show that the plate hub is ready.
    print("Plate hub ready. Waiting for handheld.py ...")
    light_matrix.show_image(light_matrix.IMAGE_NO)

    # Keep checking for signals, button presses, and motor targets.
    while True:
        # Check whether a recent broadcast has arrived.
        hearing = False
        if latest["time"] is not None:
            hearing = time.ticks_diff(
                time.ticks_ms(),
                latest["time"]
            ) < LOST_SIGNAL_MS

        # Update the display when the signal starts or stops.
        if hearing != was_hearing:
            if hearing:
                print("Hearing the hand-held hub. Tilt it!")
                light_matrix.show_image(light_matrix.IMAGE_YES)
            else:
                print("Lost the hand-held hub. Going back to center.")
                light_matrix.show_image(light_matrix.IMAGE_NO)
            was_hearing = hearing

        # Check whether either hub button is pressed.
        if button.pressed(button.LEFT) or button.pressed(button.RIGHT):
            print("Resetting motor positions.")

            # Unpair the motors so they can be positioned individually.
            motor_pair.unpair(motor_pair.PAIR_1)
            motor_pair.unpair(motor_pair.PAIR_2)

            # Move each motor to its requested center position.
            await motor.run_to_absolute_position(
                port.A, 12, RESET_SPEED,
                acceleration=RESET_ACCELERATION,
                stop=motor.HOLD
            )
            await motor.run_to_absolute_position(
                port.B, -83, RESET_SPEED,
                acceleration=RESET_ACCELERATION,
                stop=motor.HOLD
            )
            await motor.run_to_absolute_position(
                port.C, 62, RESET_SPEED,
                acceleration=RESET_ACCELERATION,
                stop=motor.HOLD
            )
            await motor.run_to_absolute_position(
                port.D, -3, RESET_SPEED,
                acceleration=RESET_ACCELERATION,
                stop=motor.HOLD
            )

            # Pair the motors again for tilt control.
            motor_pair.pair(motor_pair.PAIR_1, port.A, port.B)
            motor_pair.pair(motor_pair.PAIR_2, port.C, port.D)

            # Hold the motors at their center positions.
            motor_pair.stop(motor_pair.PAIR_1, stop=motor.HOLD)
            motor_pair.stop(motor_pair.PAIR_2, stop=motor.HOLD)

            # Start tilt targets again from zero after the reset.
            front_back_target = 0
            left_right_target = 0

            # Wait for button release to prevent repeated resets.
            while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
                await runloop.sleep_ms(20)

        # Use the latest tilt while connected, or zero tilt if signal is lost.
        if hearing:
            front_back_tilt = latest["front_back"]
            left_right_tilt = latest["left_right"]
        else:
            front_back_tilt = 0
            left_right_tilt = 0

        # Convert front/back tilt into a target within the movement limit.
        new_front_back_target = round(
            front_back_tilt * MOTOR_DEGREES_PER_TILT
        )
        new_front_back_target = max(
            -MAX_MOTOR_DEGREES,
            min(MAX_MOTOR_DEGREES, new_front_back_target)
        )

        # Move motors A and B by the change in the front/back target.
        front_back_change = new_front_back_target - front_back_target
        if abs(front_back_change) >= MIN_MOVE_DEGREES:
            if front_back_change > 0:
                await motor_pair.move_tank_for_degrees(
                    motor_pair.PAIR_1,
                    front_back_change,
                    MOTOR_SPEED,
                    MOTOR_SPEED,
                    stop=motor.HOLD
                )
            else:
                await motor_pair.move_tank_for_degrees(
                    motor_pair.PAIR_1,
                    -front_back_change,
                    -MOTOR_SPEED,
                    -MOTOR_SPEED,
                    stop=motor.HOLD
                )
            front_back_target = new_front_back_target

        # Convert left/right tilt into a target within the movement limit.
        new_left_right_target = round(
            left_right_tilt * MOTOR_DEGREES_PER_TILT
        )
        new_left_right_target = max(
            -MAX_MOTOR_DEGREES,
            min(MAX_MOTOR_DEGREES, new_left_right_target)
        )

        # Move motors C and D by the change in the left/right target.
        left_right_change = new_left_right_target - left_right_target
        if abs(left_right_change) >= MIN_MOVE_DEGREES:
            if left_right_change > 0:
                await motor_pair.move_tank_for_degrees(
                    motor_pair.PAIR_2,
                    left_right_change,
                    MOTOR_SPEED,
                    MOTOR_SPEED,
                    stop=motor.HOLD
                )
            else:
                await motor_pair.move_tank_for_degrees(
                    motor_pair.PAIR_2,
                    -left_right_change,
                    -MOTOR_SPEED,
                    -MOTOR_SPEED,
                    stop=motor.HOLD
                )
            left_right_target = new_left_right_target

        # Pause briefly before checking again.
        await runloop.sleep_ms(50)


# Start the program.
runloop.run(main())
