### Every field Bahi got wrong or missed

8 fields, of which 0 were accepted (silent errors) and 8 were held for a person. Causes are computed from what each pass answered. Accepted ones come first.

#### One pass was right, but its answer was not the one proposed (4)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| dev-021 | buyer_name | haritya enterprises | haritya enterprinces | review | passes_disagree, low_confidence | hard | photocopy | software |
| dev-024 | buyer_name | anvaya enterprises | anvaya enterprines | review | passes_disagree, low_confidence | hard | stamp | service |
| dev-031 | round_off | 16 | (blank) | abstain | passes_disagree, low_confidence | hard | photo | bilingual |
| dev-036 | buyer_name | shravik traders | ombira utensils | review | passes_disagree, low_confidence | none | clean | software |

#### Passes disagree and none is right (2)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| dev-026 | buyer_gstin | 29CUWZP4886V2Z1 | 29CUWZP4886VZZ1 | review | gstin_check_digit, passes_disagree, single_read, low_confidence | hard | blur | bilingual |
| dev-058 | buyer_gstin | 33WXMZD1571H1ZI | 3WXMZD1571H1ZI | review | gstin_format, passes_disagree, low_confidence | hard | stamp | service |

#### All passes agree on a wrong value (1)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| dev-038 | supplier_gstin | 27VAFZN4447T3ZO | 27VAFZN4447T3Z0 | review | gstin_check_digit, low_confidence | hard | blur | thermal |

#### Text was read but could not be turned into a value (1)

| doc_id | field | truth | value | status | reasons | severity | degradation | layout |
|---|---|---|---|---|---|---|---|---|
| dev-013 | amount_in_words | 11867048 | (blank) | abstain | parse_failed | hard | photocopy | bilingual |
