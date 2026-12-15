# MediBook-14 Demo Checklist

## Before the demo
- [ ] MySQL is running (`MySQL80` in Windows Services).
- [ ] Database is fresh: `schema.sql`, `sample_data.sql`, `setup_user.sql` run in this order.
- [ ] The 5 services are running: Doctor 5002, Patient 5004, Billing 5003, Appointment 5001, Notification 5005.
- [ ] Every `/health` answers `UP`.
- [ ] Tomcat is running and `http://localhost:8080/medibook` opens.
- [ ] 3 test patients exist: no insurance, BASIC, GOLD.
- [ ] A MySQL window and the Notification console are open and visible.

## Demo flow
1. Register a new patient, then log in.
2. Show the doctors list and the specialty filter.
3. Open a doctor's free slots.
4. Choose a slot and show the price breakdown (fee, discount, insurance, booking fee 34, total).
5. Confirm the booking. Show the confirmation page, the EMAIL and SMS in the Notification console, the invoice and the 2 `notification_log` rows in MySQL.
6. Open my appointments and cancel the appointment. Show the slot is free again and book it a second time.
7. Open the doctor dashboard, pick the doctor and the date, press "Mark completed". Show `completed_visits` +1 in MySQL.
8. Show the loyalty discount after 5 completed visits.
9. Stop one service (for example Doctor) and show the clean 503 message, not a stack trace. Start it again.

## Be ready to change live
- Loyalty threshold: `LOYALTY_THRESHOLD` in `services/billing/config.py`.
- Booking fee: `BOOKING_FEE` in the same file.
- Clinic name and team number: `TEAM_NUMBER` in each `config.py` and `T` in the webapp `Config.java`.

## Questions every member should answer
- Why does each service use only its own tables?
- Why does reserve use one `UPDATE` and check `rowcount`?
- What happens if Billing is down during a booking?
- What happens if Notification is down during a booking?
- Why does the invoice cancel return 409 the second time?
- Why is the password stored as a hash?
- What does `timeout=3` do?
