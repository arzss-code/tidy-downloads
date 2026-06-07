"""
Tidy Downloads - System Tray Manager
"""

from __future__ import annotations

import threading
from typing import Callable

import pystray
from PIL import Image, ImageDraw


def create_default_icon() -> Image.Image:
    """Create a simple generated icon for the system tray."""
    width, height = 64, 64
    bg_color = "#2b2b2b"
    fg_color = "#4a90e2"
    
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    
    # Draw background rounded rectangle (simulated with standard shape)
    draw.rounded_rectangle((0, 0, width, height), radius=12, fill=bg_color)
    
    # Draw simple "TD" shape in the middle
    draw.text((12, 10), "TD", fill=fg_color, font_size=32)
    # (Since PIL standard fonts may vary, we'll draw simple geometry instead to be safe)
    
    draw.rectangle([0, 0, width, height], fill=bg_color)
    draw.rectangle([16, 24, 48, 32], fill=fg_color)
    draw.rectangle([28, 24, 36, 50], fill=fg_color)
    
    return image


class SystemTrayManager:
    def __init__(self, on_open: Callable[[], None], on_quit: Callable[[], None]) -> None:
        self.on_open = on_open
        self.on_quit = on_quit
        self.icon: pystray.Icon | None = None
        self.thread: threading.Thread | None = None

    def _create_menu(self) -> pystray.Menu:
        return pystray.Menu(
            pystray.MenuItem("Open Tidy Downloads", self._handle_open, default=True),
            pystray.MenuItem("Quit", self._handle_quit),
        )

    def _handle_open(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        if self.on_open:
            self.on_open()

    def _handle_quit(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        # Note: stopping the icon is better handled by the main thread during shutdown
        if self.on_quit:
            self.on_quit()

    def start(self) -> None:
        """Start the system tray icon in a daemon thread."""
        image = create_default_icon()
        self.icon = pystray.Icon("tidy_downloads", image, "Tidy Downloads", menu=self._create_menu())

        def run_icon() -> None:
            if self.icon:
                self.icon.run()

        self.thread = threading.Thread(target=run_icon, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        """Stop the system tray icon cleanly."""
        if self.icon:
            self.icon.stop()
