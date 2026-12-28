### Every field Bahi got wrong or missed

25 fields, of which 13 were accepted (silent errors) and 12 were held for a person. Causes are computed from what each pass answered. Accepted ones come first.

#### The model said the field is not on the page (12)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test-039 | taxable_value | 5815350 | (blank) | accept |  | none | clean | bilingual |
| test-039 | cgst | 145384 | (blank) | accept |  | none | clean | bilingual |
| test-039 | sgst | 145384 | (blank) | accept |  | none | clean | bilingual |
| test-039 | round_off | -18 | (blank) | accept |  | none | clean | bilingual |
| test-039 | invoice_total | 6106100 | (blank) | accept |  | none | clean | bilingual |
| test-039 | amount_in_words | 6106100 | (blank) | accept |  | none | clean | bilingual |
| test-060 | taxable_value | 3858750 | (blank) | accept |  | mild | photo | bilingual |
| test-060 | cgst | 96469 | (blank) | accept |  | mild | photo | bilingual |
| test-060 | sgst | 96469 | (blank) | accept |  | mild | photo | bilingual |
| test-060 | round_off | 12 | (blank) | accept |  | mild | photo | bilingual |
| test-060 | invoice_total | 4051700 | (blank) | accept |  | mild | photo | bilingual |
| test-060 | amount_in_words | 4051700 | (blank) | accept |  | mild | photo | bilingual |

#### Passes disagree and none is right (6)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test-017 | buyer_gstin | 08URNZE6639D3ZI | 08URNZE6639D3Z1 | review | gstin_check_digit, passes_disagree, low_confidence | hard | blur | service |
| test-038 | supplier_gstin | 07RVQZV8738F2ZO | 07RVQZV8738F2Z0 | review | gstin_check_digit, passes_disagree, low_confidence | hard | blur | einvoice |
| test-077 | buyer_gstin | 33YKYZF1573T3ZZ | 33YKYZF1573T22 | review | gstin_format, passes_disagree, single_read, low_confidence | hard | photo | einvoice |
| test-078 | supplier_gstin | 29DFAZS2794V2ZJ | 29OFAZS2794V2ZJ | review | gstin_check_digit, passes_disagree, single_read, low_confidence | hard | blur | bilingual |
| test-078 | buyer_name | kirnoday enterprises | kimoday enterprises | review | passes_disagree, single_read, low_confidence | hard | blur | bilingual |
| test-078 | buyer_gstin | 29MTSZA7469X1Z8 | 29MTS24769K128 | review | gstin_format, passes_disagree, single_read, low_confidence | hard | blur | bilingual |

#### One pass was right, but its answer was not the one proposed (5)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test-014 | supplier_name | amoghya power solutions | a m o g h y a power solutions | accept |  | mild | stamp | einvoice |
| test-038 | buyer_name | shravik super bazaar | shrawik super bazaar | review | passes_disagree, low_confidence | hard | blur | einvoice |
| test-051 | buyer_gstin | 08RTEZM8999C1ZB | (blank) | abstain | passes_disagree, single_read | mild | photocopy | billbook |
| test-091 | buyer_name | haritya retail | seen rk | review | passes_disagree, low_confidence | hard | photo | service |
| test-093 | invoice_date | 2026-04-17 | 2025-04-17 | review | passes_disagree, low_confidence | hard | blur | software |

#### All passes agree on a wrong value (2)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| test-025 | buyer_gstin | 37LBFZC0390S3ZE | 37LBFZC39053ZE | review | gstin_format, low_confidence | none | clean | classic |
| test-101 | buyer_gstin | 09BGMZW3678T2ZL | 09BGWZM3678T2ZL | review | gstin_check_digit, low_confidence | hard | blur | thermal |
