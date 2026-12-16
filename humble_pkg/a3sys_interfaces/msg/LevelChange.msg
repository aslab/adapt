# Lower request (P-9: lower by anyone). Raises go through the SetLevel service from the console.
uint8 SOURCE_CONSOLE = 0
uint8 SOURCE_GCS = 1
uint8 SOURCE_FMS = 2
uint8 SOURCE_CREW_VIA_C2O = 3
uint8 SOURCE_AUTOMATIC = 4
uint8 target_level
uint8 source
string reason
