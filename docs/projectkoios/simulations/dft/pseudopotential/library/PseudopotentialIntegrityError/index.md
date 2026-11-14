# `PseudopotentialIntegrityError`

Raised when one or more deployment files exist for the requested basename but
none satisfies the required exact byte identity.

`PseudopotentialLibrary.resolve()` requires a contained regular file target with
the declared byte size and SHA-256. A symbolic link is accepted only when its
strict target remains beneath the library root. A same-named candidate that
fails these checks produces this error rather than being silently substituted.

The error reports mechanical byte-identity failure. It is not a scientific
acceptance result and does not authorize substitution or calculator execution.
