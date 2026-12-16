# Situation for the console (CN-03) and the status topic. Stamped with the level in force (AU-07).
builtin_interfaces/Time stamp
uint8 level_stamp
string system_status
EntityStatus[] entities
Anticipation[] anticipations
string[] key_metric_names      # metrics the application shows next to the situation (A-1: energy_margin_wh, state_of_charge)
float64[] key_metric_values
string active_objective
string phase
