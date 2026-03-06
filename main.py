import sys
from controller import AntigravityController

def main():
    """
    ANTIGRAVITY - AI Touchless Control System
    Main Entry Point
    """
    print("Launching ANTIGRAVITY - AI Touchless Control System...")
    controller = AntigravityController()
    sys.exit(controller.run())

if __name__ == "__main__":
    main()
