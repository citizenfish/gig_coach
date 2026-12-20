import time
from hardware.display_st7789 import Display
from ui.views import WorkoutScreen


def main():
    print("Initializing Hardware...")
    display = Display()

    print("Loading UI...")
    screen = WorkoutScreen(display)

    count = 0
    while True:
        screen.render(count)
        print(f"Count: {count}")
        count += 1
        time.sleep(1)  # Updates once per second


if __name__ == "__main__":
    main()
