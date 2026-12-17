-- 同一番号の複数町域や重複行も含めて、入力と出力を照合する。
WITH source_rows AS (
    SELECT zipcode AS postal_code, old_zipcode AS old_postal_code, prefecture, city, town
    FROM {{ ref('raw_zipcode') }}
),
published_rows AS (
    SELECT postal_code, old_postal_code, prefecture, city, town
    FROM {{ ref('mart_postal_codes') }}
),
missing AS (
    SELECT * FROM source_rows EXCEPT ALL SELECT * FROM published_rows
),
unexpected AS (
    SELECT * FROM published_rows EXCEPT ALL SELECT * FROM source_rows
)
SELECT 'missing' AS problem, * FROM missing
UNION ALL
SELECT 'unexpected', * FROM unexpected
UNION ALL
SELECT 'invalid postal_code', * FROM published_rows
WHERE postal_code IS NULL OR NOT regexp_full_match(postal_code, '[0-9]{7}')
UNION ALL
SELECT 'invalid old_postal_code', * FROM published_rows
WHERE old_postal_code IS NULL
   OR NOT regexp_full_match(old_postal_code, '[0-9]{3}([0-9]{2}| {2})')
