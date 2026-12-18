import sys

from argparse import ArgumentParser
from io import TextIOWrapper
from platform import release

from . import Neofetch, __version__
from .neofetch import AVAILABLE_COLOURS, COMPONENTS


def shell() -> None:
    """ The shell function that parses the arguments and prints the output. """
    parser = ArgumentParser(prog="neofetch", description="neofetch, but for Windows")

    parser.add_argument(
        "-v", "--version",
        help="Show the version number and exit",
        action="store_true"
    )

    parser.add_argument(
        "-c", "--colour", "--color",
        help=f"Change colour of the text ({', '.join(AVAILABLE_COLOURS)})",
        nargs="+",
        default=None
    )

    parser.add_argument(
        "-l", "--logo",
        help="Hide the info text and only show the ascii logo",
        action="store_true"
    )

    parser.add_argument(
        "--stdout",
        help="Turn off all colors",
        action="store_true"
    )

    parser.add_argument(
        "-ac", "--artcolour", "--artcolor",
        help="Change colour of the ascii",
        nargs="+",
        default=None
    )

    parser.add_argument(
        "-a", "--art",
        help="Change the ascii art",
        nargs="+",
        default=None
    )

    parser.add_argument(
        "-na", "--noart",
        help="Turn off ascii art",
        action="store_true"
    )

    parser.add_argument(
        "-i", "--ignore",
        help=f"Ignore components ({', '.join(COMPONENTS)})",
        nargs="+",
        default=[]
    )

    args = parser.parse_args()

    if args.version:
        print(f"neofetch-win v{__version__}")
        sys.exit(0)

    # Default to the Windows blue of the current version, if we know it
    system_version = release()
    default_colour = (
        f"windows_{system_version}_blue"
        if system_version in {"10", "11"}
        else "cyan"
    )

    nf = Neofetch(
        colour=" ".join(args.colour) if args.colour else default_colour,
        art_colour=" ".join(args.artcolour) if args.artcolour else default_colour,
        art=" ".join(args.art) if args.art else None,
        display_art=not args.noart,
        only_ascii=args.logo,
        stdout=args.stdout
    )

    print(nf.pretty_print(ignore_list=args.ignore))


def main() -> None:
    """ Main function that prints everything for the user. """
    # Piped/redirected output falls back to the ANSI codepage, which can't encode the art
    if isinstance(sys.stdout, TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        shell()
    except KeyboardInterrupt:
        print("\nCancelling...")


if __name__ == "__main__":
    main()
