# Bahi: sourced facts for the write-up

All sources read on **28 December 2026**. Text in double quotation marks is verbatim (apart from line breaks and marked omissions); the rest is our summary. "Safe to say" is the most the source supports.

## 1. Input tax credit (ITC) conditions

**1a. CGST Act s.16(2)(a), (aa).** CBIC, consolidation dated 28-09-2022: https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/acts/2017_CGST_act/documents/Central_Goods_and_Services_Tax_Act__2017_28-September-2022.html
> "(a) he is in possession of a tax invoice or debit note issued by a supplier registered under this Act, or such other tax paying documents as may be prescribed; (aa) the details of the invoice or debit note referred to in clause (a) has been furnished by the supplier in the statement of outward supplies and such details have been communicated to the recipient of such invoice or debit note in the manner specified under section 37;"

Safe to say: ITC on an invoice needs the invoice itself, and the supplier must have reported it so that it reaches the buyer. (Other conditions also apply. Secondary sources say s.38 was amended from 1-10-2025, after this consolidation; Notification 16/2025-CT not read.)

**1b. CGST Rules r.36(2) proviso and r.36(4).** CBIC: https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter5/rule36_v1.00.html
> "if the said document does not contain all the specified particulars but contains the details of the amount of tax charged, description of goods or services, total value of supply of goods or services or both, GSTIN of the supplier and recipient and place of supply in case of inter-State supply, input tax credit may be availed"
> "(4) No input tax credit shall be availed ... unless,- (a) the details of such invoices or debit notes have been furnished by the supplier in the statement of outward supplies in FORM GSTR-1, as amended in FORM GSTR-1A if any, or using the invoice furnishing facility; and (b) the details of input tax credit in respect of such invoices or debit notes have been communicated to the registered person in FORM GSTR-2B"

Safe to say: An invoice the supplier must report gives no credit until it appears in the buyer's GSTR-2B. A missing particular does not always kill the credit if the core fields listed in the proviso are there.

**1c. Time limit, s.16(4)** (same Act link as 1a). Credit cannot be taken "after the thirtieth day of November following the end of financial year to which such invoice or debit note pertains or furnishing of the relevant annual return, whichever is earlier."
Safe to say: A bill that is missed or unmatched has a deadline for its credit.

**1d. When claimed credit exceeds GSTR-2B, r.88D.** CBIC: https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter9/rule88d_v1.00.html
Where ITC availed in GSTR-3B exceeds GSTR-2B "by such amount and such percentage, as may be recommended by the Council", the person is intimated in DRC-01C and directed to "(a) pay an amount equal to the excess input tax credit ... along with interest payable under section 50 ... or (b) explain the reasons for the aforesaid difference ... within a period of seven days."

Unpaid and unexplained (or unacceptably explained) amounts are "liable to be demanded" under s.73, 74 or 74A.
Safe to say: The purchase register itself is not filed. A wrong entry creates reconciliation work and a risk of wrong or missed credit. An excess claim above a set threshold can trigger a notice with seven days to pay or explain. It is not an automatic penalty.
Proportion: GSTN's report (section 4 link, p.12) shows 92,456 DRC-01B/01C notices from June 2025 to May 2026 (our sum). That mixes tax-liability and ITC mismatches, so do not call ITC notices common.

**1e. Supplier does not pay, r.37A.** CBIC: https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter5/rule37a_v1.00.html
If the supplier reported the invoice but has not filed GSTR-3B by 30 September after the financial year, the credit "shall be reversed" by the buyer by 30 November; it may be re-availed once the supplier files.

Safe to say: Appearing in GSTR-2B is necessary but not always the end of the matter.

**1f. Invoice Management System (IMS).** GSTN: https://tutorial.gst.gov.in/userguide/returns/FAQ_IMS_Dashboard.htm and https://tutorial.gst.gov.in/downloads/news/revised_advisory_on_ims.pdf (2024 guidance; later advisories change details)
> "records with 'No Action' will be deemed accepted at the time of GSTR-2B generation." / "Reject –Rejected records will become part of 'ITC Rejected' section of respective GSTR 2B."

Safe to say: On the GST portal a buyer can accept, reject or keep pending a supplier's invoice; untouched ones are treated as accepted. (Portal guidance; not traced to a rule.)

Pending: CGST (Amendment) Bill 2026 adds a s.16(7) on late-reported invoices (https://prsindia.org/files/bills_acts/bills_parliament/2026/CGST_(A)_Bill_2026.pdf). A Bill, not law.

## 2. Mandatory contents (our fields)

**2a. Tax invoice, r.46.** CBIC: https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter6/rule46_v1.00.html
Selected clauses, verbatim (the rule is subject to r.54 and provisos):
> "(a) name, address and Goods and Services Tax Identification Number of the supplier; (b) a consecutive serial number not exceeding sixteen characters, in one or multiple series ... unique for a financial year; (c) date of its issue; (d) name, address and Goods and Services Tax Identification Number or Unique Identity Number, if registered, of the recipient;"
> "(g) Harmonised System of Nomenclature code for goods or services; (h) description of goods or services; (i) quantity in case of goods and unit or Unique Quantity Code thereof; (j) total value of supply of goods or services or both; (k) taxable value of the supply of goods or services or both taking into account discount or abatement, if any;"
> "(l) rate of tax (central tax, State tax, integrated tax, Union territory tax or cess); (m) amount of tax charged in respect of taxable goods or services (...); (n) place of supply along with the name of the State, in the case of a supply in the course of inter-State trade or commerce;"

Other clauses cover unregistered buyers (e, f), delivery address (o), reverse charge (p), signature (q; not required for an electronic invoice under the IT Act 2000), IRN QR code (r) and a non-e-invoicing declaration (s).
Safe to say: Bahi's header, tax and line fields follow Rule 46.

**2b. Bill of supply, r.49.** CBIC: https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter6/rule49_v1.00.html
> "(a) name, address and Goods and Services Tax Identification Number of the supplier; (b) a consecutive serial number not exceeding sixteen characters ... unique for a financial year; (c) date of its issue; (d) name, address and Goods and Services Tax Identification Number or Unique Identity Number, if registered, of the recipient;"
> "(g) value of supply of goods or services or both taking into account discount or abatement, if any;"

Also HSN code (e), description (f) and signature (h). The listed particulars include no tax rate or tax amount.
Composition dealers, s.10(4) (Act link in 1a): "shall not collect any tax from the recipient on supplies made by him nor shall he be entitled to any credit of input tax."
Safe to say: A composition dealer charges the buyer no GST, so Bahi should not book ITC from such a bill.

## 3. Interest on wrong credit

**3a. s.50(3)** (Act link in 1a):
> "Where the input tax credit has been wrongly availed and utilised, the registered person shall pay interest ... at such rate not exceeding twenty-four per cent. as may be notified"

r.88B(3) runs it from utilisation to reversal or payment: https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter9/rule88b_v1.00.html
**3b. Rate.** Notification 13/2017-CT set 24% for s.50(3) (copy hosted by Pharmexcil: https://pharmexcil.com/docs/GST/GSTCenTaxNot13280617.pdf). Finance Bill 2022, Sixth Schedule (Ministry of Finance: https://www.indiabudget.gov.in/budget2022-23/doc/Finance_Bill.pdf): in that notification "for the figures '24', the figures '18' shall be substituted", effective 1 July 2017.
Safe to say: Credit wrongly taken **and used** carries 18% a year interest. (We read the Bill, not the enacted Act or a consolidated notification.) Penalty provisions were not researched; quote no penalty figure.

## 4. Scale

GSTN, "9 Years of GST: A Statistical Report": https://tutorial.gst.gov.in/offlineutilities/gst_statistics/9YearsReport.pdf
- As on 30 June 2026 (p.3): "TOTAL ACTIVE TAXPAYERS 1,67,14,646"; "1,48,70,332 NORMAL TAXPAYERS"; "13,55,180 COMPOSITION TAXPAYERS".
- p.13, "Turnover at GSTIN level for FY 2025-26; 'Upto 5 Lakhs' excludes nil-filers": grand total 1,13,30,245 taxpayers, 43,91,32,942 invoices for Mar-26.

Our arithmetic on the p.13 slabs up to ₹5 crore: 1,00,40,117 GSTINs (88.6%), but only 11,51,22,195 March invoices (26.2%).
Safe to say: India had about 1.67 crore active GST registrations in June 2026, including 13.55 lakh composition taxpayers. About 89% of GSTINs in GSTN's turnover table were at or under ₹5 crore; they reported about 26% of March 2026 invoices. ("Small = up to ₹5 crore" is our definition, not an official MSME class.)

## 5. E-invoicing threshold

Notification 10/2023-CT, CBIC, hosted by the GST Council: https://www.gstcouncil.gov.in/sites/default/files/2024-05/10ct_eng.pdf
> "with effect from the 1st day of August, 2023, for the words 'ten crore rupees', the words 'five crore rupees' shall be substituted."

Rule 46(s) (link in 2a) refers to turnover "in any preceding financial year from 2017-18 onwards". Rule 48(4) allows exemptions by notification: https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter6/rule48_v1.00.html
Safe to say: E-invoicing applies to notified businesses with aggregate turnover above ₹5 crore (some classes are exempt). Smaller suppliers need not generate an IRN or QR-coded e-invoice. (We saw no later change, but did not search exhaustively. The test looks at any year since 2017-18, so the 89% in section 4 is **not** the share exempt.)
Caveat for the pitch: registered suppliers' GSTR-1 entries still reach GSTR-2B as data, whether or not they e-invoice. Do not claim no digital data exists.

## 6. How bills are typed today, time and error rates

**No independent Indian study or official survey found** on how small practices enter bills, minutes per invoice, or invoice typing error rates. Do not state a number for these.
Only general evidence: Barchard & Pace, Computers in Human Behavior 27(5), 2011 (abstract: https://online210.psych.wisc.edu/wp-content/uploads/PSY-210_Unit_Materials/PSY-210_Unit05_Materials/Barchard_abstract_CHB_2011.pdf)
> "195 undergraduates were randomly assigned ... Visual checking resulted in 2958% more errors than double entry, and was not significantly better than single entry."

Safe to say: In a lab study with students entering data sheets, checking by eye was no significant improvement on typing once. It was not about accountants or invoices.
Vendor marketing (label as such): Tally says TallyIra can "Save 80% of your time spent on manual data entry" (https://tallysolutions.com/tally-ira/).

## 7. Confidentiality

**7a. Chartered Accountants Act 1949, Second Schedule, Part I, Clause (1)**, as reproduced in ICAI study material: https://resource.cdn.icai.org/87926bos-aps2168-ch19.pdf
> "A chartered accountant in practice shall be deemed to be guilty of professional misconduct, if he discloses information acquired in the course of his professional engagement to any person other than his client so engaging him, without the consent of his client or otherwise than as required by any law for the time being in force;"

Safe to say: A practising CA who discloses client information without consent or legal requirement commits professional misconduct. Nothing read says cloud upload is prohibited, and this does not bind non-CA bookkeepers.
Note: ICAI says its 13th edition Code of Ethics applies from 1 April 2026 (https://icai.org/post/revised-code-of-ethics-13th-edition). We could not read its confidentiality text (login needed).

**7b. DPDP Act 2023**, MeitY: https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf
> s.2(t) "'personal data' means any data about an individual who is identifiable by or in relation to such data"; s.8(5) a Data Fiduciary shall protect personal data "including in respect of any processing undertaken by it or on its behalf by a Data Processor, by taking reasonable security safeguards"

PIB on the Rules notified November 2025 (https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf): "an eighteen-month period for phased compliance."
Safe to say: Bills can contain personal data (for example a proprietor's details), and the law requires safeguards, including for outside processors; main duties are being phased in. It does not ban cloud processing.

## 8. Alternatives (vendors' own pages; prices exclude GST unless stated)

| Product | Price as shown | Needs | Online or offline | Source |
|---|---|---|---|---|
| Tally Docs by Ira | 100 free pages; 500 pages ₹1,000 (offer ₹500); unlimited ₹19,998 (offer ₹9,999); packs valid 1 year | TallyPrime licence, active TSS, Release 7.1 (FAQ says 7.0); India | Not stated outright; FAQ hints at a network link (below) | https://tallysolutions.com/tally-ira/ and https://help.tallysolutions.com/tally/docs-by-ira-faq/ |
| Vyapar TaxOne (was Suvit) | Not public: "Sign Up to Unlock Pricing" | Tally integration | Not stated | https://taxone.vyapar.com/pricing |
| TrulyInvoice | ₹399/month for 1,000 pages; ₹599/month for 2,000 (GST treatment not checked) | Tally connector | Not stated ("local database sync" refers to the connector) | https://www.trulyinvoice.com/pricing |

Tally FAQ: "the network used by your cloud service provider may need to be allowed on our side before you can use Docs by Ira in TallyPrime."
Tally's quote: "Limited Offer: Go Unlimited or Pay Just ₹1 Per Page." Also: "Your documents and business data are used only to process your work." (https://tallysolutions.com/tally/docs-by-ira-ai-invoice-processing/)
Tally also advertises exceptions "highlighted for review before posting", so flagging doubtful fields is not unique.
Safe to say: AI bill-reading already costs about ₹1 per page or less on some offers, so Bahi should not rest its case on price. Bahi's case is offline use and keeping client files on the laptop.
Uncertain: verify before writing "these need internet". Do not claim that no offline bill reader exists; we did not survey that.
