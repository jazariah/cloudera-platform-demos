-- Impala SQL; select the catalog-backed database visible to your virtual
-- warehouse. Replace personnel_demo here if you used a different namespace.
USE personnel_demo;
-- Run after the publication job and any required metadata refresh.
SELECT COUNT(*) AS headcount FROM silver_personnel;

SELECT p.division, COUNT(*) AS compensation_records
FROM silver_personnel p
JOIN silver_compensation c ON p.employee_id = c.employee_id
GROUP BY p.division
ORDER BY p.division;

SELECT source, reason, SUM(row_count) AS rejected_input_rows
FROM quality_exceptions
GROUP BY source, reason
ORDER BY source, reason;

-- Compare the result for privileged and masked demo users.
SELECT employee_id, display_name, contact_ref
FROM silver_personnel
ORDER BY employee_id;
