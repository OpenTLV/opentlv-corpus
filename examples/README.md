<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Example collection

The [cases](cases/) illustrate the [universal test case contract](../docs/test-case-contract.md#examples).
Each file contains one complete Fixed TLV case in the reserved
`example.case` namespace. The first three request the strict decode of
edition 1, and `example.case.000004` requests the
[keyed lookup](../fixed/keyed-lookup.md) of edition 2.
`example.case.000005` and `example.case.000006` request the
[strict encoding](../fixed/strict-encoding.md) of edition 3: one is accepted,
and the other is a valid case whose sequence the format rejects.
`example.case.000007` and `example.case.000008` request the
[round trips](../fixed/round-trip.md) of edition 4, one in each direction.
`example.case.000009` requests the
[valid-input lookup](../fixed/valid-input-lookup.md) of edition 5 for the same
subject as `example.case.000004`.
`example.case.000010` requests the
[all-occurrences lookup](../fixed/all-occurrences-lookup.md) of edition 6, both
strict and on valid input.
`example.case.000011` requests the
[valid-input decode](../fixed/valid-input-sequence.md) of edition 7, and
`example.case.000012` the encode of the same sequence, of edition 8. The
[example lifecycle log](lifecycle.json) shows a correction, a deprecation, and the
migration of every example case. The edition numbers are
[former names](../fixed/README.md#identity-and-requests) for groups of requests.

The registry counts these cases in the namespace's highest allocated
serial. The example collection follows the document and collection rules.
Examples may be rewritten or removed. Consumers use the domain case
directories for conformance evidence.
