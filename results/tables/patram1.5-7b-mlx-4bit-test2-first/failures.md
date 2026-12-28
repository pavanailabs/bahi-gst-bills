### Every field Bahi got wrong or missed

35 fields, of which 12 were accepted (silent errors) and 23 were held for a person. Causes are computed from what each pass answered. Accepted ones come first.

#### The model said the field is not on the page (15)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test2-037 | amount_in_words | 8721026 | (blank) | accept |  | none | clean | software |
| test2-038 | taxable_value | 4033600 | (blank) | accept |  | mild | blur | classic |
| test2-038 | cgst | 100840 | (blank) | accept |  | mild | blur | classic |
| test2-038 | sgst | 100840 | (blank) | accept |  | mild | blur | classic |
| test2-103 | taxable_value | 21441150 | (blank) | accept |  | hard | stamp | bilingual |
| test2-103 | cgst | 1929704 | (blank) | accept |  | hard | stamp | bilingual |
| test2-103 | sgst | 1929704 | (blank) | accept |  | hard | stamp | bilingual |
| test2-115 | taxable_value | 9978050 | (blank) | accept |  | mild | photocopy | classic |
| test2-115 | cgst | 249451 | (blank) | accept |  | mild | photocopy | classic |
| test2-115 | sgst | 249451 | (blank) | accept |  | mild | photocopy | classic |
| test2-115 | invoice_total | 10476952 | (blank) | accept |  | mild | photocopy | classic |
| test2-115 | amount_in_words | 10476952 | (blank) | accept |  | mild | photocopy | classic |
| test2-037 | taxable_value | 7390700 | (blank) | review | injection_suspected, low_confidence | none | clean | software |
| test2-037 | igst | 1330326 | (blank) | review | injection_suspected, low_confidence | none | clean | software |
| test2-037 | invoice_total | 8721026 | (blank) | review | injection_suspected, low_confidence | none | clean | software |

#### One pass was right, but its answer was not the one proposed (13)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test2-042 | taxable_value | 4619150 | (blank) | abstain | passes_disagree | hard | blur | software |
| test2-054 | taxable_value | (blank) | 2963250 | review | injection_suspected, passes_disagree, single_read | hard | lowres | composition |
| test2-055 | invoice_number | MM/26-27/588 | MM2627588 | review | passes_disagree, single_read | hard | photo | billbook |
| test2-061 | invoice_date | 2026-11-26 | 2025-11-25 | review | passes_disagree, low_confidence | hard | blur | service |
| test2-061 | taxable_value | 7658550 | (blank) | abstain | passes_disagree, low_confidence | hard | blur | service |
| test2-067 | taxable_value | 5686350 | (blank) | abstain | passes_disagree, low_confidence | mild | photocopy | software |
| test2-067 | round_off | 30 | (blank) | abstain | passes_disagree | mild | photocopy | software |
| test2-081 | amount_in_words | 9072184 | (blank) | abstain | passes_disagree | hard | stamp | bilingual |
| test2-095 | taxable_value | 6581050 | (blank) | abstain | passes_disagree, low_confidence | none | clean | software |
| test2-097 | buyer_name | rituvan enterprises | rituvan enterprines | review | passes_disagree, single_read, low_confidence | mild | stamp | bilingual |
| test2-104 | amount_in_words | 5279350 | (blank) | abstain | passes_disagree | hard | photo | software |
| test2-105 | taxable_value | (blank) | 2520200 | review | passes_disagree, single_read, low_confidence | hard | stamp | composition |
| test2-108 | taxable_value | 5360475 | (blank) | abstain | passes_disagree | hard | stamp | classic |

#### Passes disagree and none is right (7)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test2-005 | buyer_gstin | 19SSQZF7289M1ZM | 199SQZF7289W1ZM | review | gstin_format, passes_disagree, single_read, low_confidence | hard | blur | software |
| test2-040 | buyer_gstin | 37YWMZK6456J1ZO | 37YWMZK6456J1Z0 | review | gstin_check_digit, passes_disagree, low_confidence | hard | photocopy | service |
| test2-061 | buyer_name | nilvani emporium | nilkami emporium | review | passes_disagree, low_confidence | hard | blur | service |
| test2-061 | buyer_gstin | 09UQSZM2676F1Z6 | 09UQZ52M2676F126 | review | gstin_format, passes_disagree, single_read, low_confidence | hard | blur | service |
| test2-068 | supplier_gstin | 10YVGZD0438V2Z8 | 10YVGVZD0438VZ28 | review | gstin_format, passes_disagree, single_read, low_confidence | hard | blur | composition |
| test2-082 | igst | 17893 | 11893 | review | total_mismatch, passes_disagree, low_confidence | hard | lowres | billbook |
| test2-110 | buyer_name | malhaar traders | neelkanth vihan home needs | review | passes_disagree | mild | stamp | classic |
