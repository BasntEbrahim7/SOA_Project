# MediBook-T — Clinic Appointment System

## Team Members
| # | Name | Student ID | Phase 1 Responsibility |
|---|------|------------|------------------------|
| 1 | George Ezzat | 20231041 | Database, Billing (`/plans`, `/health`), Appointment & Notification `/health`, Repo Manager |
| 2 | Menna Mohamed | 20231180 | Doctor & Schedule Service |
| 3 | Mariam Refaey | 20231163 | Patient Service (Register & Login) |
| 4 | Salma Ashraf | 20231073 | Patient Service (Profile, Visits, Appointments) & Postman |
| 5 | Bassant Ibrahim | 20230093 | JSP Base & Authentication |
| 6 | Kerolus Akram | 20231126 | JSP Doctors & Slots |

## Setup & Running (Phase 1)

### 1. Database Setup (MySQL 8.0)
Run the SQL scripts in order:
```bash
mysql -u root -p < database/schema.sql
mysql -u root -p < database/sample_data.sql
mysql -u root -p < database/setup_user.sql
```

### 2. Python Microservices

For each service (`appointment`, `doctor`, `billing`, `patient`, `notification`):

```bash
cd services/<service_name>
pip install -r requirements.txt
python app.py
```

| Service | Port |
| --- | --- |
| Appointment | 5001 |
| Doctor & Schedule | 5002 |
| Billing | 5003 |
| Patient | 5004 |
| Notification | 5005 |

### 3. JSP Web Application

Deploy `webapp/` on **Apache Tomcat 10.x** (port `8080`) and open `http://localhost:8080/medibook`.


#### Web app pages (Phase 1)

| Page | Servlet | Service call |
| --- | --- | --- |
| `register.jsp` | `RegisterServlet` (`/register`) | Patient `POST /api/patients/register` |
| `login.jsp` | `LoginServlet` (`/login`) | Patient `POST /api/patients/login` |
| `index.jsp` | `DoctorServlet` (`/doctors`) | Doctor & Schedule `GET /api/doctors?specialty=` |
| `slots.jsp` | `SlotServlet` (`/slots?doctor_id=1&date=`) | Doctor & Schedule `GET /api/doctors/{id}` and `.../slots` |

All pages except login and register need a session (`AuthFilter`). If a service is down, the page shows
"This service is temporarily unavailable, please try again". The webapp needs JDK 25 (see `pom.xml`) and Tomcat 10.x.
Start the Doctor (5002) and Patient (5004) services first, then log in at `http://localhost:8080/medibook`.
