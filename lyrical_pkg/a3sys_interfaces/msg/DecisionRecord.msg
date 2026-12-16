# A decision of the metacontroller (CN-04, AD-10). Stamped with the level in force.
builtin_interfaces/Time stamp
uint8 level_stamp
string decision_id
string adaptation_id
string kind
string target
uint8 required_level
string state     # PENDING_CONFIRMATION | EXECUTED | SHADOW_EXECUTED | WOULD_HAVE | ADVISED | REJECTED | EXPIRED | REFUSED | NO_ALTERNATIVE
string trigger
string[] reasons
ValueChange[] value_changes
# OpsCon v3 (P-3, P-11)
string label     # VERIFIED | NOT-VERIFIED
string mode      # adaptation mode in force when decided
string host      # companion computer of a node migration (C-22), else empty
string[] nodes   # nodes of a node migration
