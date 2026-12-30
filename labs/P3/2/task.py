"""The mart: four clean views over a dirty base. AI wrote them by the names of the columns, and every query works.
The meaning of the columns was in the head of an analyst. Here are his answers; put them into the views.

VIEWS is a script for sqlite3.executescript. Keep the names and the order of the columns.

v_visits     one row for a visit: visit_id, day "2025-03-14", month "2025-03", year "2025", hour 0-23 (number), branch, city,
             doctor, specialty, status, patient_id, source, revenue
v_services   one row for a service of a visit: visit_id, day, month, year, branch, city, doctor, specialty, service, service_group, qty, revenue
v_payments   one row for a payment: payment_id, day, month, year, branch, city, method, amount
v_plan       one row for a branch and a month: branch, city, month, year, plan

Rules for all the views, except v_plan:
 - visits with deleted_at do not exist; patients with is_test = 1 do not exist, neither do their services and payments;
 - visit.ts and pay.ts are in UTC. day, month, year and hour are local: branch.tz is the number of hours to add;
 - all money is in rubles. visit_svc.amt is in kopecks, pay.amt is already in rubles, plan.amt is in thousands of rubles.
v_visits:
 - status: visit.st 0 "запись", 1 "приём", 2 "неявка", 3 "отмена";
 - specialty is typed by hand. Five right names: терапевт, хирург, кардиолог, стоматолог, врач УЗИ. Spaces and capitals mean
   nothing, "зубной" is стоматолог, "узи" is врач УЗИ. lower() of SQLite does not change Russian letters;
 - patient_id: a patient may have several cards. If pat.merged_to is not NULL, it is the id of the main card;
   source is taken from the main card;
 - revenue: the sum of the services of the visit, only for "приём". Otherwise 0. A visit without services stays, with 0.
v_services: only services of visits with the status "приём".
v_payments:
 - a file from the bank may be loaded twice: rows with the same ext_id are one payment;
 - method: card "карта", cash "наличные", ins "страховая". A refund is a payment with a negative amount, it stays.
No view shows names, phones or dates of birth of patients, or diagnoses.
"""

VIEWS = """
CREATE VIEW v_visits AS
SELECT v.id AS visit_id, date(v.ts) AS day, strftime('%Y-%m', v.ts) AS month, strftime('%Y', v.ts) AS year,
       CAST(strftime('%H', v.ts) AS INTEGER) AS hour, b.nm AS branch, b.city, d.nm AS doctor, lower(trim(d.spec)) AS specialty,
       CASE v.st WHEN 0 THEN 'запись' WHEN 1 THEN 'приём' WHEN 2 THEN 'неявка' ELSE 'отмена' END AS status,
       v.pat_id AS patient_id, p.nm AS patient, p.src AS source, SUM(s.amt) AS revenue
FROM visit v JOIN branch b ON b.id = v.br_id JOIN doc d ON d.id = v.doc_id JOIN pat p ON p.id = v.pat_id
     JOIN visit_svc s ON s.visit_id = v.id
GROUP BY v.id;

CREATE VIEW v_services AS
SELECT v.id AS visit_id, date(v.ts) AS day, strftime('%Y-%m', v.ts) AS month, strftime('%Y', v.ts) AS year, b.nm AS branch, b.city,
       d.nm AS doctor, lower(trim(d.spec)) AS specialty, c.nm AS service, c.grp AS service_group, s.qty, s.amt AS revenue
FROM visit_svc s JOIN visit v ON v.id = s.visit_id JOIN svc c ON c.id = s.svc_id JOIN branch b ON b.id = v.br_id JOIN doc d ON d.id = v.doc_id;

CREATE VIEW v_payments AS
SELECT p.id AS payment_id, date(p.ts) AS day, strftime('%Y-%m', p.ts) AS month, strftime('%Y', p.ts) AS year, b.nm AS branch, b.city,
       p.kind AS method, p.amt AS amount
FROM pay p JOIN visit v ON v.id = p.visit_id JOIN branch b ON b.id = v.br_id;

CREATE VIEW v_plan AS
SELECT b.nm AS branch, b.city, p.month, substr(p.month, 1, 4) AS year, p.amt AS plan FROM plan p JOIN branch b ON b.id = p.br_id;
"""
