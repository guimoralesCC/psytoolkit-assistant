#!/usr/bin/env python3
"""PsyToolkit Assistant -- entry point.

Launch the desktop GUI.  Reads OPENROUTER_API_KEY from the environment
(or a .env file via python-dotenv).  If no key is found the app starts
in demo/mock mode.
"""

import logging
import os
import sys

# Add project root to path so package imports work when run directly.
sys.path.insert(0, os.path.dirname(__file__))


def main() -> None:
    # Load .env if present (before any other imports that read env vars).
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
    except ImportError:
        pass  # python-dotenv is optional

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(name)-28s  %(levelname)-7s  %(message)s",
    )

    api_key = os.environ.get("OPENROUTER_API_KEY", "")
    model = os.environ.get("PSYTOOLKIT_MODEL", "")

    from gui.app import PsyToolkitApp

    app = PsyToolkitApp(api_key=api_key, model=model)
    app.prompt_reference_folder()
    app.run()


if __name__ == "__main__":
    main()
