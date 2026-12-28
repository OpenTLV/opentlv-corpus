<!--
SPDX-FileCopyrightText: 2026 Marek Cingel
SPDX-License-Identifier: MIT
-->

# Example collection

The [cases](cases/) illustrate the [universal test case contract](../docs/test-case-contract.md#examples).
Each file contains one complete Fixed TLV case in the reserved
`example.case` namespace. The first three request the strict decode of
edition 1, and `example.case.000004` requests the
[keyed lookup](../fixed/keyed-lookup.md) of edition 2. The [example lifecycle log](lifecycle.json)
shows a revision and a deprecation.

The registry counts these cases in the namespace's highest allocated
serial. The example collection follows the document and collection rules.
Examples may be rewritten or removed. Consumers use the domain case
directories for conformance evidence.
