"""Co-simulation framework module. Contains Model and Manager classes for running the co-simulation."""
import copy

import matplotlib.pyplot as plt
import pandas as pd


class Model:
    """Wrapper class for modeling any physical process (e.g. power flow, heat production, etc.)."""
    
    def __init__(self, process_model):
        """Takes in the model of a physical process as a function or callable class."""
        if not callable(process_model):
            raise ValueError("The process must be a function or callable class.")
        self.process_model = process_model

    def calculate(self, *args) -> float:
        """Call the process function to perform calculations on an arbitrary number of inputs."""
        return self.process_model(*args)
    

class Manager:
    """The orchestrator manager for managing the data exchanged between the coupled models.
    
    NOTE: Currently, it is hardcoded to work with a particular sequence of execution of the coupled
    models as define in run_co_simulation.py.
    """
    
    def __init__(self, models: list[Model], settings_configuration: dict, smart_consumers: list[str] = ("Customer_95",)):
        self.models = models
        self.electric_grid = models[0]  # First model is the electric grid
        self.heat_pump = models[1]  # Second model is the heat pump
        self.room = models[2]  # Third model is the room
        self.controller = models[-1]  # Last model is the controller
        self.settings_configuration = settings_configuration
        self.smart_consumers = list(smart_consumers)

    def run_simulation(self):
        # Extract the relevant simulation parameters from the configuration
        config = self.settings_configuration
        config_id = config['InitializationSettings']['config_id']
        start_time = config['InitializationSettings']['time']['start_time']
        end_time = config['InitializationSettings']['time']['end_time']
        delta_t = config['InitializationSettings']['time']['delta_t']

        # Grid line data
        grid_topology = pd.read_csv(config['InitializationSettings']['grid_topology'])

        # Passive consumers
        passive_consumer_power_setpoints = pd.read_csv(
            config['InitializationSettings']['passive_consumers_power_setpoints'], index_col="snapshots", parse_dates=True,
        )

        # Smart consumer
        hp_power_setpoint = config['InitializationSettings']['initial_conditions']['heat_pump']['power_set_point']
        room_temperature = config['InitializationSettings']['initial_conditions']['room']['temperature']
        hp_power_setpoints = [hp_power_setpoint] * len(self.smart_consumers)
        rooms = [self.room] + [copy.deepcopy(self.room) for _ in self.smart_consumers[1:]]

        # Initialize lists to store data for plotting
        times = []
        smart_consumer_power_setpoint_over_time = []
        smart_consumer_voltage_over_time = []
        heat_pump_heat_output_over_time = []
        temperature_over_time = []

        print("===============================================================")
        print(f"Starting simulation at time {start_time}, ending at {end_time}, with time step delta_t: {delta_t}\n")
        print(f"Initial heat pump power_setpoint [W]: {hp_power_setpoint}\nInitial heat pump temperature [°C]: {room_temperature}\n")
        print("===============================================================")

        time_steps = int((end_time - start_time) / delta_t)
    
        for time_step in range(time_steps):
            time_clock = start_time + time_step * delta_t

            # Map time step to the corresponding index in the power setpoint dataframe
            corresponding_time_in_dataframe = passive_consumer_power_setpoints.index[time_step]
            print(f"Time step {corresponding_time_in_dataframe} | Simulation time clock: {time_clock:.2f}")

            # Update: compute new state based on the current power setpoint of the heat pump
            all_consumer_voltages = self.electric_grid.calculate(
                passive_consumer_power_setpoints, hp_power_setpoints, grid_topology, corresponding_time_in_dataframe,
                self.smart_consumers,
            )
            smart_consumer_voltage = [all_consumer_voltages["consumers"][name] for name in self.smart_consumers]
            heat_production_from_hp = [self.heat_pump.calculate(p) for p in hp_power_setpoints]
            room_temperature = [room.calculate(q) for room, q in zip(rooms, heat_production_from_hp)]

            # Adjust power setpoint using the controller
            hp_power_setpoints = [
                self.controller.calculate(p, v, T)
                for p, v, T in zip(hp_power_setpoints, smart_consumer_voltage, room_temperature)
            ]
            print("-----------------------------------------------------------")
            print(f"New power setpoint: {hp_power_setpoints}")
            print("===========================================================")

            times.append(time_clock)
            smart_consumer_power_setpoint_over_time.append(hp_power_setpoints)
            smart_consumer_voltage_over_time.append(smart_consumer_voltage)
            heat_pump_heat_output_over_time.append(heat_production_from_hp)
            temperature_over_time.append(room_temperature)

        self.plot_results(
            times,
            smart_consumer_voltage_over_time,
            temperature_over_time,
            smart_consumer_power_setpoint_over_time,
            heat_pump_heat_output_over_time,
            config_id,
        )

    def plot_results(self, times, voltages, temperatures, power_setpoints, heat_productions, config_id):
        plt.style.use('ggplot')
        _, axs = plt.subplots(2, 2, figsize=(12, 8))

        plots = [
            (axs[0, 0], times, voltages, "Voltage Over Time", "Time [min]", "Voltage [V]", 'blue'),
            (axs[0, 1], times, temperatures, "Temperature Over Time", "Time [min]", "Temperature [°C]", 'red'),
            (axs[1, 0], times, power_setpoints, "Heat Pump Power Setpoint Over Time", "Time [min]", "Power Setpoint [W]", 'green'),
            (axs[1, 1], times, heat_productions, "Heat Production Over Time", "Time [min]", "Heat Production [W]", 'orange'),
        ]

        for ax, x, y, title, xlabel, ylabel, color in plots:
            lines = ax.plot(x, y, color=color if len(self.smart_consumers) == 1 else None)
            if len(self.smart_consumers) > 1:
                ax.legend(lines, self.smart_consumers)
            ax.set_title(title, color='black')
            ax.set_xlabel(xlabel, color='black')
            ax.set_ylabel(ylabel, color='black')
            ax.tick_params(axis='x', colors='black')
            ax.tick_params(axis='y', colors='black')

        plt.tight_layout()
        plt.savefig(f"results_config{config_id}.png")
