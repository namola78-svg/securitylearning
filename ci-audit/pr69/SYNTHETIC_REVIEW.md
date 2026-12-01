# Synthetic control design

The approved checker file is copied byte for byte. Run controls only after
execution approval using in-memory copies, apart from the 55 real document
results. Use the same Draft202012Validator, schema definitions and a
referencing.Registry with a rejecting retrieval callback.

| Control | Input | Required observation |
| --- | --- | --- |
| Normal | One untouched specimen for each of module, practice and snapshot, plus the original 55 separately | Metaschema check succeeds and all correct specimens validate |
| Tampering | Change a required property's type in an in-memory specimen and alter a byte in a copy supplied to the hash guard | Engine rejects the type with a JSON/schema path and the hash guard rejects the changed copy |
| Missing | Remove one path from a copy of the 55-row inventory and remove one required property from a specimen | Inventory gate rejects the incomplete set and engine reports the missing property |
| Remote reference | In a synthetic schema only, point a reference to an unregistered example.invalid URI | Explicit retrieval callback records attempted URI and rejects it without opening a socket |

Before a push is submitted for approval, wire these controls into the same
isolated job if they are approved for execution. Never mix control failures
with genuine failures of the 55 approved documents.
