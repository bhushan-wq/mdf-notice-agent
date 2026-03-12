# **MDF Troubled Loan Notice Agent \- Solution Requirements Document**

**Version**: 1.0  
 **Date**: January 17, 2026  
 **Author**: Sean Salas, nuDesk LLC  
 **Status**: Ready for Development

---

## **1\. Problem & Context**

### **1.1 Problem Statement**

Mission Driven Finance's investment management team manually prepares troubled loan notices, consuming 4-6 hours monthly. The process involves manually reviewing delinquency reports, populating Word templates, and tracking notice history in fragmented spreadsheets—creating risk of errors and inconsistent borrower communications.

### **1.2 Current State**

* Staff manually reviews Power BI/Downhome exports to identify delinquent loans  
* Each notice requires manual data entry into Word templates  
* Notice history tracked in separate spreadsheets with no centralized audit trail  
* No automated anomaly detection for data inconsistencies

### **1.3 Business Case**

| Aspect | Details |
| :---- | :---- |
| **Impact of problem** | 4-6 hours/month manual effort; error risk; inconsistent timing |
| **Urgency driver** | Reduced analyst headcount; need operational leverage |
| **Cost of inaction** | Continued manual burden; compliance risk from tracking gaps |

### **1.4 Success Metrics**

| Metric | Current State | Target | How Measured |
| :---- | :---- | :---- | :---- |
| Notice preparation time | 4-6 hours/month | \<1 hour/month | Time tracking |
| Error rate | Unknown | Zero incorrect notices | Audit log review |
| Processing time | Days | \<24 hours export-to-draft | Workflow timestamps |
| Anomaly detection | Manual/none | 100% flagging | Test validation |

### **1.5 Constraints**

* **Timeline**: Prototype by week of Feb 2, 2026; Production March 1, 2026  
* **Budget**: 30 developer hours (with 15-hour buffer)  
* **Dependencies**: CSV export from MDF with required fields; Google Workspace access  
* **Compliance**: Full audit trail required; human review mandatory before send

---

## **2\. Users & Stakeholders**

### **2.1 Primary Users**

| User Type | Description | Key Goals | Technical Level |
| :---- | :---- | :---- | :---- |
| Business Owner (Evren) | Triggers workflow, reviews anomalies | Control timing, approve notices | Medium |
| Operations Lead (Crystal) | Reviews final drafts, sends notices | Ensure accuracy, maintain borrower relations | Low |

### **2.2 Secondary Stakeholders**

* **David Lynn (CEO)**: Audit trail access for compliance/investor inquiries  
* **Kyla Garrison (Product Owner)**: Requirements validation, IT coordination  
* **Joe Pileri (General Counsel)**: Legal review, data validation, notice tracking  
* **Laura Zillmer / Kelsey Kays (Data)**: CSV export generation

### **2.3 User Pain Points**

* Manual identification of which loans need notices  
* Risk of sending notices to wrong borrowers (participant loans, late-fee-only)  
* No single source of truth for notice history  
* Template population is tedious and error-prone

---

## **3\. Solution Approach**

### **3.1 Build vs. Buy Decision**

**Recommendation**: Low-Code Build (Claude Code \+ Google Workspace)

**Rationale**:

* Alternatives evaluated: n8n-only workflow, Zapier, custom Node.js app  
* Why this approach: Claude Code provides rapid prototyping with native Google Workspace integration; embedded AI for anomaly detection without separate API orchestration; chat-based UI natural for CSV upload workflow  
* Trade-offs accepted: Less visual workflow debugging than n8n; dependent on Claude Code platform availability

### **3.2 High-Level Approach**

Build a chat-based interface in Claude Code where users upload a CSV export from the Troubled Loan Dashboard. The system parses the CSV, runs AI-powered anomaly detection, and writes results to a Google Sheet for human review. Upon approval, the system generates PDF notices via Google Apps Script and stages Gmail drafts with attachments. A complete audit log captures all actions.

**Workflow Summary**:

```
[CSV Upload via Chat] 
    → [Parse & Validate] 
    → [AI Anomaly Detection] 
    → [Write to Google Sheet Review Queue]
    → [Human Review & Approval in Sheet]
    → [Generate PDFs via Apps Script]
    → [Create Gmail Drafts]
    → [Update Audit Log]
```

### **3.3 Key Assumptions**

* MDF will provide CSV exports with consistent column headers  
* Google Workspace APIs are accessible from Claude Code environment  
* Human review in Google Sheets is acceptable for MVP (no custom UI needed)  
* Generic email body is acceptable (specific details in PDF attachment)  
* Contact Name field will use "Borrower" as default; actual names used if present in CSV

### **3.4 Out of Scope**

Explicitly excluded from this version:

* Non-legal reminder notices (Day 4-5 emails)  
* Direct database integration with Downhome/LoanWell  
* Automated email sending (drafts only; manual send required)  
* Egnyte integration (Google Drive for pilot)  
* Funds requiring client-partner approval  
* Complex business logic (repayment forecasting, cure calculations)  
* Fund-specific letterhead/branding (universal template with fund name placeholder)

---

## **4\. Functional Requirements**

### **4.1 Core Features (Must Have)**

#### **Feature 1: CSV Upload & Parsing**

**Description**: Accept CSV upload via chat interface, validate format, parse into structured data.

**User Story**: As Evren, I want to upload a CSV export so that the system processes my troubled loan data.

**Acceptance Criteria**:

* \[ \] Accepts .csv file upload through chat interface  
* \[ \] Validates required columns exist (see Section 7.1)  
* \[ \] Rejects malformed files with clear error message  
* \[ \] Parses data into structured records for processing  
* \[ \] Handles empty cells gracefully (flags as anomaly, doesn't crash)

**Technical Notes**:

* Use Python `csv` module or `pandas` for parsing  
* Validate column headers against expected schema (case-insensitive matching)  
* Strip whitespace from all text fields  
* Normalize date formats to ISO 8601

---

#### **Feature 2: AI Anomaly Detection**

**Description**: Analyze each loan record and flag data anomalies for human review.

**User Story**: As Evren, I want the system to flag data problems so I can review exceptions before notices are generated.

**Acceptance Criteria**:

* \[ \] Flags records with missing required fields (MISSING\_REQUIRED)  
* \[ \] Flags records with blank/invalid email format (MISSING\_EMAIL)  
* \[ \] Flags loans from funds outside pilot scope (FUND\_EXCLUSION)  
* \[ \] Flags duplicate Loan IDs within same batch (DUPLICATE)  
* \[ \] Flags unusually high/low past due amounts vs. batch median (OUTLIER\_AMOUNT)  
* \[ \] Each flag includes human-readable explanation  
* \[ \] Multiple flags can apply to single record

**Anomaly Detection Logic**:

| Code | Detection Logic | Threshold/Rule |
| :---- | :---- | :---- |
| MISSING\_REQUIRED | Critical field is blank | Borrower Name, Address (any component), Loan ID, Originating Fund |
| MISSING\_EMAIL | Email blank or invalid | Regex: basic email format validation |
| FUND\_EXCLUSION | Fund not in pilot scope | Fund ∉ \["Advanced California", "Advanced New Mexico"\] |
| DUPLICATE | Same Loan ID appears multiple times | Count(Loan ID) \> 1 in batch |
| OUTLIER\_AMOUNT | Past Due Amount statistical outlier | Amount \< (Median × 0.1) OR Amount \> (Median × 10\) |

**Technical Notes**:

* Run all checks on every record; accumulate flags as list  
* Use Claude's native reasoning for anomaly explanation generation  
* Return structured anomaly data: `{loan_id, flags: [{code, explanation}]}`

---

#### **Feature 3: Notice Classification**

**Description**: Classify each loan into the appropriate notice tier based on delinquency bucket.

**User Story**: As Crystal, I want loans automatically classified into notice tiers so the right template is selected.

**Acceptance Criteria**:

* \[ \] Reads Delinquency Status / DPD bucket from CSV  
* \[ \] Maps to Notice 1 (30+ days), Notice 2 (60+ days), or Notice 3 (90+ days)  
* \[ \] Classification based on categorical bucket, NOT calculated DPD  
* \[ \] Records with ambiguous status flagged for review

**Classification Logic**:

```
IF delinquency_bucket contains "30" → Notice 1 (Breach)
IF delinquency_bucket contains "60" → Notice 2 (Default)  
IF delinquency_bucket contains "90" or "120" → Notice 3 (Final)
ELSE → Flag for manual classification
```

**Technical Notes**:

* MDF provides the bucket classification in CSV; agent does not calculate  
* Use string matching on bucket field (e.g., "30+", "60+", "90+", "120+")

---

#### **Feature 4: Human Review Queue (Google Sheet)**

**Description**: Write proposed notices to Google Sheet for human review and approval.

**User Story**: As Evren, I want to review all proposed notices in a Google Sheet so I can approve, modify, or suppress each one.

**Acceptance Criteria**:

* \[ \] Creates/updates Google Sheet with all proposed notices  
* \[ \] Displays: Loan ID, Borrower, Fund, DPD Bucket, Notice Type, Amount Due, Email, AI Flags, Status, Notes  
* \[ \] Status column defaults to "PENDING"  
* \[ \] Reviewer can change Status to: APPROVED, MODIFY, SUPPRESS, DEFER  
* \[ \] Sheet includes clear instructions row or header comments  
* \[ \] Conditional formatting highlights flagged records

**Sheet Schema**:

| Column | Description | Editable |
| :---- | :---- | :---- |
| Loan ID | Unique identifier | No |
| Borrower Name | Legal entity | No |
| Fund | Originating fund | No |
| DPD Bucket | Delinquency category | No |
| Notice Type | 1, 2, or 3 | No |
| Amount Due | Total past due | No |
| Contact Email | Borrower email | Yes |
| AI Flags | Comma-separated codes | No |
| Flag Details | Human-readable explanations | No |
| Status | PENDING/APPROVED/MODIFY/SUPPRESS/DEFER | Yes |
| Reviewer | Who reviewed | Yes |
| Review Notes | Free text | Yes |
| Timestamp | Auto-populated | No |

**Technical Notes**:

* Use Google Sheets API v4  
* Create new sheet per batch with date stamp: `Review_Queue_2026-01-17`  
* Apply data validation to Status column (dropdown)  
* Apply conditional formatting: red background for flagged rows

---

#### **Feature 5: PDF Notice Generation**

**Description**: Generate properly formatted PDF notices from approved records using Google Apps Script.

**User Story**: As Crystal, I want PDF notices generated from approved records so I can review final documents.

**Acceptance Criteria**:

* \[ \] Generates PDF for each APPROVED record  
* \[ \] Uses correct template based on Notice Type (1, 2, or 3\)  
* \[ \] All placeholder fields populated from data  
* \[ \] PDFs saved to designated Google Drive folder  
* \[ \] Filename format: `[Borrower Name] - Notice [1,2,3] - [Date].pdf`

**Template Field Mapping**:

| Placeholder | Source | Notes |
| :---- | :---- | :---- |
| `[Date]` | System date | Notice generation date (format: Month DD, YYYY) |
| `[Borrower Name]` | CSV: Borrower Name | Used in address block AND salutation |
| `[Address]` | CSV: Street, City, State, Zip | Concatenated, multi-line |
| `[Contact Name]` | CSV: Contact Name OR "Borrower" | Attention line; default to "Borrower" if blank |
| `[Email]` | CSV: Contact Email | Below address block |
| `[number]` / `[Loan Number]` | CSV: Participation Loan ID | In Re: line |
| `[Originating Fund]` | CSV: Originating Fund | Lender name in body; signature block |
| `[date]` (Agreement) | CSV: Agreement Date | Term Loan Agreement date |
| `[amount]` | CSV: Total Past Due | Currency formatted |
| `[date]` (Payment Due) | CSV: Payment Due Date | Missed payment date (Notice 1 & 2\) |
| `[list prior notice dates]` | Audit Log lookup | Notice 3 only |
| `[date of Notice #2]` | Audit Log lookup | Notice 3 only |

**Technical Notes**:

* Create Google Doc templates with placeholders  
* Use Apps Script `DocumentApp` to clone template, replace placeholders  
* Convert to PDF using `getAs('application/pdf')`  
* For Notice 3: Query audit log sheet for prior notice dates by Loan ID

---

#### **Feature 6: Gmail Draft Creation**

**Description**: Create Gmail drafts with PDF attachments staged for manual review and send.

**User Story**: As Crystal, I want email drafts ready for review so I can send notices after final check.

**Acceptance Criteria**:

* \[ \] Creates Gmail draft for each generated PDF  
* \[ \] Draft NOT sent automatically  
* \[ \] Correct recipient (borrower email from CSV)  
* \[ \] PDF attached to draft  
* \[ \] Subject line includes notice type and borrower name  
* \[ \] Body uses approved generic template

**Email Configuration (Prototype)**:

```
From: [Authenticated Google account - for prototype]
To: sean@nudesk.ai (placeholder for borrower email)
CC: Borrow@missiondrivenfinance.com (MDF team)
Subject: Notice of [Breach/Default/Final Default] - [Borrower Name] - Loan #[Number]
Body:
  Dear Borrower,
  
  Attached please find a legal notice regarding your loan. 
  Please contact us with any questions.
  
  Very truly yours,
  [Originating Fund]
Attachment: [Generated PDF]
```

**Technical Notes**:

* Use Gmail API `drafts.create` endpoint  
* Attach PDF as base64-encoded MIME part  
* For production: swap in real recipient emails and CC list

---

#### **Feature 7: Audit Log**

**Description**: Maintain complete audit trail of all notice activity.

**User Story**: As David, I want a complete audit log so we maintain compliance records.

**Acceptance Criteria**:

* Logs every notice processed (including suppressed)  
* Captures: timestamp, loan ID, borrower, notice type, reviewer, AI flags, exception code, resolution, draft created (Y/N), PDF path  
* Stored in persistent Google Sheet  
* Queryable by Loan ID for any lookup purpose (notice history, prior notice dates, compliance inquiries)  
* Append-only (no deletions)

**Audit Log Schema**:

| Column | Description |
| :---- | :---- |
| Timestamp | ISO 8601 datetime |
| Batch ID | Unique identifier for processing run |
| Loan ID | Participation Loan ID |
| Borrower Name | Legal entity |
| Fund | Originating fund |
| Notice Type | 1, 2, or 3 |
| AI Flags | Codes that were flagged |
| Resolution | APPROVED/SUPPRESS/DEFER/MODIFY |
| Exception Code | If suppressed/deferred: reason code |
| Reviewer | Who approved/suppressed |
| Review Notes | Free text notes |
| Draft Created | TRUE/FALSE |
| PDF Path | Google Drive path/URL |
| Email Draft ID | Gmail draft ID for reference |

**Technical Notes**:

* Single audit log sheet, appended each run  
* Include Batch ID to group records from same upload  
* Index on Loan ID for efficient lookups (notice history, Notice 3 prior dates, compliance queries)  
* Support query patterns: "all notices for Loan X", "most recent notice for Loan X", "Notice 2 date for Loan X"

---

### **4.2 Nice-to-Have Features (v2)**

* Egnyte integration for PDF storage  
* HubSpot logging via API (vs. relying on Gmail sync)  
* Automated scheduling (watch folder for new CSVs)  
* Dashboard/summary statistics after each run  
* Email send confirmation tracking

### **4.3 Integrations**

| System | Integration Type | Purpose | Priority |
| :---- | :---- | :---- | :---- |
| Google Sheets | API | Review queue, audit log | Must |
| Google Drive | API | PDF storage | Must |
| Gmail | API | Draft creation | Must |
| Google Docs | Apps Script | Template population | Must |
| HubSpot | Native Gmail sync | CRM logging | Should (passive) |

---

## **5\. Non-Functional Requirements**

### **5.1 Performance**

* **Response time**: CSV parsing \< 30 seconds for 50 records  
* **PDF generation**: \< 10 seconds per notice  
* **Throughput**: Handle batch of 50 loans in single run  
* **Data volume**: Pilot scope \~30 troubled loans, 10-15 notices/month

### **5.2 Reliability**

* **Uptime target**: On-demand tool; no uptime SLA for MVP  
* **Failure handling**: Clear error messages; partial progress preserved in Sheets  
* **Recovery**: Re-run from CSV; audit log shows what was already processed

### **5.3 Scalability**

* **Current scale**: 2 funds, \~30 loans, 10-15 notices/month  
* **Anticipated growth**: Expansion to additional funds in v2  
* **Scaling approach**: Defer optimization; current approach handles 10x volume

---

## **6\. Security & Compliance**

### **6.1 Authentication & Authorization**

* **Auth method**: Google OAuth for Workspace APIs  
* **User roles**: Single operator role for MVP (Evren or Crystal)  
* **Access control**: Google Drive folder permissions control document access

### **6.2 Data Classification**

| Data Type | Sensitivity | Handling Requirements |
| :---- | :---- | :---- |
| Borrower names | Medium (Business) | No special encryption; standard access controls |
| Loan amounts | Medium (Financial) | Audit log access restricted |
| Email addresses | Medium (PII) | Used only for notice delivery |
| Addresses | Medium (PII) | Used only in notice documents |

### **6.3 Compliance Requirements**

* **Audit trail**: Complete log of all notice activity (mandatory)  
* **Human review**: No automated sending; human approval required  
* **Data retention**: Audit logs retained indefinitely in Google Sheets

### **6.4 Audit & Logging**

* All workflow actions logged with timestamp and user  
* Audit log captures both successful and suppressed notices  
* Logs accessible to David Lynn for investor/compliance inquiries

---

## **7\. Data Requirements**

### **7.1 Data Sources (Inputs)**

**CSV Input Schema** (Required Fields):

| Field Name | Type | Required | Notes |
| :---- | :---- | :---- | :---- |
| Fund(s) | String | Yes | For pilot filtering |
| Participation Loan ID | String | Yes | Unique identifier |
| Borrower Name | String | Yes | Legal entity |
| Contact Name | String | No | Default: "Borrower" |
| Contact Email | String | Yes\* | \*Placeholder for prototype |
| Agreement Date | Date | Yes | Loan agreement date |
| Street Address | String | Yes | Mailing address |
| City | String | Yes | Address component |
| State | String | Yes | Address component |
| Zip | String | Yes | Address component |
| Delinquency Status | String | Yes | Bucket category (30+, 60+, 90+) |
| Total Past Due | Currency | Yes | Amount for notice |
| Payment Due Date | Date | Yes | Missed payment date |
| Originating Fund | String | Yes\* | \*Kelsey adding to export |

**Notes on pending fields**:

* Contact Email: Laura to add; use placeholder for prototype  
* Originating Fund: Kelsey added to Downhome; Laura to include in export

### **7.2 Data Outputs**

| Destination | Data Type | Format |
| ----- | ----- | ----- |
| Google Sheet | Review Queue | Structured rows |
| Google Sheet | Audit Log | Structured rows |
| Google Drive | Notice PDFs | PDF files |
| Gmail | Draft emails | MIME message with attachment |

### **7.3 Data Storage**

* **Storage location**: Google Drive (MDF Workspace)  
* **Folder structure**:

```
/MDF Troubled Loan Agent/    /Notices/        /2026-01/            [Borrower] - Notice [1,2,3] - [Date].pdf    /Audit Logs/        Notice_Audit_Log.gsheet    /Review Queues/        Review_Queue_[YYYY-MM-DD].gsheet
```

* **Retention policy**: Indefinite for audit compliance  
* **Backup approach**: Native Google Drive versioning

### **7.4 Privacy Considerations**

* Borrower PII (name, address, email) used only for notice delivery  
* No data shared outside MDF Google Workspace  
* Prototype uses nuDesk test emails; no real borrower data sent externally

---

## **8\. Builder Guidance**

### **8.1 Target Tooling**

**Primary**: Claude Code with Python

* Chat-based UI for CSV upload  
* Native file processing and data transformation  
* Direct Google Workspace API integration

**Secondary** (if needed): n8n for scheduling/automation in v2

### **8.2 Build Principles**

* **Start simple**: Get single notice type working end-to-end first  
* **Favor proven patterns**: Use standard Google API libraries  
* **Modular design**: Separate concerns (parsing, detection, generation, drafting)  
* **Fail gracefully**: Partial success is acceptable; log errors and continue

### **8.3 Implementation Sequence**

**Phase 1: Core Pipeline** 

1\. CSV upload and parsing

2\. Basic validation and anomaly detection

3\. Write to Google Sheet review queue

**Phase 2: Document Generation** 

4\. Create Google Doc templates (3 notices) 

5\. Apps Script for template population 6\. PDF generation and Drive storage

**Phase 3: Email & Audit** 

7\. Gmail draft creation with attachments 

8\. Audit log implementation 

9\. Notice 3 prior date lookup

**Phase 4: Polish & Test** 

10\. End-to-end testing with sample data 

11\. Error handling improvements 

12\. Documentation

### **8.4 Testing Expectations**

* **Core flows**: Upload → Review Queue → Approve → PDF → Draft  
* **Anomaly detection**: Test each of 5 anomaly types  
* **Edge cases**: Empty fields, duplicate IDs, malformed dates  
* **Template accuracy**: All placeholders correctly populated  
* **Regression**: Re-run same CSV produces consistent results

**Test Data**:

* Use MDF-provided sample CSV with known test cases  
* Include at least one record triggering each anomaly type  
* Include records for all three notice types

### **8.5 Anti-Patterns to Avoid**

* ❌ Don't calculate DPD from dates \- use provided buckets  
* ❌ Don't auto-send emails \- drafts only  
* ❌ Don't build complex UI \- Google Sheets is the review interface  
* ❌ Don't over-engineer fund logic \- placeholder for fund name is sufficient  
* ❌ Don't persist state outside Google Sheets \- keep it simple

### **8.6 Google Workspace Setup Required**

1. **Google Cloud Project** with APIs enabled:  
   * Google Sheets API  
   * Google Drive API  
   * Gmail API  
   * Google Docs API (for Apps Script)  
2. **OAuth Credentials**: Service account or OAuth consent for user auth  
3. **Google Doc Templates**: Three template documents with placeholders:

   * `Template_Notice_1_Breach`  
   * `Template_Notice_2_Default`  
   * `Template_Notice_3_Final`  
4. **Folder Structure**: Create base folder hierarchy in Drive

---

## **9\. Open Questions & Risks**

### **9.1 Unresolved Questions**

| Question | Owner | Status |
| :---- | :---- | :---- |
| Exact fund names for pilot filter ("Advanced California" exact match?) | Joe/Kelsey | Completed |
| Participant loan filter \- Joe to validate Kelsey's originator list | Joe | Completed |
| Contact Name updated for \[Borrower\] placeholder | Laura | In Progress |
| Contact Email field added to CSV export | Laura | In Progress |
| Originating Fund field added to CSV export | Laura | In Progress |
| Up-to-date audit log for past notice dates | Joe | In Progress |

### **9.2 Risks & Mitigations**

| Risk | Likelihood | Impact | Mitigation |
| :---- | :---- | :---- | :---- |
| CSV schema changes mid-development | Medium | High | Document exact schema; column name validation with fuzzy matching |
| Google API rate limits | Low | Medium | Batch operations; exponential backoff |
| Template iteration cycles | High | Medium | Build flexibility into placeholder system; rapid feedback loops |
| Notice 3 missing prior dates | Medium | Medium | Flag as anomaly if no prior notices found in audit log |

### **9.3 Dependencies**

| Dependency | Status | Blocker? |
| :---- | :---- | :---- |
| CSV with all required fields | In Progress | No \- can prototype with placeholders |
| Google Workspace API access | Not Started | Yes \- need credentials |
| Notice templates as Google Docs | Not Started | Yes \- need to create from Word files |
| MDF test data (sample CSV) | Available | No |

---

## **Appendix**

### **A. Notice Templates Reference**

**Notice 1 (Breach) \- Key Fields**:

* Date, Borrower Name, Address, Contact Name, Email  
* Loan Number, Agreement Date, Originating Fund  
* Amount (payment due), Date (payment was due)

**Notice 2 (Default) \- Key Fields**:

* Same as Notice 1  
* Additional legal language (no new data fields)  
* Crystal contact info hardcoded

**Notice 3 (Final) \- Key Fields**:

* Same as Notice 1  
* Prior notice dates (from audit log)  
* Date of Notice \#2 (from audit log)  
* Full outstanding balance including accrued interest

### **B. Anomaly Detection Prompts**

For Claude-based anomaly detection, use structured analysis:

```
Analyze this loan record for data quality issues:
{record_json}

Check for:
1. Missing required fields (Borrower Name, Address components, Loan ID, Originating Fund)
2. Invalid email format
3. Fund outside pilot scope (must be "Advanced California" or "Advanced New Mexico")
4. Flag if this Loan ID appears multiple times in the batch
5. Flag if Total Past Due is unusually high or low compared to batch median: {median}

Return JSON: {flags: [{code: "CODE", explanation: "Why flagged"}]}
```

### **C. Email Template (Prototype)**

```
Subject: Notice of [Breach|Default|Final Default] - [Borrower Name] - Loan #[Loan ID]

Dear Borrower,

Attached please find a legal notice regarding your loan. 
Please contact us with any questions.

Very truly yours,
[Originating Fund]
```

### **D. Key Contacts (Prototype)**

| Role | Email | Notes |
| :---- | :---- | :---- |
| To (Test) | sean@nudesk.ai | Placeholder for borrower |
| CC (Test) | Borrow@missiondrivenfinance.com | MDF team |

---

*Document prepared by nuDesk LLC | sean@nudesk.ai*

