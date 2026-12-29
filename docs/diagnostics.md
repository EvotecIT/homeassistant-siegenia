# Home Assistant support diagnostics

Keep a report useful when the device is offline. Read the cached coordinator
and registries without refreshing or issuing device commands. Capture the
report after reproducing the symptom and before reloading the entry.

- Use an integer `diagnostic_schema_version` for the integration's own format.
  Increment it for incompatible changes. Preserve existing public keys where
  practical. Reports from different devices can have different schemas.
- Include Home Assistant, integration and Python versions. Report whether a
  snapshot exists separately from whether the last update succeeded. Use
  null for an unavailable observation. Include the effective interval only
  when it governs that device.
- Include device-specific evidence such as firmware, protocol shape, feature
  support or registered entity counts. Identify failure classes without raw
  exception messages. Do not infer success from an empty error field.
- Prefer explicitly selected fields. Omit credentials, addresses, identifiers,
  names, user content and raw packets. Use only bounded in-memory histories
  when transient events are relevant. Coalesce repeats and avoid movement or
  occupancy timelines. Review the file before sharing.
- Exercise the export with representative data and a missing or failed
  snapshot. Verify JSON serialization, redaction, absence of device requests
  and preservation of runtime state. A fixture cannot establish hardware
  behavior.

## Siegenia

The coordinator counts raw response formats before merging push updates.
A populated sash map wins over a simultaneous scalar. A single state maps
to sash 0. Unknown strings remain unknown and only their count and a generic
marker are shared. A partial push preserves other sashes while the coordinator is healthy.
After a failed update only a recognized state restores availability. Sashes
omitted from that recovery stay unknown until a fresh reading arrives. The 25 event groups
cover protocol and polling anomalies. Counts reset on entry reload.
