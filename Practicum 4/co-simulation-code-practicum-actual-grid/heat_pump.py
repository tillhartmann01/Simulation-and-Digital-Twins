"""Heat pump model."""



def heat_pump_function(power_setpoint: float, T_hot: float, T_cold: float, eta: float) -> float:
    power = power_setpoint * eta * (T_hot / (T_hot - T_cold))
    return power