# MediBook-14 — Clinic Appointment System

IS434 Service-Oriented Architecture project. Team number **T = 14**.

## Team Members

| # | Name | Student ID | Phase 1 | Phase 2 | Phase 3 |
|---|------|------------|---------|---------|---------|
| 1 | George Ezzat | 20231041 | Database, Billing `/plans`, Repo Manager | Postman collection, integration testing, enable the Book button in `slots.jsp` | Postman requests for Phase 3, optional F2 reschedule |
| 2 | Menna Mohamed | 20231180 | Doctor & Schedule Service | Appointment `book` endpoint | Appointment doctor filter, `myappointments.jsp`, `error.jsp`, `CancelServlet` |
| 3 | Mariam Refaey | 20231163 | Patient Service (register, login) | Billing `quote` (price calculation), config files, README | Appointment `complete` endpoint, README, demo checklist |
| 4 | Salma Ashraf | 20231073 | Patient Service (profile, visits, appointments) | Notification Service | 503 failure tests, full-flow test, final zip |
| 5 | Bassant Ibrahim | 20230093 | JSP base and authentication | JSP booking flow (`book.jsp`, `confirmation.jsp`) | JSP doctor dashboard (`doctor.jsp`) |
| 6 | Kerolus Akram | 20231126 | JSP doctors and slots | Billing invoices, Appointment GET endpoints | Appointment `cancel` endpoint and compensation in `book` |

## Approach

We use the official approach: Flask with `mysql-connector-python` and hand-written SQL.

## Team Values (T = 14)

| Value | Result |
|-------|--------|
| Clinic name | MediBook-14 |
| Booking fee (20 + T) | 34 EGP |
| Loyalty threshold (3 + T mod 3) | 5 completed visits |
| Loyalty discount | 10% |

## How to Run

**1. Database (MySQL 8.0).** Run the three files in `database/` in this order: `schema.sql`, `sample_data.sql`, `setup_user.sql`.
In Windows PowerShell the `<` sign does not work. Use `cmd`, or open `mysql -u root -p` and run `source <path>/schema.sql` for each file.

**2. Python services.** For each folder in `services/`:

```
cd services/<service_name>
pip install -r requirements.txt
python app.py
```

| Service | Port |
|---------|------|
| Appointment | 5001 |
| Doctor & Schedule | 5002 |
| Billing | 5003 |
| Patient | 5004 |
| Notification | 5005 |

Service URLs, database settings and `TEAM_NUMBER` are in each service's `config.py`.

**3. Web app.** Open `webapp/` in an IDE, deploy it on Apache Tomcat 10.x, and open `http://localhost:8080/medibook`.
The pom uses Java 25.

## Price Calculation (Billing)

1. `fee` is the doctor's consultation fee.
2. `loyalty_discount` is 10% of the fee if the patient has 5 or more completed visits, otherwise 0.
3. `after_discount = fee - loyalty_discount`.
4. `insurance_covered = after_discount x coverage_percent / 100`, but not more than `max_coverage`. It is 0 with no plan.
5. `booking_fee` is 34 and is never covered by insurance.
6. `total = after_discount - insurance_covered + booking_fee`.
