"""Part C: run the original co-simulation with a very small and a very large time step.

The time steps are set in configurations/config_C_dt0.1.yaml and config_C_dt60.yaml (copies of
config1.yaml with only delta_t changed); config1 (1 min) and config3 (30 min) are run for comparison.
The hand-out code is used unchanged. Run:  python part_C_time_resolution.py
Saves the usual plots (results_config<id>.png) and prints the voltage samples around the first
overshoot event, to estimate the error (area outside the bound) by hand.
"""
import contextlib
import io
import os
from functools import partial

from controller import controller_function
from cosim_framework import Manager, Model
from grid import electric_grid_function
from heat_pump import heat_pump_function
from load_configurations import load_configurations
from room import RoomFunction

os.chdir(os.path.dirname(os.path.abspath(__file__)))  # paths below are relative to this folder


class DataManager(Manager):
    """The hand-out Manager, which also keeps the voltages after plotting them."""

    def plot_results(self, times, voltages, *other):
        super().plot_results(times, voltages, *other)
        self.times, self.voltages = times, voltages


controller_config, settings_configs = load_configurations('./configurations')
bounds = controller_config['ControllerSettings']['boundary_conditions']
v_min, v_max = bounds['minimum_voltage'], bounds['maximum_voltage']

for name in ["config C_dt0.1", "config 1", "config 3", "config C_dt60"]:
    config = settings_configs[name]
    models = [Model(electric_grid_function), Model(heat_pump_function), Model(RoomFunction(config)),
              Model(partial(controller_function, controller_settings=controller_config))]
    manager = DataManager(models, config)
    with contextlib.redirect_stdout(io.StringIO()):  # hide the per-step printing of the models
        manager.run_simulation()

    # First overshoot event: the first samples outside the bounds after the voltage has been inside them
    t, v = manager.times, manager.voltages
    inside = [v_min <= x <= v_max for x in v]
    start = inside.index(False, inside.index(True))
    end = start
    while not inside[end + 1]:
        end += 1

    print(f"\n{name}: delta_t = {config['InitializationSettings']['time']['delta_t']} min")
    print("  step   time [min]   voltage [V]")
    for i in range(start - 1, end + 2):
        print(f"  {i:>4}   {t[i]:>10g}   {v[i]:>11.3f}" + ("   <- outside bounds" if not inside[i] else ""))
