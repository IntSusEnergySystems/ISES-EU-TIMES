"""TIMES studio: define, check, run and fetch the scenarios of this project, from the command line or the dashboard.

    ./studio.sh scenarios | show | new | build | check | run | runs | status | log | stop | fetch | verify | batch

A scenario is a TOML file in scenarios/ (a published case, or another scenario plus a build step and parameter
overrides in CSV); it is built into a run folder in cases/, checked before it is run (studio.checks), run on a
backend (a script in backends/ that knows how to start, follow, stop and fetch a run there: nic6, this machine...),
and its results are converted for the dashboard into data/<scenario>/. See README section 8.
"""
__version__ = "1.0"
