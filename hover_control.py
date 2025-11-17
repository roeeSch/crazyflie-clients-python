
import time

# Constants based on the repository's code
INPUT_READ_PERIOD = 0.01  # 10ms
MIN_HOVER_HEIGHT = 0.20
MAX_TARGET_HEIGHT = 2.0  # Default max height from the code

class HoverController:
    """
    Mimics the hover command logic from the crazyflie-clients-python repository.
    """
    def __init__(self):
        self._target_height = MIN_HOVER_HEIGHT
        self._hover_max_height = MAX_TARGET_HEIGHT
        self.assisted_control = False

    def toggle_assisted_control(self):
        """Toggles the assisted control mode."""
        self.assisted_control = not self.assisted_control
        print(f"Assisted control toggled: {'ON' if self.assisted_control else 'OFF'}")
        if not self.assisted_control:
            # Reset height when toggling off
            self._target_height = MIN_HOVER_HEIGHT

    def convert_joystick_to_hover(self, pitch, roll, yaw, thrust):
        """
        Converts joystick inputs to hover command values.

        :param pitch: Joystick pitch value [-32768, 32768]
        :param roll: Joystick roll value [-32768, 32768]
        :param yaw: Joystick yaw value [-32768, 32768]
        :param thrust: Joystick thrust value [-32768, 32768]
        :return: A dictionary with vx, vy, yaw_rate, and z, or None if not in hover mode.
        """
        if not self.assisted_control:
            return None

        # Normalize joystick values from [-32768, 32768] to [-1.0, 1.0]
        # The original code uses a division by 32767.0, we will replicate that.
        roll_norm = roll / 32767.0
        pitch_norm = pitch / 32767.0
        yaw_norm = yaw / 32767.0

        # Thrust is scaled differently in the original code for hover mode.
        # It's first scaled to a value between -1.0 to 1.0.
        # The range is [-32768, 32768], so we need to adjust it to be centered around 0.
        # Let's assume 0 thrust is -32768 and max thrust is 32768.
        # To get a [-1, 1] range, we can do `thrust / 32768`.
        # However, the original code does `(data.thrust - 32767) / 32767.0`.
        # This implies data.thrust is in a [0, 65535] range.
        # Let's assume the user's joystick thrust [-32768, 32768] should be mapped
        # to a velocity. Let's use the same [-1, 1] scaling.
        vz = thrust / 32767.0

        # The crazyflie client uses a different axis mapping.
        # Pitch maps to vy, Roll maps to -vx. Yaw maps to -yawrate.
        vx = -roll_norm
        vy = pitch_norm
        yaw_rate = -yaw_norm * 180  # Assuming yaw rate is in degrees/s, scaled from joystick

        # Integrate velocity setpoint for height
        self._target_height += vz * INPUT_READ_PERIOD

        # Cap target height
        if self._target_height > self._hover_max_height:
            self._target_height = self._hover_max_height
        if self._target_height < MIN_HOVER_HEIGHT:
            self._target_height = MIN_HOVER_HEIGHT

        return {
            "vx": vx,
            "vy": vy,
            "yaw_rate": yaw_rate,
            "z": self._target_height,
        }

if __name__ == "__main__":
    controller = HoverController()

    # --- SIMULATION ---
    print("--- Simulating Joystick Input ---")

    # 1. Toggle hover mode ON
    controller.toggle_assisted_control()

    # 2. Simulate some joystick inputs
    joystick_inputs = [
        {"pitch": 16384, "roll": 0, "yaw": 0, "thrust": 8192, "desc": "Pitch forward"},
        {"pitch": 0, "roll": -16384, "yaw": 0, "thrust": 0, "desc": "Roll left"},
        {"pitch": 0, "roll": 0, "yaw": 16384, "thrust": -8192, "desc": "Yaw right and decrease altitude"},
        {"pitch": 0, "roll": 0, "yaw": 0, "thrust": 0, "desc": "Stable hover"},
    ]

    for i, inputs in enumerate(joystick_inputs):
        print(f"\n--- {i+1}. {inputs['desc']} ---")
        # Simulate multiple reads for integration
        for _ in range(50):  # Simulate 50 * 10ms = 0.5 seconds of input
            hover_command = controller.convert_joystick_to_hover(
                inputs["pitch"], inputs["roll"], inputs["yaw"], inputs["thrust"]
            )
            if hover_command:
                # To avoid spamming, we'll just print the last one
                pass
            time.sleep(INPUT_READ_PERIOD)

        if hover_command:
            print(f"  Joystick In: pitch={inputs['pitch']}, roll={inputs['roll']}, "
                  f"yaw={inputs['yaw']}, thrust={inputs['thrust']}")
            print(f"  Hover Cmd Out: vx={hover_command['vx']:.2f} m/s, vy={hover_command['vy']:.2f} m/s, "
                  f"yaw_rate={hover_command['yaw_rate']:.2f} deg/s, z={hover_command['z']:.2f} m")

    # 3. Toggle hover mode OFF
    controller.toggle_assisted_control()
    hover_command = controller.convert_joystick_to_hover(16384, 0, 0, 0)
    print("\nAttempting to send command while hover is off:")
    print(f"  Result: {hover_command}")
