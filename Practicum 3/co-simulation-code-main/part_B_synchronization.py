"""Part B: run the co-simulation with other synchronization sequences and compare them.

The hand-out files are not changed. Run:  python part_B_synchronization.py
Saves:  results_part_B.png
"""
import contextlib
import io
import os
from functools import partial

import matplotlib.pyplot as plt

from controller import controller_function
from cosim_framework import Manager, Model
from grid import electric_grid_function
from heat_pump import heat_pump_function
from load_configurations import load_configurations
from room import RoomFunction

os.chdir(os.path.dirname(os.path.abspath(__file__)))  # paths below are relative to this folder

# Order of the model calls within one time step, and whether the models run in parallel.
# Sequential (Gauss-Seidel): a model uses the newest values, also those computed earlier in the same step.
# Parallel (Jacobi): all models only use the values from the end of the previous step.
SCHEMES = {
    "Original": (["grid", "heat_pump", "room", "controller"], False),
    "Controller first": (["controller", "grid", "heat_pump", "room"], False),
    "Room before heat pump": (["grid", "room", "heat_pump", "controller"], False),
    "Parallel (Jacobi)": (["grid", "heat_pump", "room", "controller"], True),
}


class SyncManager(Manager):
    """The hand-out Manager, with the order of execution and data exchange as a choice."""

    def run_scheme(self, order, parallel):
        init = self.settings_configuration['InitializationSettings']
        start, end, delta_t = (init['time'][key] for key in ('start_time', 'end_time', 'delta_t'))
        p0 = init['initial_conditions']['heat_pump']['power_set_point']
        # Exchanged data. A model that needs a value before it is computed in the first step gets these.
        data = {'P': p0, 'V': self.electric_grid.calculate(p0), 'Q': self.heat_pump.calculate(p0),
                'T': init['initial_conditions']['room']['temperature']}
        results = {key: [] for key in ('time', 'V', 'T', 'P', 'Q')}

        for step in range(int((end - start) / delta_t)):
            inputs = dict(data) if parallel else data  # parallel: only read previous-step values
            for model in order:
                if model == 'grid':
                    data['V'] = self.electric_grid.calculate(inputs['P'])
                elif model == 'heat_pump':
                    data['Q'] = self.heat_pump.calculate(inputs['P'])
                elif model == 'room':
                    data['T'] = self.room.calculate(inputs['Q'])
                else:
                    data['P'] = self.controller.calculate(inputs['P'], inputs['V'], inputs['T'])
            results['time'].append(start + step * delta_t)
            for key in ('V', 'T', 'P', 'Q'):  # stored at the end of the step, like the original Manager
                results[key].append(data[key])
        return results


controller_config, settings_configs = load_configurations('./configurations')
config = settings_configs["config 3"]  # delta_t = 30 min, so the differences are easy to see

plt.rcParams['font.size'] = 13  # readable when the figure is scaled down in a report
fig, axs = plt.subplots(2, 2, figsize=(10, 7))
for (label, (order, parallel)), line_style in zip(SCHEMES.items(), ['-', '--', '-.', ':']):
    models = [Model(electric_grid_function), Model(heat_pump_function), Model(RoomFunction(config)),
              Model(partial(controller_function, controller_settings=controller_config))]
    with contextlib.redirect_stdout(io.StringIO()):  # hide the per-step printing of the models
        results = SyncManager(models, config).run_scheme(order, parallel)
    for ax, key in zip(axs.flat, ('V', 'T', 'P', 'Q')):
        ax.plot(results['time'], results[key], line_style, marker='o', markersize=3, label=label)

for ax, ylabel in zip(axs.flat, ('Voltage [V]', 'Temperature [°C]', 'Power setpoint [kW]', 'Heat production [kW]')):
    ax.set_xlabel('Time [min]')
    ax.set_ylabel(ylabel)
fig.legend(*axs[0, 0].get_legend_handles_labels(), loc='lower center', ncol=4)
fig.suptitle('Synchronization schemes compared (config 3, Δt = 30 min)')
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig('results_part_B.png')
