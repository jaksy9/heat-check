"""heat-check: simple physics rules against neural networks on chip packages they have never seen."""

__version__ = "0.0.1"

# The benchmark and the one version of it that every score here refers to.
OPENTHERM_REPO = "https://github.com/Day333/OpenTherm"
OPENTHERM_COMMIT = "ed7d3121c981c83316333741b32654c16d277dae"
# Fingerprint (SHA-256) of utils/metrics.py at that commit. Scores made with another file do not count.
OPENTHERM_METRICS_SHA256 = "88d2490f92020494d476f45cd2591403c0c051cdef0ff89ed02164b7f5fcfd40"
