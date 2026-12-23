# Clinic Appointments: Requirements

| Field | Value |
|---|---|
| Document | `docs/requirements/requirements.md` (single source of truth for build and test) |
| Version | 0.1 (draft, pending client answers to Section 10) |
| Date | 2026-12-23 |
| Status | Draft. Not approved by the client. |

## 0. How to read this document

- The client brief is short. Everything below that the client did not state is either (a) a structural requirement needed for the stated features to work, or (b) a **suggested default** tied to an open question `Q-n` in Section 10.
- Text marked **[Default, Q-n]** is a placeholder value. Build it as a configurable setting where noted, so changing the answer does not mean rewriting code. Tests use the default until the client answers.
- IDs (`US-n`, `AC-n`, `BR-n`, `FC-n`, `Q-n`) are stable. When revised, retired IDs are marked "Retired" and never reused.

### 0.1 Source brief (verbatim)

> "Build a clinic appointment app."
>
> "Users: patients book and cancel; doctors set available hours; admin sees daily reports.
> Platform: mobile-friendly web app.
> Technology: Laravel, MySQL, Vue."

### 0.2 Existing system

The repository contains no application code at the time of writing. This document describes a new build.

---

## 1. Goal

**Business problem.** The clinic needs a way for patients to book and cancel appointments with doctors, based on hours the doctors set themselves, and for an administrator to see what happened each day. The brief does not state the current process (phone, paper, other software) or the pain points. See Q-20.

**Who has the problem.** Patients (want to book or cancel without calling), doctors (want control over when they can be booked), clinic administration (wants daily visibility).

**How success is measured.** The client has not given success measures. Suggested measures, to be confirmed under Q-20:

| ID | Measure | Suggested target |
|---|---|---|
| M-1 | A new patient can complete a booking on a phone | Median time from opening the booking page (already logged in) to confirmation is under 2 minutes in usability testing with 5 users |
| M-2 | Double bookings | 0 appointments that overlap for the same doctor in production |
| M-3 | Adoption | [Default, Q-20] Not set; client to give a target such as "X% of appointments booked online after 3 months" |
| M-4 | Report usefulness | Admin confirms the daily report replaces their current manual count (yes/no at acceptance) |

---

## 2. Users and roles

Three roles are named in the brief. No other role exists unless added via Q-11.

| Role | Can | Cannot |
|---|---|---|
| **Patient** | Register and log in (method per Q-3). View doctors and their open slots. Book an appointment for themselves. View their own upcoming and past appointments. Cancel their own appointment within the cutoff (BR-6). Edit their own profile. | See other patients' data. See doctors' booked slots as anything other than "unavailable". Set availability. See reports. Book on behalf of another person [Default, Q-12]. Book inside the minimum notice window (BR-4). |
| **Doctor** | Log in. Set and edit their own available hours (weekly pattern and date exceptions). View their own appointment list with patient name and contact details. | Edit another doctor's hours. See other doctors' patient lists. See admin reports [Default, Q-9]. Delete appointment history. Cancel a patient's appointment [Default, Q-8]. |
| **Admin** | Log in. View daily reports. Create, deactivate and reactivate doctor accounts [Default, Q-4]. View all appointments. | Book on behalf of patients [Default, Q-11]. Edit doctors' availability [Default, Q-4]. Read clinical notes (none are stored, see Section 2.1). Hard-delete appointment records. |

### 2.1 What the system is not

- Not a medical record system. It stores no diagnoses, clinical notes, prescriptions or test results [Default, Q-1]. A free-text "reason for visit" field is **not** included by default because it would turn the data into health data in most jurisdictions (Q-1).

---

## 3. Scope

### 3.1 In scope

1. Patient registration, login, logout, password reset (method per Q-3).
2. Doctor and admin login (accounts created by admin, per Q-4).
3. Doctor availability: weekly recurring hours plus date-specific exceptions (days off, extra hours).
4. Slot generation from availability, using a slot length (BR-1, Q-6).
5. Patient booking and cancellation.
6. Patient, doctor and admin views of appointments.
7. Admin daily report (content per Q-9; default content in US-14).
8. Email notifications for booking and cancellation [Default, Q-7].
9. Mobile-friendly responsive web app (Vue front end, Laravel back end, MySQL database).
10. Audit log of booking, cancellation and availability changes.

### 3.2 Explicitly out of scope (unless the client adds them)

| Item | Related question |
|---|---|
| Payments, deposits, invoicing, insurance | Q-13 |
| Video or telehealth consultations | Q-13 |
| Clinical records, prescriptions, lab results | Q-1 |
| Native iOS/Android apps | (brief says web app) |
| SMS and WhatsApp notifications | Q-7 |
| Multiple clinics / branches | Q-2 |
| Receptionist or front-desk role booking for walk-ins or phone callers | Q-11 |
| Waiting lists | Q-14 |
| Rescheduling as a single action (patient cancels and rebooks instead) | Q-8 |
| Calendar sync (Google, Outlook), integration with existing clinic software | Q-19 |
| Patient reviews or ratings of doctors | — |
| Languages other than English | Q-16 |
| Offline use | — |

---

## 4. User stories and acceptance criteria

Conventions used in acceptance criteria:
- "Phone viewport" means a browser window 360 x 640 CSS pixels. "Desktop viewport" means 1280 x 800.
- "Clinic time zone" means the single configured time zone (BR-12, Q-15). All times shown and stored-for-display use it.
- Performance criteria are measured on the staging environment with the test dataset defined in Section 4.6 and a simulated "Fast 4G" connection in Chrome DevTools.

### 4.1 Accounts and access

**US-1. Patient registration.** As a patient, I want to create an account so that I can book appointments.

- AC-1: A visitor can open a registration form from the home page without logging in.
- AC-2: The form requires full name, email, mobile phone number and password [Default, Q-3]. Submitting with any of these empty shows an error next to each empty field and creates no account.
- AC-3: An email that is not a valid address format (for example `abc@`) is rejected with the message "Enter a valid email address" and no account is created.
- AC-4: Registering with an email that already belongs to an account is rejected with a message that does not reveal whether the email belongs to a patient, doctor or admin, and no second account is created.
- AC-5: A password shorter than 8 characters is rejected [Default, Q-3].
- AC-6: After successful registration the patient receives a verification email, and cannot book until the link in it is clicked [Default, Q-3].
- AC-7: The patient must tick a box accepting the privacy notice before the account is created; the date and time of acceptance and the notice version are stored.
- AC-8: The form is fully usable on a phone viewport with no horizontal scrolling.

**US-2. Log in and log out.** As any user, I want to log in and out securely.

- AC-9: A user with a valid email and password is logged in and taken to their role's home page (patient: My Appointments; doctor: My Schedule; admin: Daily Report).
- AC-10: A wrong email or password shows the same message, "Email or password is incorrect", in both cases.
- AC-11: After 5 failed login attempts for the same email within 15 minutes, further attempts for that email are refused for 15 minutes and the user is told to try later.
- AC-12: Clicking "Log out" ends the session; pressing the browser Back button afterwards does not show any page that requires login.
- AC-13: A session with no activity for 30 minutes [Default, Q-1] requires login again on the next action.
- AC-14: A deactivated account cannot log in and sees "This account is not active. Contact the clinic."

**US-3. Password reset.** As any user, I want to reset a forgotten password.

- AC-15: Requesting a reset for any email shows the same confirmation message whether or not the email exists.
- AC-16: The reset link works once and expires 60 minutes after it is sent.
- AC-17: After a successful reset, all other sessions for that account are logged out.

**US-4. Role enforcement.** As the clinic, I want each role to see only what it is allowed to.

- AC-18: A patient who enters the URL of a doctor or admin page directly receives a "not permitted" page (HTTP 403) and no data from that page.
- AC-19: A doctor who enters the URL of an admin page or another doctor's schedule receives HTTP 403 and no data.
- AC-20: Calling the API for an appointment belonging to another patient (for example by changing the appointment ID in the request) returns HTTP 403 or 404 and no data about that appointment.

**US-5. Patient profile.** As a patient, I want to update my contact details.

- AC-21: A patient can change name and mobile number; the change appears on their next upcoming appointment as seen by the doctor.
- AC-22: Changing the email requires the current password and verification of the new address before the change takes effect.

### 4.2 Doctor availability

**US-6. Set weekly hours.** As a doctor, I want to set my regular weekly working hours so that patients can book me only when I am available.

- AC-23: A doctor can enter, for each day of the week, zero or more time ranges (for example Monday 09:00-12:00 and 14:00-17:00).
- AC-24: Times are entered and shown in the clinic time zone in 24-hour or 12-hour format per Q-16 [Default: 24-hour].
- AC-25: A range whose end time is equal to or earlier than its start time is rejected with an error and not saved.
- AC-26: Two ranges on the same day that overlap (for example 09:00-12:00 and 11:00-13:00) are rejected with an error and not saved.
- AC-27: A range whose length is not a whole multiple of the slot length (BR-1) is rejected with a message stating the slot length [Default, Q-6].
- AC-28: After saving, the patient booking page shows slots for that doctor matching the saved hours within 5 seconds of saving.

**US-7. Date exceptions.** As a doctor, I want to block specific dates or add extra hours on specific dates.

- AC-29: A doctor can mark a whole date, or a time range on a date, as unavailable. No new bookings can be made in that period.
- AC-30: A doctor can add a time range on a specific date that is outside their weekly hours; slots appear for that date only.
- AC-31: If a doctor tries to block time that already contains booked appointments, the system lists those appointments and does not save the block [Default, Q-8]. (The doctor must ask admin or the patient to cancel first, per the answer to Q-8.)

**US-8. Change weekly hours with existing bookings.** As a doctor, I want to change my hours without silently losing booked patients.

- AC-32: If new weekly hours would remove time that has future booked appointments, those appointments remain valid and visible; the doctor is shown a list of them before confirming the change [Default, Q-8].
- AC-33: Changes to weekly hours apply only to dates from the day after saving onward [Default, Q-6].

### 4.3 Booking

**US-9. Find an open slot.** As a patient, I want to see which doctors are free and when.

- AC-34: A logged-in patient sees a list of active doctors with name and specialty [Default, Q-10].
- AC-35: Selecting a doctor shows open slots for the booking window (BR-3), grouped by date, in the clinic time zone.
- AC-36: Slots that are booked, blocked, in the past, or inside the minimum notice window (BR-4) are not shown as bookable.
- AC-37: Deactivated doctors do not appear and have no bookable slots.
- AC-38: With the Section 4.6 test dataset, the slot list for one doctor for the full booking window appears within 2 seconds of selecting the doctor (95th percentile of 50 requests).
- AC-39: The slot list is usable on a phone viewport: each slot button is at least 44 x 44 CSS pixels and no horizontal scrolling is needed.

**US-10. Book an appointment.** As a patient, I want to book an open slot.

- AC-40: Choosing a slot shows a confirmation screen with doctor name, date, start time, end time and clinic address; the booking is made only when the patient presses "Confirm".
- AC-41: On confirmation the appointment is created with status `Booked` and the slot disappears from all patients' slot lists within 5 seconds.
- AC-42: If two patients confirm the same slot at the same moment, exactly one booking succeeds; the other patient sees "This time has just been taken. Please choose another." and no appointment is created for them. (Test: 20 simultaneous confirm requests for one slot produce exactly 1 appointment.)
- AC-43: A patient who already has the maximum number of future `Booked` appointments (BR-5) cannot book another and is told the limit.
- AC-44: A patient cannot book two appointments whose times overlap, even with different doctors.
- AC-45: An unverified patient (AC-6) cannot confirm a booking and is shown how to verify.
- AC-46: Pressing "Confirm" twice quickly, or resubmitting the request, creates only one appointment.
- AC-47: Within 2 minutes of booking, the patient receives a confirmation email containing doctor, date, time, clinic address and a link to cancel [Default, Q-7].
- AC-48: Within 2 minutes of booking, the doctor receives a notification of the new booking [Default, Q-7: email].

**US-11. View my appointments.** As a patient, I want to see my upcoming and past appointments.

- AC-49: "My Appointments" lists upcoming appointments in date order, earliest first, each with doctor, date, time and status.
- AC-50: Past and cancelled appointments are shown in a separate "History" list, newest first.
- AC-51: A patient sees only their own appointments.

### 4.4 Cancellation

**US-12. Cancel my appointment.** As a patient, I want to cancel an appointment I can no longer attend.

- AC-52: For a `Booked` appointment that starts more than the cancellation cutoff (BR-6) from now, a "Cancel" button is shown. Pressing it asks for confirmation; on confirming, the status becomes `Cancelled by patient`.
- AC-53: For an appointment inside the cutoff, no "Cancel" button is shown; the screen states the cutoff and the clinic phone number [Default, Q-5]. An API cancel request inside the cutoff is refused.
- AC-54: Once cancelled, the slot becomes bookable again for other patients within 5 seconds, provided it is still outside the minimum notice window (BR-4).
- AC-55: The patient receives a cancellation email within 2 minutes, and the doctor receives a cancellation notification within 2 minutes [Default, Q-7].
- AC-56: A cancelled appointment cannot be cancelled again or reinstated; the patient must book a new slot.
- AC-57: Cancelling the same appointment twice (for example two browser tabs) results in one cancellation and one notification.
- AC-58: The cancellation link in the confirmation email requires the patient to be logged in as the owner of the appointment before cancelling.

**US-13. Doctor schedule.** As a doctor, I want to see who I am seeing.

- AC-59: "My Schedule" shows the doctor's appointments for a selected date (default today), in time order, with patient full name, mobile number and status.
- AC-60: Cancelled appointments are shown as cancelled, not hidden.
- AC-61: A doctor can mark a past or current appointment as `Completed` or `No-show` [Default, Q-17]. A future appointment cannot be marked either.

### 4.5 Admin reports and management

**US-14. Daily report.** As an admin, I want a daily report so that I can see clinic activity.

Default content, pending Q-9:

- AC-62: The admin can pick any single date (default today) and see, for that date, per doctor and in total: number of appointments `Booked`, `Completed`, `No-show`, `Cancelled by patient`, and the number of available slots left unbooked.
- AC-63: The report lists each appointment for that date with time, doctor, patient name and status.
- AC-64: Figures in the report match a manual count from the appointment list for the same date in the Section 4.6 test dataset (spot-check of 3 dates, all must match).
- AC-65: The report for any date loads within 3 seconds with the Section 4.6 test dataset.
- AC-66: The admin can download the report for the selected date as a CSV file whose figures match the on-screen report [Default, Q-9].
- AC-67: "Date" means 00:00:00 to 23:59:59 in the clinic time zone; an appointment belongs to the date on which it starts.
- AC-68: Doctors and patients cannot open the report (covered by AC-18, AC-19).

**US-15. Manage doctor accounts.** As an admin, I want to add and deactivate doctors [Default, Q-4].

- AC-69: An admin can create a doctor account with full name, email and specialty; the doctor receives an email with a link to set their password, valid for 72 hours.
- AC-70: An admin can deactivate a doctor. A deactivated doctor cannot log in and gets no new bookings. If the doctor has future `Booked` appointments, the admin is shown the list and must confirm; those appointments are then handled per Q-8 [Default: they remain `Booked` and the admin is responsible for contacting patients].
- AC-71: Deactivation does not delete the doctor's past appointments or their appearance in past reports.

**US-16. View all appointments.** As an admin, I want to search appointments.

- AC-72: An admin can filter appointments by date range, doctor and status, and search by patient name or email.
- AC-73: A search returns within 2 seconds with the Section 4.6 test dataset.

### 4.6 Cross-cutting

**US-17. Mobile-friendly.** As any user, I want to use the app on my phone.

- AC-74: Every screen listed in this document is usable on a phone viewport with no horizontal scrolling and no text smaller than 16 CSS pixels for body text.
- AC-75: The app works in the current and previous major versions of Chrome (Android and desktop), Safari (iOS and macOS), Firefox and Edge at acceptance date [Default, Q-18].
- AC-76: The patient booking flow (US-9, US-10, US-12) passes an automated WCAG 2.1 AA check (axe-core) with zero "serious" or "critical" issues [Default, Q-18].
- AC-77: On a phone viewport with Fast 4G throttling, the login page and My Appointments page each show their main content within 3 seconds of navigation.

**US-18. Audit trail.** As the clinic, I want a record of who changed what.

- AC-78: Every booking, cancellation, status change, availability change, and doctor account change records: who did it (user ID and role), what changed, and the date and time.
- AC-79: Audit records cannot be edited or deleted through the app by any role.
- AC-80: An admin can view audit records for a given appointment.

**Test dataset (used by performance criteria).** 20 active doctors, 10,000 patients, 100,000 appointments spread over the previous 12 months and the booking window, each doctor with 40 hours per week of availability. To be revised when Q-21 (expected volumes) is answered.

---

## 5. Business rules

All values marked Default are configuration settings an administrator of the system (developer or admin per Q-4) can change without a code release. Who can change them in the app is itself Q-4.

| ID | Rule | Value | Who can change |
|---|---|---|---|
| BR-1 | Slot length | 15 minutes, same for all doctors [Default, Q-6] | System configuration |
| BR-2 | Appointment = exactly one slot, one patient, one doctor | [Default, Q-6] | — |
| BR-3 | Booking window: how far ahead a patient can book | 30 days [Default, Q-5] | System configuration |
| BR-4 | Minimum notice: latest a slot can be booked before it starts | 2 hours [Default, Q-5] | System configuration |
| BR-5 | Max future `Booked` appointments per patient | 3 [Default, Q-5] | System configuration |
| BR-6 | Cancellation cutoff: patient may cancel up to this long before start | 24 hours [Default, Q-5] | System configuration |
| BR-7 | No two `Booked` appointments may overlap for the same doctor | Fixed | Nobody |
| BR-8 | No two `Booked` appointments may overlap for the same patient | Fixed [Default, Q-12] | Nobody |
| BR-9 | A slot is bookable only if: inside doctor's availability, not blocked, not booked, starts after now + BR-4, starts before today + BR-3, doctor active | Fixed | Nobody |
| BR-10 | Appointment records are never hard-deleted through the app | Fixed [Default, Q-1] | Nobody |
| BR-11 | Times are compared using server time synchronised to a time source (NTP) | Fixed | — |
| BR-12 | One clinic, one time zone for all display and rules | [Default, Q-2, Q-15] | System configuration |
| BR-13 | Cancellation cutoff and notice are measured from the appointment start time | Fixed | — |

### 5.1 Appointment statuses

| Status | Meaning | Set by | Allowed next status |
|---|---|---|---|
| `Booked` | Confirmed booking | Patient (on confirm) | `Cancelled by patient`, `Completed`, `No-show`, `Cancelled by clinic` [Q-8] |
| `Cancelled by patient` | Patient cancelled before cutoff | Patient | None (final) |
| `Cancelled by clinic` | Clinic cancelled [only if Q-8 allows] | Admin or doctor per Q-8 | None (final) |
| `Completed` | Patient attended | Doctor, at or after start time [Q-17] | `No-show` (correction, same day only) [Q-17] |
| `No-show` | Patient did not attend | Doctor, at or after start time [Q-17] | `Completed` (correction, same day only) [Q-17] |

There is no "pending approval" status: bookings are confirmed immediately [Default, Q-10].

---

## 6. Failure cases

| ID | Situation | Required behaviour |
|---|---|---|
| FC-1 | Required field empty or wrong format on any form | Field-level error shown; nothing saved; entered values (except passwords) kept in the form |
| FC-2 | User not logged in opens a protected page | Redirected to login; after login, returned to the page they asked for |
| FC-3 | User lacks permission (wrong role or not the owner) | HTTP 403 page; no data returned; attempt written to the application log |
| FC-4 | Slot taken between viewing and confirming | AC-42 message; slot list refreshed; no appointment created |
| FC-5 | Duplicate submit (double click, retry, two tabs) | Only one record created or changed (AC-46, AC-57) |
| FC-6 | Duplicate registration email | AC-4 |
| FC-7 | No network while confirming booking or cancellation | User sees "No connection. Your booking has not been confirmed. Check My Appointments when back online." The app never shows success unless the server confirmed it |
| FC-8 | Server error during booking | User sees a generic error with a reference code; no partial appointment exists (booking is all-or-nothing) |
| FC-9 | Email provider down or rejects the message | Booking or cancellation still succeeds; email is retried at least 3 times over 30 minutes; final failure is logged and visible to admin [Default, Q-7] |
| FC-10 | Patient tries to cancel inside cutoff | AC-53 |
| FC-11 | Doctor changes or blocks hours that contain bookings | AC-31, AC-32 |
| FC-12 | Doctor deactivated with future bookings | AC-70 |
| FC-13 | Daylight-saving change in clinic time zone | Slots on the change date follow local wall-clock time; no slot is duplicated or skipped silently [only relevant if the zone has DST, Q-15] |
| FC-14 | Request tampering (changed IDs, past slot times, prices) | Server validates every rule in BR-9 itself; client-side checks are never relied on |
| FC-15 | Too many requests from one source | Login limited per AC-11; registration and password reset limited to 5 requests per IP per 15 minutes [Default] |
| FC-16 | Browser time or time zone differs from the clinic | All times shown are clinic time, labelled with the zone name |

---

## 7. Data and compliance

### 7.1 Personal data held (default design)

| Data | About | Purpose |
|---|---|---|
| Full name, email, mobile number, password hash | Patients, doctors, admins | Accounts, contact, notifications |
| Specialty | Doctors | Patient choice of doctor |
| Appointments (doctor, date, time, status) | Patients | Core service |
| Privacy notice acceptance (date, version) | Patients | Evidence of notice |
| Audit log entries, IP address on login | All users | Security and accountability |

Not held by default: date of birth, address, government ID, insurance, reason for visit, clinical information (Q-1).

**Note.** Even without clinical notes, the fact that a named person has an appointment with a named doctor (especially a specialist) can be health-related personal data under many laws. Treat all appointment data as sensitive.

### 7.2 Security baseline (default, independent of jurisdiction)

- All traffic over HTTPS; HTTP redirects to HTTPS.
- Passwords stored only as a strong one-way hash (Laravel default bcrypt or argon2).
- Database and backups encrypted at rest.
- Personal data not written to application logs (other than user IDs).
- Patients can request export or deletion of their data via the clinic; deletion procedure per Q-1 and retention per Q-22.

### 7.3 Retention (to be decided, Q-22)

Suggested default for discussion only: keep appointment and audit records for the period required by local medical-record law; anonymise patient identity after that. Delete unverified accounts after 30 days.

### 7.4 Rules to confirm with a qualified professional

The client's country is not stated (Q-1). Depending on it, any of the following may apply and must be confirmed by a lawyer or compliance adviser before launch:

- EU/UK: GDPR / UK GDPR (health data as special category; lawful basis; data processing agreements with hosting and email providers; data protection impact assessment).
- USA: HIPAA (if the clinic is a covered entity; business associate agreements with hosting and email providers), plus state laws.
- Other: local health-data and data-protection laws (for example PIPEDA in Canada, the Privacy Act in Australia, DPDP Act in India, PDPL in Saudi Arabia/UAE).
- Electronic communications rules for sending email/SMS reminders.
- Accessibility law that applies to the clinic's public services (for example ADA, European Accessibility Act).
- Medical-record retention periods.

---

## 8. Technology and platform constraints (from the brief)

- Back end: Laravel. Database: MySQL. Front end: Vue.
- Delivered as a mobile-friendly (responsive) web app. Not a native app.
- Hosting, domain, email provider and environments are not specified (Q-19).

---

## 9. Assumptions

Each assumption is a default that holds until the matching question is answered.

| ID | Assumption | Question |
|---|---|---|
| A-1 | One clinic, one location, one time zone | Q-2, Q-15 |
| A-2 | Patients self-register with email and password | Q-3 |
| A-3 | Admin creates doctor accounts; doctors cannot self-register | Q-4 |
| A-4 | Bookings are confirmed instantly, no approval step | Q-10 |
| A-5 | No payment is taken | Q-13 |
| A-6 | Notifications by email only | Q-7 |
| A-7 | English only | Q-16 |
| A-8 | No clinical data stored | Q-1 |
| A-9 | Patients book only for themselves | Q-12 |
| A-10 | One appointment type, one slot length for all | Q-6 |
| A-11 | The clinic phone number and address are fixed values shown on screens and emails | Q-2 |

---

## 10. Open questions

Ordered by cost of getting it wrong (most expensive first). Each has a suggested default that the build uses until answered.

| ID | Question | Suggested default | Why it matters |
|---|---|---|---|
| Q-1 | Which country/jurisdiction is the clinic in, which privacy and health-data laws apply, and will any clinical information (for example reason for visit) be stored? | Treat as sensitive health-adjacent data; store no clinical information; obtain legal advice before launch | Drives hosting location, encryption, consent, audit, retention, contracts with providers; hardest to retrofit |
| Q-2 | One clinic or several (branches, or several independent clinics on one system)? | One clinic, one location | Multi-clinic changes the data model, roles, reports and every screen |
| Q-3 | How do patients sign up and log in (email+password, phone number with SMS code, social login, or clinic-created accounts)? Must identity be verified? What password rules? | Self-registration with email+password, email verification, minimum 8 characters | Affects onboarding, SMS costs, fraud, and data held |
| Q-4 | Who creates and manages doctor accounts and system settings (slot length, cutoff)? Can admin edit a doctor's hours? Is there more than one admin? | Admin creates/deactivates doctors; settings changed by developer configuration; admin cannot edit hours | Defines admin screens and permissions |
| Q-5 | Booking rules: cancellation cutoff, minimum notice, how far ahead patients can book, max future bookings per patient. What happens inside the cutoff (call clinic, fee)? | 24 h cutoff, 2 h notice, 30-day window, max 3 bookings; inside cutoff "call the clinic" | Core rules every test depends on |
| Q-6 | Slot length: fixed for all, set per doctor, or per appointment type (for example new patient 30 min, follow-up 15 min)? Can a patient book several consecutive slots? | 15 min fixed for all, one slot per appointment | Changes the scheduling engine |
| Q-7 | Notifications: which events, which channel (email, SMS, WhatsApp, push), reminders before the appointment (when?), and which provider? Who pays for SMS? | Email only: booking and cancellation confirmations to patient and doctor; no reminders | Cost, third-party contracts, consent |
| Q-8 | Can doctors or admins cancel or move a patient's appointment (for example doctor sick)? How are patients told? Is rescheduling needed as one action? | Only patients cancel; doctor cannot block time with bookings; no reschedule action | Adds statuses, notifications, and conflict handling |
| Q-9 | What exactly must the daily report contain, who receives it, on screen only or emailed/exported, and can doctors see their own? | Per-doctor and total counts by status plus unbooked slots, on screen with CSV, admin only | The only stated admin feature; must match the client's real need |
| Q-10 | How do patients choose: by doctor, by specialty, or "first available"? Do bookings need approval by doctor or clinic? | Choose doctor (shows name and specialty); instant confirmation | Shapes booking flow |
| Q-11 | Is a receptionist/front-desk role needed to book for phone or walk-in patients who have no account? | No; out of scope | New role and patient-without-account flow |
| Q-12 | Can a patient book for family members/dependants (for example children)? | No; one account per patient | Data model and consent for minors |
| Q-13 | Are payments, deposits, no-show fees, insurance or telehealth needed now or later? | No | Large scope and compliance impact |
| Q-14 | Is a waiting list wanted for full days? | No | Extra feature and notifications |
| Q-15 | Which time zone? Does it observe daylight saving? | One configured zone (client to name it) | Correctness of every time shown |
| Q-16 | Which languages? Any right-to-left language? Date/time format (12 h or 24 h)? | English only, 24-hour, DD/MM/YYYY | RTL and translation affect every screen |
| Q-17 | Should doctors record attendance (Completed / No-show)? Are no-shows penalised (for example block after 3)? | Doctor can mark Completed or No-show; no penalty | Feeds the daily report |
| Q-18 | Required browser support and accessibility standard? | Current and previous major versions of Chrome, Safari, Firefox, Edge; WCAG 2.1 AA for patient flows | Test scope and legal exposure |
| Q-19 | Hosting, domain, email provider, environments; must it integrate with existing clinic software or calendars? | Client-provided hosting in the clinic's country; no integrations | Cost and data residency |
| Q-20 | What is the current process and what does success look like (targets)? | Measures M-1 to M-4 | Acceptance and prioritisation |
| Q-21 | Expected volumes: number of doctors, patients, appointments per day, peak simultaneous users? | Test dataset in Section 4.6 | Performance criteria and hosting size |
| Q-22 | How long must patient and appointment data be kept, and what happens when a patient asks to delete their account? | Keep per local medical-record law; anonymise after; delete unverified accounts after 30 days | Legal compliance |
| Q-23 | Session timeout for each role (shorter for doctors and admins on shared computers?) | 30 minutes idle for all roles | Security vs convenience |
| Q-24 | Branding: clinic name, logo, colours, address and phone number to show? | Client to supply | Needed before UI sign-off |

---

## 11. Change log

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-23 | First draft from client brief and follow-up |
