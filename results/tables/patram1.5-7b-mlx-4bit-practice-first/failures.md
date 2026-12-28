### Every field Bahi got wrong or missed

11 fields, of which 5 were accepted (silent errors) and 6 were held for a person. Causes are computed from what each pass answered. Accepted ones come first.

#### The model said the field is not on the page (5)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| practice-012 | invoice_total | 1624900 | (blank) | accept |  | mild | photocopy | bilingual |
| practice-012 | amount_in_words | 1624900 | (blank) | accept |  | mild | photocopy | bilingual |
| practice-015 | cgst | 574079 | (blank) | accept |  | mild | photo | software |
| practice-015 | sgst | 574079 | (blank) | accept |  | mild | photo | software |
| practice-015 | taxable_value | 6378650 | (blank) | abstain | low_confidence | mild | photo | software |

#### One pass was right, but its answer was not the one proposed (4)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| practice-011 | round_off | 0 | (blank) | accept | passes_disagree | hard | blur | software |
| practice-004 | buyer_name | malhaar enterprises | maihaar enterprises | review | passes_disagree, single_read, low_confidence | hard | photo | classic |
| practice-006 | amount_in_words | 15238638 | (blank) | abstain | passes_disagree | mild | photocopy | bilingual |
| practice-018 | buyer_name | tarangi enterprises | tarangi enterprines | review | passes_disagree, low_confidence | none | clean | service |

#### Passes disagree and none is right (2)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| practice-011 | supplier_gstin | 09VNQZA5830Y1ZS | 09VNVQZA5830Y1ZS | review | gstin_format, passes_disagree, single_read, low_confidence | hard | blur | software |
| practice-012 | buyer_name | shravik enterprises | (blank) | abstain | passes_disagree, single_read, low_confidence | mild | photocopy | bilingual |
