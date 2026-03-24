"""CLI entry point: python -m manna"""

import sys

from manna.agent import MannaAgent


def main() -> None:
    agent = MannaAgent()
    agent.run()


if __name__ == "__main__":
    main()
