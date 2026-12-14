-- Run in Spark SQL, not Impala. Replace demo_catalog with your configured
-- Iceberg Spark catalog. Run only in a disposable demonstration namespace.
CREATE NAMESPACE IF NOT EXISTS demo_catalog.personnel_demo;

CREATE TABLE IF NOT EXISTS demo_catalog.personnel_demo.bronze_personnel (
    employee_id STRING,
    display_name STRING,
    division STRING,
    hire_date STRING,
    contact_ref STRING
) USING iceberg;

CREATE TABLE IF NOT EXISTS demo_catalog.personnel_demo.bronze_compensation (
    employee_id STRING,
    effective_date STRING,
    annual_pay STRING
) USING iceberg;
