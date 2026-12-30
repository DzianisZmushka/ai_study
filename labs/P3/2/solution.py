# The local time and the names of the specialties are used twice, so they are written once.
LOCAL = "datetime(v.ts, b.tz || ' hours')"
SPECIALTY = """CASE WHEN trim(d.spec) IN ('терапевт', 'Терапевт', 'ТЕРАПЕВТ') THEN 'терапевт' WHEN trim(d.spec) IN ('хирург', 'Хирург', 'ХИРУРГ') THEN 'хирург'
            WHEN trim(d.spec) IN ('кардиолог', 'Кардиолог', 'КАРДИОЛОГ') THEN 'кардиолог' WHEN trim(d.spec) IN ('стоматолог', 'Стоматолог', 'СТОМАТОЛОГ', 'зубной', 'Зубной') THEN 'стоматолог'
            WHEN trim(d.spec) IN ('врач УЗИ', 'Врач УЗИ', 'узи', 'УЗИ', 'Узи') THEN 'врач УЗИ' ELSE 'неизвестно: ' || d.spec END"""
DATES = "date({0}) AS day, strftime('%Y-%m', {0}) AS month, strftime('%Y', {0}) AS year"

VIEWS = f"""
CREATE VIEW v_visits AS
SELECT v.id AS visit_id, {DATES.format(LOCAL)}, CAST(strftime('%H', {LOCAL}) AS INTEGER) AS hour, b.nm AS branch, b.city, d.nm AS doctor,
       {SPECIALTY} AS specialty,
       CASE v.st WHEN 0 THEN 'запись' WHEN 1 THEN 'приём' WHEN 2 THEN 'неявка' WHEN 3 THEN 'отмена' END AS status,
       main.id AS patient_id, main.src AS source,
       CASE v.st WHEN 1 THEN COALESCE((SELECT SUM(s.amt) FROM visit_svc s WHERE s.visit_id = v.id), 0) / 100.0 ELSE 0 END AS revenue
FROM visit v JOIN branch b ON b.id = v.br_id JOIN doc d ON d.id = v.doc_id
     JOIN pat p ON p.id = v.pat_id JOIN pat main ON main.id = COALESCE(p.merged_to, p.id)
WHERE v.deleted_at IS NULL AND p.is_test = 0;

CREATE VIEW v_services AS
SELECT v.visit_id, v.day, v.month, v.year, v.branch, v.city, v.doctor, v.specialty, c.nm AS service, c.grp AS service_group, s.qty, s.amt / 100.0 AS revenue
FROM visit_svc s JOIN v_visits v ON v.visit_id = s.visit_id JOIN svc c ON c.id = s.svc_id
WHERE v.status = 'приём';

CREATE VIEW v_payments AS
SELECT p.id AS payment_id, {DATES.format("datetime(p.ts, b.tz || ' hours')")}, b.nm AS branch, b.city,
       CASE p.kind WHEN 'card' THEN 'карта' WHEN 'cash' THEN 'наличные' WHEN 'ins' THEN 'страховая' END AS method, p.amt AS amount
FROM pay p JOIN visit v ON v.id = p.visit_id JOIN branch b ON b.id = v.br_id JOIN pat ON pat.id = v.pat_id
WHERE v.deleted_at IS NULL AND pat.is_test = 0 AND p.id IN (SELECT MIN(id) FROM pay GROUP BY ext_id);

CREATE VIEW v_plan AS
SELECT b.nm AS branch, b.city, p.month, substr(p.month, 1, 4) AS year, p.amt * 1000 AS plan FROM plan p JOIN branch b ON b.id = p.br_id;
"""
