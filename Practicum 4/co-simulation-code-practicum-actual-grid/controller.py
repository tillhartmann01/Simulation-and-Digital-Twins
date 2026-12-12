"""Controller model."""


def controller_function(
    power_set_point_hp: float, voltage: float, temperature: float, controller_settings: dict,
) -> float:
    """A simple controller for co-simulated coupled electric grid, heat pump, and building systems.
    
    The controller is used to adjust the power setpoint of the heat pump based boundary conditions.
    """
    # Boundary conditions
    voltage_min = controller_settings['ControllerSettings']['boundary_conditions']['minimum_voltage']
    voltage_max = controller_settings['ControllerSettings']['boundary_conditions']['maximum_voltage']
    temp_min = controller_settings['ControllerSettings']['boundary_conditions']['minimum_temperature']
    temp_max = controller_settings['ControllerSettings']['boundary_conditions']['maximum_temperature']
    
    p_adjust_step_size_voltage = controller_settings['ControllerSettings']['actions']['p_change_for_voltage']
    p_adjust_step_size_temp = controller_settings['ControllerSettings']['actions']['p_change_for_temperature']

    # Log current state of the system
    print(f"Current power setpoint of the heat pump: {power_set_point_hp}")
    print(f"Current grid voltage: {voltage}")
    print(f"Current temperature: {temperature}")

    # Temperature control: Turn on or off the heat pump based on temperature needs (when the voltage is within limits)
    if voltage_min <= voltage <= voltage_max:
        if temperature > temp_max:
            power_set_point_hp = 0
            print("Temperature is too high, turn off the heat pump to cool down.")
        elif temperature < temp_min:
            power_set_point_hp = p_adjust_step_size_temp
            print("Temperature is too low, turn on the heat pump to warm up.")

    # Voltage control: Turn on or off the heat pump based on voltage limits (Voltage control has higher priority when the temperature is low)
    elif voltage < voltage_min:
        power_set_point_hp = 0
        print(f"Voltage {voltage} too low, turn off the heat pump to correct voltage.")
    elif voltage > voltage_max:
        if temperature < temp_max:
            power_set_point_hp = p_adjust_step_size_voltage
            print(f"Voltage {voltage} too high, turn on the heat pump to correct voltage.")
        else:
            power_set_point_hp = 0
            print(f"Although the voltage {voltage} too high and we need to turn on the heat pump, but temperature {temperature} is too high, the heat pump has to be turned off.")
    else:
        print()

    return power_set_point_hp


def temperature_priority_controller(
    power_set_point_hp: float, voltage: float, temperature: float, controller_settings: dict,
) -> float:
    limits = controller_settings['ControllerSettings']['boundary_conditions']
    actions = controller_settings['ControllerSettings']['actions']

    if temperature > limits['maximum_temperature']:
        return 0
    if temperature < limits['minimum_temperature']:
        return actions['p_change_for_temperature']
    if voltage < limits['minimum_voltage']:
        return 0
    if voltage > limits['maximum_voltage']:
        return actions['p_change_for_voltage']
    return power_set_point_hp


def equal_priority_controller(
    power_set_point_hp: float, voltage: float, temperature: float, controller_settings: dict,
) -> float:
    limits = controller_settings['ControllerSettings']['boundary_conditions']
    actions = controller_settings['ControllerSettings']['actions']
    v_min, v_max = limits['minimum_voltage'], limits['maximum_voltage']
    t_min, t_max = limits['minimum_temperature'], limits['maximum_temperature']

    voltage_violation = max(v_min - voltage, voltage - v_max, 0) / (v_max - v_min)
    temperature_violation = max(t_min - temperature, temperature - t_max, 0) / (t_max - t_min)

    if voltage_violation == 0 and temperature_violation == 0:
        return power_set_point_hp
    if voltage_violation >= temperature_violation:
        return 0 if voltage < v_min else actions['p_change_for_voltage']
    return 0 if temperature > t_max else actions['p_change_for_temperature']