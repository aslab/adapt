# Mission state of the supervised system (generic): the objective in force and the mission phase.
# Application-specific mission quantities (A-1: distances, speed, mass, thrust) are published on
# the application's own topics (a3sys_airship_interfaces/CraftState).
builtin_interfaces/Time stamp
string objective
string phase     # application phase (A-1: GROUND | HUMP | TAKEOFF | CRUISE | LANDING | LANDED), mapped to IDLE | OPERATING | COMPLETED by phase_roles; the generic names are also accepted
