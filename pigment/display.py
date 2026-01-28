import time

from inky.auto import auto
from PIL import Image


class Display:
    def __init__(self):
        self.display = auto()
        print(
            f"Initialized {self.display.eeprom.get_color()} display\nHeight: {self.display.height}\nWidth: {self.display.width}"
        )

    def show_image(self, image: Image):
        """Show image. If Image mode is P, then shows it raw. Otherwise, applies default palette and dithering."""
        self.display.set_image(image)
        self.display.show()

    def clear_screen(self, cycles: int = 3):
        """Clears the display."""
        colours = (self.display.RED, self.display.BLACK, self.display.WHITE)
        colour_names = (self.display.colour, "black", "white")

        # Create a new canvas to draw on

        img = Image.new("P", (self.display.WIDTH, self.display.HEIGHT))

        # Loop through the specified number of cycles and completely
        # fill the display with each colour in turn.

        for i in range(cycles):
            print("Cleaning cycle %i\n" % (i + 1))
            for j, c in enumerate(colours):
                print("- updating with %s" % colour_names[j])
                self.display.set_border(c)
                for x in range(self.display.WIDTH):
                    for y in range(self.display.HEIGHT):
                        img.putpixel((x, y), c)
                self.display.set_image(img)
                self.display.show()
                time.sleep(1)
            print("\n")

        print("Cleaning complete!")
