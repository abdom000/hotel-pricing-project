"""The commands: python -m hotel_pricing serve | migrate | setup | sample."""

import sys


def main(arguments: list[str]) -> int:
    print(f"Not built yet: {' '.join(arguments)}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
