import copy
import os
from functools import partial

from controller import controller_function, equal_priority_controller, temperature_priority_controller
from cosim_framework import Manager, Model
from grid import electric_grid_function
from heat_pump import heat_pump_function
from load_configurations import load_configurations
from room import RoomFunction

controller_config, settings_configs = load_configurations('./configurations')

controllers = [
    ("B5_voltage_priority", controller_function),
    ("B5_temperature_priority", temperature_priority_controller),
    ("B5_equal_priority", equal_priority_controller),
]
for name, controller in controllers:
    config = copy.deepcopy(settings_configs["config 1"])
    config['InitializationSettings']['config_id'] = name
    hp = config['InitializationSettings']['initial_conditions']['heat_pump']

    models = [
        Model(electric_grid_function),
        Model(partial(heat_pump_function, T_hot=hp['T_hot'], T_cold=hp['T_cold'], eta=hp['eta'])),
        Model(RoomFunction(config)),
        Model(partial(controller, controller_settings=controller_config)),
    ]
    Manager(models, config).run_simulation()
    os.replace(f"results_config{name}.png", f"results_{name}.png")
