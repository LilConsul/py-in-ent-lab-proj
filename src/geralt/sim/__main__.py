"""`python -m geralt.sim`: start the collector (see geralt/sim/collector.py)."""

import sys

from geralt.sim.collector import main

if __name__ == "__main__":
    sys.exit(main())
