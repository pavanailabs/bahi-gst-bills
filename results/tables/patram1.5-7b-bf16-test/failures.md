### Every field Bahi got wrong or missed

16 fields, of which 8 were accepted (silent errors) and 8 were held for a person. Causes are computed from what each pass answered. Accepted ones come first.

#### The model said the field is not on the page (7)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test-039 | taxable_value | 5815350 | (blank) | accept |  | none | clean | bilingual |
| test-060 | taxable_value | 3858750 | (blank) | accept |  | mild | photo | bilingual |
| test-060 | cgst | 96469 | (blank) | accept |  | mild | photo | bilingual |
| test-060 | sgst | 96469 | (blank) | accept |  | mild | photo | bilingual |
| test-060 | round_off | 12 | (blank) | accept |  | mild | photo | bilingual |
| test-060 | invoice_total | 4051700 | (blank) | accept |  | mild | photo | bilingual |
| test-060 | amount_in_words | 4051700 | (blank) | accept |  | mild | photo | bilingual |

#### Passes disagree and none is right (6)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test-038 | supplier_gstin | 07RVQZV8738F2ZO | 07RVQZV8738F2Z0 | review | gstin_check_digit, low_confidence | hard | blur | einvoice |
| test-038 | buyer_gstin | 23LQUZC0589V3ZY | 23LQUZC0589W3ZY | review | gstin_check_digit, passes_disagree, single_read, low_confidence | hard | blur | einvoice |
| test-043 | supplier_gstin | 07JYEZS0385W1ZK | 07JYZS0385W1ZK | review | gstin_format, passes_disagree, single_read, low_confidence | hard | stamp | billbook |
| test-077 | buyer_gstin | 33YKYZF1573T3ZZ | 33KYKZF1573T3Z2 | review | gstin_check_digit, passes_disagree, single_read, low_confidence | hard | photo | einvoice |
| test-078 | buyer_name | kirnoday enterprises | kimoday enterprises | review | passes_disagree, low_confidence | hard | blur | bilingual |
| test-078 | buyer_gstin | 29MTSZA7469X1Z8 | 29MTSZA7469K1Z8 | review | gstin_check_digit, passes_disagree, low_confidence | hard | blur | bilingual |

#### One pass was right, but its answer was not the one proposed (2)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test-081 | supplier_name | malhaar general stores | rituvan emporium | review | passes_disagree, low_confidence | mild | lowres | einvoice |
| test-118 | buyer_name | malhaar super bazaar | mlahaar super bazaar | review | passes_disagree, low_confidence | mild | photo | einvoice |

#### All passes agree on a wrong value (1)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test-038 | buyer_name | shravik super bazaar | shrawik super bazaar | accept |  | hard | blur | einvoice |
