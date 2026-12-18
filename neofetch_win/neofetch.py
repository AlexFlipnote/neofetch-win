import getpass
import psutil
import shutil
import socket
import time

from collections.abc import Callable
from itertools import starmap, zip_longest
from platform import release
from unicodedata import east_asian_width

from wmi import WMI, _wmi_class

from . import art

COMPONENTS: tuple[str, ...] = (
    "title", "underline", "os", "uptime", "ip", "motherboard",
    "cpu", "gpu", "ram", "disk", "linebreak", "colours_1", "colours_2",
)


class Ansi:
    reset = "\x1b[0m"

    black = "\x1b[38;5;0m"
    blue = "\x1b[38;5;39m"
    cyan = "\x1b[38;5;51m"
    green = "\x1b[38;5;40m"
    grey = "\x1b[38;5;240m"
    magenta = "\x1b[38;5;201m"
    red = "\x1b[38;5;196m"
    white = "\x1b[38;5;15m"
    yellow = "\x1b[38;5;226m"

    windows_10_blue = "\x1b[38;2;0;192;225m"
    windows_11_blue = "\x1b[38;2;0;120;212m"


AVAILABLE_COLOURS: tuple[str, ...] = (
    "black", "red", "green", "yellow",
    "blue", "magenta", "cyan", "white",
    "windows_10_blue", "windows_11_blue",
)


class Neofetch:
    def __init__(
        self,
        art: str | None = None,
        display_art: bool = True,
        colour: str = "cyan",
        art_colour: str | None = None,
        only_ascii: bool = False,
        stdout: bool = False,
    ):
        self.wmi: _wmi_class = WMI()

        self.spacing: int = 0
        self.art = art
        self.display_art = display_art
        self.only_ascii = only_ascii

        self.stdout = stdout

        self.colour = self.colours(colour)
        self.art_colour = self.colours(art_colour)

    def readable(self, num: float, suffix: str = "B") -> str:
        """
        Convert Bytes into human readable formats.

        Parameters
        ----------
        num:
            The number to convert
        suffix:
            The suffix to use

        Returns
        -------
            The readable number
        """
        for unit in ("", "Ki", "Mi", "Gi", "Ti", "Pi", "Ei", "Zi"):
            if abs(num) < 1024.0:
                return f"{num:3.1f}{unit}{suffix}"
            num /= 1024.0
        return f"{num:.1f}Yi{suffix}"

    def colourize(self, text: str) -> str:
        """
        Colourize text to a different colour.

        Parameters
        ----------
        text:
            The text to colourize

        Returns
        -------
            The colourized text
        """
        if self.stdout:
            return text

        return f"{self.colour}{text}{Ansi.reset}"

    def colours(self, colour: str | None = None) -> str:
        """
        Colour validator to use for printing.

        Parameters
        ----------
        colour:
            The colour to validate

        Returns
        -------
            The validated colour
        """
        if not colour:
            return Ansi.reset

        colour = colour.lower()
        if colour not in AVAILABLE_COLOURS:
            print(f"Possible colours: {', '.join(AVAILABLE_COLOURS)}")
            return Ansi.reset

        return getattr(Ansi, colour)

    def get_str_width(self, text: str) -> int:
        """
        Calculate the display width of a string.

        Parameters
        ----------
        text:
            The text to calculate the width of

        Returns
        -------
            The width of the text
        """
        return sum(2 if east_asian_width(c) in "FWA" else 1 for c in text)

    def get_art(self) -> list[str]:
        """ Get the ascii art, either a custom .txt file or the default for the current Windows version. """
        lines: list[str] = getattr(art, f"windows_{release()}", art.windows_11)

        if self.art:
            try:
                with open(self.art, encoding="utf-8") as f:
                    lines = f.read().splitlines()
            except FileNotFoundError:
                print(f"Art file not found: {self.art}, using default art")

        self.spacing = max((len(line) for line in lines), default=0)
        return lines

    @property
    def colour_blocks(self) -> tuple[str, str]:
        """ The two rows of terminal colour blocks. """
        if self.stdout:
            return "", ""

        row_1 = "".join(f"\033[{i}m\033[{i + 10}m   " for i in range(30, 38))
        row_2 = "".join(f"\033[38;5;{i}m\033[48;5;{i}m   " for i in range(8, 16))

        return f"{row_1}\033[m", f"{row_2}\033[m"

    @property
    def local_ip(self) -> str:
        """ The local IP of the current machine. """
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                return s.getsockname()[0]
        except OSError:
            return "Not found..."

    @property
    def username(self) -> str:
        """ The machine username. """
        return getpass.getuser()

    @property
    def hostname(self) -> str:
        """ Your lovely hostname, everyone loves that. """
        return socket.gethostname()

    @property
    def os(self) -> str:
        """ The OS you're currently on. """
        data = self.wmi.query("SELECT Name FROM Win32_OperatingSystem")

        try:
            return data[0].Name.split("|")[0]
        except Exception:
            return "Unknown windows?"

    @property
    def uptime(self) -> str:
        """ The device uptime. """
        delta = round(time.time() - psutil.boot_time())

        hours, remainder = divmod(delta, 3600)
        minutes, seconds = divmod(remainder, 60)
        days, hours = divmod(hours, 24)

        def include_s(text: str, num: int) -> str:
            return f"{num} {text}{'' if num == 1 else 's'}"

        units = [("day", days), ("hour", hours), ("minute", minutes), ("second", seconds)]

        # Drop leading empty units, seconds are always shown
        while len(units) > 1 and not units[0][1]:
            units.pop(0)

        *rest, last = starmap(include_s, units)
        if not rest:
            return last
        return f"{', '.join(rest)} and {last}"

    @property
    def gpu(self) -> list[str]:
        """ The current GPUs in use. """
        data = self.wmi.query("SELECT Name FROM Win32_VideoController")
        if not data:
            return ["Unknown GPU"]
        return [x.Name for x in data[:10]]

    @property
    def cpu(self) -> str:
        """ The current CPU you got. """
        data = self.wmi.query("SELECT Name FROM Win32_Processor")
        if not data:
            return "Not found...??"
        return data[0].Name.strip()

    @property
    def motherboard(self) -> str:
        """ The current motherboard you got. """
        data = self.wmi.query("SELECT Manufacturer, Product FROM Win32_BaseBoard")
        if not data:
            return "Not found...??"
        return f"{data[0].Manufacturer} {data[0].Product}"

    @property
    def ram(self) -> str:
        """ RAM used/total. """
        ram = psutil.virtual_memory()
        percent_used = round(ram.used / ram.total * 100, 2)
        return f"{self.readable(ram.used)} / {self.readable(ram.total)} ({percent_used}%)"

    @property
    def partitions(self) -> list[str]:
        """ The disk partitions on current OS. """
        listparts = []

        for part in psutil.disk_partitions():
            try:
                total, used, _ = shutil.disk_usage(part.device)
            except OSError:
                continue

            percent_used = round(used / total * 100, 2)
            listparts.append(
                f"{part.device[:2]} {self.readable(used)} / "
                f"{self.readable(total)} ({percent_used}%)"
            )

        return listparts or ["Not found..."]

    def _component_builders(self) -> dict[str, Callable[[], list[str]]]:
        """ Lazy builders for every component, so ignored ones never get queried. """
        def header() -> str:
            return f"{self.username}@{self.hostname}"

        def labelled(label: str, values: list[str], indent: int) -> list[str]:
            first, *rest = values
            return [f"{self.colourize(label)}: {first}", *(f"{' ' * indent}{v}" for v in rest)]

        return {
            "title": lambda: [f"{self.colourize(self.username)}@{self.colourize(self.hostname)}"],
            "underline": lambda: ["-" * self.get_str_width(header())],
            "os": lambda: [f"{self.colourize('OS')}: {self.os}"],
            "uptime": lambda: [f"{self.colourize('Uptime')}: {self.uptime}"],
            "ip": lambda: [f"{self.colourize('Local IP')}: {self.local_ip}"],
            "motherboard": lambda: [f"{self.colourize('Motherboard')}: {self.motherboard}"],
            "cpu": lambda: [f"{self.colourize('CPU')}: {self.cpu}"],
            "gpu": lambda: labelled("GPU", self.gpu, indent=5),
            "ram": lambda: [f"{self.colourize('Memory')}: {self.ram}"],
            "disk": lambda: labelled("Disk", self.partitions, indent=6),
            "linebreak": lambda: [""],
            "colours_1": lambda: [self.colour_blocks[0]],
            "colours_2": lambda: [self.colour_blocks[1]],
        }

    def pretty_print(self, ignore_list: list[str] | None = None) -> str:
        """
        Print everything in a lovely cmd form.

        Parameters
        ----------
        ignore_list:
            A list of components to ignore, by default []

        Returns
        -------
            The pretty printed output
        """
        ignore = set(ignore_list or [])

        components: list[str] = []
        if not self.only_ascii:
            for name, build in self._component_builders().items():
                if name not in ignore:
                    components.extend(build())

        if not self.display_art:
            return "\n".join(components)

        art_lines = self.get_art()
        spacing = 6 + self.spacing

        build_print = []
        for art_line, component in zip_longest(art_lines, components, fillvalue=""):
            line = f"{art_line:<{spacing}}"
            if not self.stdout:
                line = f"{self.art_colour}{line}{Ansi.reset}"
            build_print.append(line + component)

        return "\n".join(build_print)
