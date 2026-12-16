# Authority bus (OpsCon 5.3.1 items 2, 8): published by the authority manager with a heartbeat.
uint8 L0 = 0
uint8 L1 = 1
uint8 L2 = 2
uint8 L3 = 3
uint8 L4 = 4
uint8 L5 = 5
builtin_interfaces/Time stamp
uint8 level
uint8 ceiling
string deployment
string application    # name of the loaded application (Application.name), e.g. myrobot
bool fault
bool replay
uint64 heartbeat
float64 heartbeat_period_s
bool console_connected
string last_change_reason
# OpsCon v3 (P-11, AU-13, C-23)
string mode               # STATIC | DYNAMIC: adaptation mode in force
string max_mode           # highest mode of the deployment configuration (Table 9)
bool fault_injection      # fault injection enabled in this deployment (never on DEPLOY_SOI)
