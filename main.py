"""
Passvex — Password Generator & Checker
Точка входа приложения.
"""

import sys
import os

# Убедимся, что модули доступны
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui import PassvexApp


def main():
    app = PassvexApp()
    app.run()


if __name__ == "__main__":
    main()