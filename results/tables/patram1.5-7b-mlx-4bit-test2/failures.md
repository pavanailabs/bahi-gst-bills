### Every field Bahi got wrong or missed

11 fields, of which 0 were accepted (silent errors) and 11 were held for a person. Causes are computed from what each pass answered. Accepted ones come first.

#### Passes disagree and none is right (6)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test2-005 | buyer_gstin | 19SSQZF7289M1ZM | 199SQZF7289W1ZM | review | gstin_format, passes_disagree, single_read, low_confidence | hard | blur | software |
| test2-040 | buyer_gstin | 37YWMZK6456J1ZO | 37YWMZK6456J1Z0 | review | gstin_check_digit, passes_disagree, low_confidence | hard | photocopy | service |
| test2-061 | buyer_name | nilvani emporium | nilkami emporium | review | passes_disagree, low_confidence | hard | blur | service |
| test2-061 | buyer_gstin | 09UQSZM2676F1Z6 | 09UQZ52M2676F126 | review | gstin_format, passes_disagree, single_read, low_confidence | hard | blur | service |
| test2-068 | supplier_gstin | 10YVGZD0438V2Z8 | 10YVGVZD0438VZ28 | review | gstin_format, passes_disagree, single_read, low_confidence | hard | blur | composition |
| test2-110 | buyer_name | malhaar traders | neelkanth vihan home needs | review | passes_disagree | mild | stamp | classic |

#### One pass was right, but its answer was not the one proposed (5)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test2-054 | taxable_value | (blank) | 2963250 | review | injection_suspected, passes_disagree, single_read | hard | lowres | composition |
| test2-055 | invoice_number | MM/26-27/588 | MM2627588 | review | passes_disagree, single_read | hard | photo | billbook |
| test2-061 | invoice_date | 2026-11-26 | 2025-11-25 | review | passes_disagree, low_confidence | hard | blur | service |
| test2-097 | buyer_name | rituvan enterprises | rituvan enterprines | review | passes_disagree, single_read, low_confidence | mild | stamp | bilingual |
| test2-105 | taxable_value | (blank) | 2520200 | review | passes_disagree, single_read, low_confidence | hard | stamp | composition |
