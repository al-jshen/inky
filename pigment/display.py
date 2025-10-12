from inky.auto import auto
from PIL import Image


class Display:
    def __init__(self):
        self.display = auto()
        print(f"Initialized {self.display.eeprom.get_color()} display\nHeight: {self.display.height}\nWidth: {self.display.width}")

    def show_image(self, image: Image):
        """Show image. If Image mode is P, then shows it raw. Otherwise, applies default palette and dithering."""
        self.display.set_image(image)
        self.display.show()
