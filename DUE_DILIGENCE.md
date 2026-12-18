# Due diligence: the tracker against procurement law, published research and other public data

18 December 2026. Covers the national database as it stands (`data/tracker.sqlite`: 49,224 works, 8 districts, 333 of 2,844 offices collected) and the live Barishal site.

How to read the confidence marks: **[P]** read in a primary source (gazette, bdlaws, BPPA document); **[P-tr]** PPR 2025 read through TRW's English translation of the Bangla gazette; **[S]** secondary source; **[U]** not confirmed. "Measured" means computed from the tracker's own database for this review. Nothing in the code or data was changed.

## 1. Main conclusions

1. **The price clustering is the law, not a finding.** Limited tenders (LTM) must be within ±5% of a disclosed estimate and ties are settled by lottery; open tenders (OTM) for domestic works had to be within ±10% of the official estimate from 2016 until 28 September 2025. The tracker's data shows exactly that, and shows the OTM cluster ending when the rule ended.
2. **The legal regime changed on 28 September 2025** (Public Procurement Rules 2025). Every threshold, timeline and price rule differs before and after. The tracker treats 2012 to 2026 as one regime. Flags need a regime switch keyed to the tender's invitation date.
3. **Two flags are comparing against the wrong number.** "Price over twice / under half the estimate" uses the annual-plan estimate, which is a budgeting figure, not the official cost estimate the law's bands refer to. 41% of OTM works awarded during the 10% band sit more than 10% below the plan estimate, which would be illegal against the official estimate. So the plan estimate is routinely higher than the official one.
4. **Three data gaps opened quietly and affect the live site now:**
   - Award pages from 2026 no longer show bids received (70 of 4,756 awards have it). The single-bid flag is blind for 2026.
   - Contract (eCMS) records thin out after 2023: 214 of 4,181 awards from 2024 have one, none from 2025. "Completed", "ongoing" and lateness are unknown for recent works.
   - Limited tenders never appear in the public tender list, so they have no closing date; no timeline check is possible for 40% of works.
5. **New since 2025, and not collected:** award pages now carry beneficial-ownership information (required by law for contracts above Tk 10 lakh). The parser ignores it.
6. **BPPA's citizen portal API is worth adding, for coverage rather than for new fields.** It is open, JSON and covers every office in the country, one request per office. Checked on 18 December 2026 (section 5): its estimate is the plan estimate, its completion date is a planned date, and it has no bid counts; but it lists limited tenders and contracts that e-GP's public pages never show.
7. **The tracker's numbers agree with published research** where they can be compared, which is a good sign for the scraping. Section 4.

## 2. The legal framework and what it means for each part of the tracker

### 2.1 Instruments

| Instrument | In force | Note |
|---|---|---|
| Public Procurement Act 2006 | 31 Jan 2008 | [P] |
| Amendment Acts 2009 (two), 2010 | 2009, 2010 | Introduced the LTM ±5% band, lottery and no-experience rule [P footnotes, S World Bank] |
| Amendment Act 2016 (Act 37) | 1 Aug 2016; World Bank dates practice to Dec 2016 | OTM ±10% band for domestic works; lottery banned in OTM; LTM works ceiling Tk 3 crore [P] |
| Public Procurement Rules 2008 | 2008 to 27 Sep 2025 | Amended 2009, 2018, 2021 (others unconfirmed) |
| BPPA Act 2023 | Sep 2023 | CPTU became BPPA [S] |
| Amendment Ordinance 2025, ratified by Amendment Act 2026 (Act 41) | effective 28 Sep 2025 | Abolished the OTM band; e-GP mandatory; all procurement plans on e-GP [P] |
| **Public Procurement Rules 2025** (SRO 388) | **28 Sep 2025** | Replaces PPR 2008. Tenders invited before that date finish under PPR 2008 [P, S] |
| Second Amendment Act 2026 (Act 112) | gazetted 22 Nov 2026, **not yet in force** | Two-envelope OTM scored 80% technical / 20% price. Watch for commencement [S] |

Could not be read: the consolidated PPR 2008 "with all amendments to January 2019" (file too large), so RFQ and direct-purchase ceilings for 2012 to 2025 are unverified.

### 2.2 Price rules, and what the tracker's data shows

| Regime | Rule | Tracker data (works only, measured) |
|---|---|---|
| LTM, 2009 to today | Estimate disclosed; tender more than 5% above or below is cancelled; ties by lottery; no experience needed. Ceiling Tk 2 crore, Tk 3 crore from 2016, Tk 5 crore from 28 Sep 2025 [P, P-tr] | 66 to 77% of LTM awards at exactly 0.95 every year since FY 2019-20, still 77% in FY 2026-27. Average 50 to 110 bids per tender. Largest LTM award ever Tk 2.88 crore; none over the ceiling |
| OTM domestic works, 2016 to 27 Sep 2025 | Tender more than 10% above or below the official estimate is cancelled. Does not apply to international tenders or to World Bank / ADB financed packages [P, S] | Share at exactly 0.90: 2% in FY 2015-16, 13% in FY 2016-17, 20 to 30% through FY 2024-25. Donor-funded: 8%, against 22% for government-funded |
| OTM from 28 Sep 2025 | Band abolished. Floor is a computed "significantly low price" (mix of the average bid, the estimate and an e-GP price index, less one standard deviation); more than 10% above the estimate is non-responsive; a sole responsive tender more than 20% from the estimate is rejected [P-tr, S] | Share at 0.90 falls to about 1% from January 2026. 81% of FY 2026-27 OTM awards are more than 10% below the plan estimate. 10 of 1,223 are more than 10% above it |

What follows:

- **Do not present 0.95 or 0.90 as suspicious.** `SCRAPING_FINDINGS.md` already suspects this; the wording on the site and in the README should say it outright and cite the rule.
- **In a band regime, price tells you nothing about collusion.** The signal moves to who wins. For LTM, where the winner is drawn by lottery, a contractor's expected wins at an office are roughly the sum of 1/bidders over the tenders it entered. Bid lists are not public, so the usable version is: wins per office far above what an even lottery over the usual bidder count would give.
- **After September 2025, clustering becomes a real flag.** If OTM awards bunch at any fixed ratio again, that is no longer explained by law.
- **`hi` and `lo` flags (price over 2x / under 0.5x the estimate).** 258 works awarded inside a band regime carry one. Against the official estimate that is legally impossible, so these are plan-estimate errors, package changes or mismatched links, not price anomalies. Relabel them "plan estimate does not match the contract". The citizen portal's `estcost` turned out to be the plan estimate too (section 5), so no public source of the official estimate has been found.

### 2.3 Flag by flag

| Flag | Legal position | Verdict |
|---|---|---|
| `sb` single bid | A single responsive tender is valid if the tender was widely advertised and the price is reasonable (PPR 2008 r.98; PPR 2025 r.118) [P, P-tr]. From Sep 2025 a sole tender more than 20% from the estimate must be rejected [S] | Keep as a lead. Add: (a) compare within regime and method, (b) "effective single bid", where several were received but only one was responsive: 1,826 OTM works on top of the 4,404 plain single bids (measured), (c) post-2025 sole tender outside ±20%. Fix the 2026 blind spot first |
| `hi` / `lo` | See 2.2 | Relabel; do not call it a price flag |
| `sd` 5+ awards, one contractor, one office, one day | No rule against it. LTM lotteries are often run in batches, so same-day awards are normal | Weak as it stands (2,438 works flagged). Restrict to OTM, or replace with the lottery test above for LTM |
| `dm` 25%+ of an office's value | No rule. Open Contracting's example threshold is 40%; TIB screens at 60% of an office's tenders with 20+ works | Keep, but add a concentration index (HHI) per office and year, and show the national benchmark (section 4) |
| `rt` 3rd tender or later | Rejecting all tenders needs approval of the head of the procuring entity on listed grounds; before re-tendering the estimate and conditions must be reviewed (PPR 2008 r.33 to 34) [P]. No cap on the number of rounds found [U] | Sound. Could add: did the estimate change between rounds? |
| `ra` plan package awarded again | No specific rule found | Sound as a lead |
| Plan packages never tendered | Before Sep 2025 only packages of Tk 1 crore and above had to be published; since then every plan must be on e-GP [P] | Sound. After Sep 2025 a missing plan is itself a compliance gap worth showing |
| Late completion | Engineer may extend up to 20% of contract time (30% under PPR 2025); more needs higher approval. Damages 0.03 to 0.05% a day, capped at 10% [P, P-tr] | Extensions are lawful and not published, so "late" may be "extended". Say so on the site. Benchmark: 70% of contracts finish late, average +150 days (World Bank 2020) |

### 2.4 Checks the law makes possible that the tracker does not run

| Check | Rule | Measured now |
|---|---|---|
| Short tender period (OTM) | PPR 2008: 14 days minimum, 21 days above about Tk 2 crore, 28 days above Tk 5 crore; re-tenders about half [P-draft, S]. PPR 2025: 10 / 14 / 21 / 28 days by value, re-tender 7 / 10 / 14 [P-tr] | 753 of 21,500 OTM works under 14 days before Sep 2025; 315 of 1,558 with estimates over Tk 5 crore under 28 days. Re-tenders need separating out before flagging (267 of the short ones are known re-tenders) |
| Decision time (closing to award) | PD approval 4 weeks, ministry 9, cabinet committee 10+ [P-draft]. Tender validity 60 to 120 days | OTM: 470 under 7 days; 1,112 over 120 days, i.e. beyond normal validity |
| Award to signing | Signing within 28 days of award notice (14 for LTM from 2018) [P] | Every one of 40,789 works shows 0 to 7 days. Either e-GP's "notification of award" date is really a later step, or it is entered at signing. The citizen portal gives different contract dates for the same tenders (section 5). Do not build a flag on this until the dates are understood |
| Splitting under a ceiling | LTM ceiling Tk 3 crore (Tk 5 crore now) | No sharp bunching below Tk 3 crore in plan estimates (measured). 16 LTM works have plan estimates above Tk 3 crore: check individually |
| Method changes | LTM needs prior approval of the head of entity | Already reported in `analyse_app.py` (138 planned LTM, tendered OTM); not shown on the site |
| Award published at all | From Sep 2025: every contract above Tk 10 lakh, with beneficial ownership, within 3 days of signing [P-tr] | Not tracked. A tender past its validity with no award page is now a compliance lead |

## 3. Data gaps found in the tracker itself (measured)

| Gap | Size | Cause | Fix |
|---|---|---|---|
| Bids received missing for 2026 | 70 of 4,756 awards | e-GP's new award layout dropped the fields | Look for bid counts elsewhere (tender opening report; citizen portal). Until then show "not published" rather than no flag |
| Beneficial ownership not read | All awards since late 2025 | Field not in `AWARD_FIELDS` in `tracker/egp.py` | Add it. Names of people: decide the privacy line first (section 6) |
| Contract status after 2023 | 2024: 5% have a record; 2025: 0% | eCMS records appear late or not at all | Citizen portal completion endpoint; state coverage by year on the site |
| Contractor ID | 37% of awarded works overall; near-complete for 2026, sparse before | Old layout had no ID | Citizen portal contract rows; e-GP registered-tenderer search (not yet tested) |
| LTM, RFQ tenders absent from tender list | 20,300 works known only from awards | e-GP does not list them publicly | No closing date, so no timeline checks. State it |
| Several lots, one work | Only the last lot kept | Design choice | Sum lots, or one work per lot; otherwise values are understated |
| Goods and services mixed in | 4,426 goods, 11 services of 49,224 | No filter | Exclude from works-only statistics and price analyses |
| Direct purchases and quotations | 2 DPM, 648 RFQ works | Mostly never published | Citizen portal plan rows include DPM; BPPA manual award lists |
| No payments, variations, extensions | All works | Not published anywhere found | None available. Variation is capped at 15% (10 to 30% with approval from 2025), so final cost can differ from the tracked value by that much |
| Location | 76% at upazila or district level | Only LGED road IDs give geometry | RHD GIS server (section 5) |
| Inflation index | CPI | No construction index in use | BBS building materials index from 2021 (section 5) |

## 4. Benchmarks: how the tracker compares with published research

| Measure | Published | Tracker (8 districts) |
|---|---|---|
| Single bid, OTM | 26% (TIB 2023, 455,633 awards 2012 to 2023); OTM works 32 to 38% in FY 2017-18 and 2018-19 (World Bank 2020) | 14 to 25% by year for OTM works to FY 2023-24; 8% in FY 2024-25 |
| Single bid, LTM | 11% (TIB 2023); 14% (World Bank) | 4 to 6% in most years; 14 to 20% in FY 2017-18 and 2018-19 |
| Average bids | OTM 3.5, LTM 48 (TIB 2023) | OTM 3.1 to 5.5; LTM 27 to 109 |
| OTM awarded at exactly minus 10% | "Majority" nationally after Dec 2016 (World Bank) | 20 to 30% against the plan estimate. Lower because the plan estimate is not the official estimate |
| LTM at minus 5%, by lottery | All (World Bank) | 66 to 77% at exactly 0.95 |
| Top 5% of contractors' share of value | Local Government Division 51%, Roads and Highways 69%, Water Resources 61% (TIB 2025, 2015 to 2024) | Not computed. Easy to add |
| Tender period | 19.5 days mean on e-GP (World Bank working paper 10390, LGED / RHD / BWDB, 2011 to 2016) | OTM mean 21 days |
| Late contracts | 70%, average +150 days (World Bank 2020) | 35% of completed works more than 30 days late; mean +83 days. Lower, and the missing recent records may be the reason |
| Rural road cost | Tk 70 lakh to 1.2 crore per km (press reports of LGED figures, about 2020) | Median Tk 1.18 crore per km for LGED road improvement in FY 2025-26 prices |

Methods from the literature worth adopting:

- **TIB 2025**: joint-venture networks (firms as nodes, shared JVs as links, then community detection). It found JV value about five times what the same firms won alone. The tracker already splits JV names; the network view is a short step.
- **TIB 2025**: turnover of an office's top-10 contractors before and after a change of mayor or minister. The 5 August 2024 change of government is a natural break; compare with normal year-to-year turnover.
- **Open Contracting Partnership 2024**, 73 red flags. Its default threshold is a statistical fence within each procurement method (beyond 1.5 times the interquartile range), not a fixed number. Computable from fields the tracker has and not yet computed: short submission period, decision period too short or long, effective single bid, heavy disqualification by office, falling bidder numbers, concentration index, rising JV share, small first contract followed by a large one, contractor winning across unrelated work types.
- Not computable: anything needing losing bidders' names or prices (co-bidding, bid rotation, price gaps). Public award notices do not name them.

Not found: any published single-bid series by agency and year; any official LGED cost per km; a peer-reviewed study of the lottery or the price band.

## 5. Other public sources that would fill gaps

All were opened and returned data on 18 December 2026 unless marked. Ranked by value for effort.

| # | Source | Fills | Join key | Effort | Caveat |
|---|---|---|---|---|---|
| 1 | **BPPA citizen portal API**, `https://citizen.bppa.gov.bd/api/cz-egp/public/` (`tender/search`, `contract/search`, `ocds/{noaIssueId}`) | Limited tenders e-GP shows no page for (failed rounds), contracts e-GP's award search does not list, national lists in one request per office | Tender ID; contracts by office + package no., else the OCDS record | Low (done: `tracker/portal.py`) | Last sync 20 July 2026. Verified: `estcost` equals the plan estimate (388 of 394 tenders), not the official estimate; `tender/completion` holds planned dates (some after the sync date), not actual completion; no per-tender bid counts; DPM contracts are near zero nationally (24 in FY 2023-24). `tender/{id}` returns a company phone number: not stored |
| 2 | **Award page: beneficial ownership** (already downloaded) | Owners behind contractors, 2025 on | Tender ID | Low | Personal names |
| 3 | **RHD GIS server**, `https://gis.rhd.gov.bd/server/rest/services/Hosted` | RHD road lines (977), roughness and condition surveys, traffic, ongoing works | Road number (N5, R685, Z-numbers) and chainage from titles | Low to medium | No licence stated. One layer is publicly writable by mistake: read only |
| 4 | **World Bank contract awards API** | Donor-side contract value and supplier for Bank-financed packages | Package number (direct) | Low | Rate limited |
| 5 | **Debarment lists**: BPPA `debarment-list.html`, e-GP `DebarmentRpt.jsp`, World Bank and ADB lists via OpenSanctions | Debarred contractors | Name and district (fuzzy) | Low to medium | Name matching produces false matches; show as "name matches" only |
| 6 | **Planning Commission ADP system**, `https://adp.plancomm.gov.bd/pub/api/apr` | Parent project cost, allocation, cumulative spending, dates | 9-digit project code (already on tender and award pages; the tracker parses `project_code` but does not store it in `works`) | Medium | Only the current year worked through the API; names in Bangla |
| 7 | **BBS Building Materials Price Index and Wage Rate Index**, monthly PDFs | A construction deflator in place of CPI | Month of signing | Medium | Official page starts May 2021; earlier years need another source |
| 8 | **LGED Schedule of Rates 2022** (3rd edition, August 2025), PDFs on lged.gov.bd | Official item rates | Work type | High | The tracker has no bill-of-quantities lines, so only broad per-km checks are possible |
| 9 | IMED e-PMIS public project search (28,331 projects) | Project dates, cost, declared completion | Project name | Medium | No project code; progress data needs login |
| 10 | HDX: OpenStreetMap roads, schools, health facilities; Meta relative wealth index; hazard layers | Need and exposure indicators | Upazila (spatial) | Low to medium | — |
| 11 | BPPA manual award lists; e-GP offline award search | Some RFQ and direct purchases | Reference no. | Medium | Thin, voluntary |
| 12 | Audit reports, cag.org.bd | Audit findings | Agency and year | High | Bangla scans, nothing after 2021 |

Not available anywhere found: payments (iBAS++ is closed), variation orders, time extensions, Review Panel decisions, BWDB embankment geometry (server timed out), company registry (RJSC), RHD schedule of rates (login).

Other projects doing similar work (code hosted on GitHub, READMEs read): `kh-abrar/egp-bangladesh-analysis` (907,405 award notices with bid counts), `Eusha122/Prohori` (892,574 contracts with debarment matching), `Safius-Sifat/Govwatch` (MIT licence). Worth comparing totals against, and worth contacting.

## 6. Publishing risk

- The tracker's wording ("leads to check, not findings") matches Open Contracting's guidance. Keep describing patterns, never conduct, and keep the source link on every record.
- A flag that fires on most records is noise: at present 16% of works carry a flag, 30% of those from the same-day rule alone.
- Bangladesh's online defamation offence was repealed with the Cyber Security Ordinance 2025, but its 2026 status is reported inconsistently, and criminal defamation under the Penal Code remains. Before publishing ownership names or debarment matches nationally, get a Bangladeshi lawyer to check current law. This review is not legal advice.
- Personal data: contractor addresses are already scrubbed. Apply the same rule to phone numbers from the citizen portal and decide deliberately on beneficial-owner names.

## 7. Recommended order of work

1. Regime-aware flags: a regime table keyed to invitation date (pre-2016, 2016 to 27 Sep 2025, after), rewording of the price findings, relabelled `hi` / `lo`, effective single bid, works-only filter.
2. Parse beneficial ownership; handle the missing 2026 bid counts openly.
3. Citizen portal collector; verify `estcost` and the date fields against e-GP; use it for completion status and national coverage.
4. Timeline flags (tender period by value and regime; decision time), once closing dates for re-tenders are separated.
5. Store `project_code`; link to the ADP system and World Bank awards.
6. RHD geometry and road condition.
7. Concentration benchmarks, JV networks, turnover around August 2024.
8. Construction deflator from 2021.

## 7a. Done so far (18 December 2026)

- Items 1 and 2 of section 7: rule regimes (`tracker/rules.py`), price flags only outside price bands with a data note inside them, "one responsive bid", the lottery test, same-day rule limited to open tenders, works-only price card, corrected legal citation on the site, beneficial owners parsed (`tracker/owners.py`, count only on the site), and a data note plus a bids row where the award page shows no bid count.
- Item 3 of section 7 (19 December 2026): `tracker/portal.py` collects the citizen portal's tender and contract lists and links them to tenders. Verified that the portal adds no official estimate, bid counts or actual completion dates, but it adds coverage: in Barishal division 4,370 tenders e-GP shows no public page for, and contracts for 3,256 tenders e-GP still lists as "Being processed". Those awards are missing from e-GP's public award search, a publication gap worth reporting (from 28 Sep 2025, awards above Tk 10 lakh must be published within 3 days of signing). Project offices with no home district turned out not to be a gap for the division (SCRAPING_FINDINGS.md).
- Not done from item 1: a works-only filter for the other statistics (goods are now marked `na` on each work, so it can be added), tender-period and decision-time flags (item 4).

## 8. Sources

Law
- Public Procurement Act 2006, consolidated: http://bdlaws.minlaw.gov.bd/act-print-942.html
- Amendment Act 2026: http://bdlaws.minlaw.gov.bd/act-1670.html
- PPR 2025 gazette (Bangla): https://bppa.gov.bd/upload/policyandprocedure/2025-09-29-20-12-59-PPR2025.pdf
- BPPA notice that PPR 2025 is in effect: https://bppa.gov.bd/media-communication/news-1517.html
- PPR 2025, English translation (TRW): https://trw.co/wp-content/uploads/2026/12/public-procurement-rules-2025-english-v3.pdf
- PPR 2008 amendment 2018: https://www.bppa.gov.bd/upload/policyandprocedure/2021-03-08-10-53-13-Amendment-2018(2).pdf
- PPR 2008, English working draft: https://www.bmd.gov.bd/file/2021/02/16/pdf/109897.pdf
- PWD circular on the 2016 Act: https://old.pwd.gov.bd/document/egp/41(165)-10-8-160001.pdf
- Standard tender documents: https://bppa.gov.bd/upload/standarddocument/2025-10-26-15-24-51-e-PW3.pdf and https://bppa.gov.bd/upload/standarddocument/2025-11-10-16-42-50-e-PW2B.pdf
- Rule-change tracker (secondary): https://tenderytics.com/procurement-rules

Research
- World Bank, Assessment of Bangladesh Public Procurement System, 2020: https://documents1.worldbank.org/curated/en/950811591599744079/pdf/Assessment-of-Bangladesh-Public-Procurement-System.pdf
- TIB 2023, e-GP trend analysis 2012 to 2023: https://www.ti-bangladesh.org/images/2023/report/e-gp/e-GP-main-report.pdf
- TIB 2025, market concentration, collusion and political influence: https://ti-bangladesh.org/images/2025/report/e-procurement/Full-Report-e-procurement-in-Bangladesh-market-concentration-collusion-influence-En.pdf
- Blum, Datta, Fazekas and others 2023, World Bank working paper 10390: https://openknowledge.worldbank.org/bitstreams/8572efb8-9177-4022-8782-9bc188ab6ff8/download
- Open Contracting Partnership 2024, Red Flags in Public Procurement: https://www.open-contracting.org/wp-content/uploads/2024/12/OCP2024-RedFlagProcurement-1.pdf
- Cardinal indicator library: https://cardinal.readthedocs.io/en/latest/cli/indicators/index.html

Data: URLs are in section 5.
