"""Primary entry point for scalable annual metrics and comparability flags.

The tested transformation remains in ``build_pilot_metrics`` so the scalable
and pilot-control outputs cannot drift into separate formula implementations.
"""

from build_pilot_metrics import main


if __name__ == "__main__":
    main()
