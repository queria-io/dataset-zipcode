WITH expected AS (
    SELECT zipcode AS postal_code, 'area' AS kind, prefecture, city, town AS town_raw,
           NULL::VARCHAR AS office_name, NULL::VARCHAR AS address_detail
    FROM {{ ref('raw_zipcode') }} WHERE update_status <> 2
    UNION ALL
    SELECT postal_code, CASE code_type WHEN '0' THEN 'office' ELSE 'po_box' END,
           prefecture, city, town, office_name, address_detail
    FROM {{ ref('raw_postal_offices') }} WHERE revision <> '5'
),
actual AS (
    SELECT postal_code, kind, prefecture, city, town_raw, office_name, address_detail
    FROM {{ ref('mart_postal_addresses') }}
),
missing AS (SELECT * FROM expected EXCEPT ALL SELECT * FROM actual),
unexpected AS (SELECT * FROM actual EXCEPT ALL SELECT * FROM expected)
SELECT 'missing' AS problem, postal_code FROM missing
UNION ALL
SELECT 'unexpected', postal_code FROM unexpected
UNION ALL
SELECT 'invalid', postal_code FROM {{ ref('mart_postal_addresses') }}
WHERE postal_code IS NULL OR NOT regexp_full_match(postal_code, '[0-9]{7}')
   OR local_government_code IS NULL OR NOT regexp_full_match(local_government_code, '[0-9]{6}')
   OR prefecture IS NULL OR city IS NULL
   OR (kind <> 'area' AND office_name IS NULL)
UNION ALL
SELECT 'unknown_office_revision', postal_code FROM {{ ref('raw_postal_offices') }}
WHERE revision IS NULL OR revision NOT IN ('0', '1', '5')
