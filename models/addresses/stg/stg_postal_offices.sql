SELECT
    postal_code,
    {{ lg_code_with_check_digit('city_code') }} AS local_government_code,
    CASE code_type WHEN '0' THEN 'office' WHEN '1' THEN 'po_box'
        ELSE error('Unknown office postal code type') END AS kind,
    prefecture,
    city,
    town,
    town AS town_raw,
    office_name,
    office_name_kana,
    address_detail
FROM {{ ref('raw_postal_offices') }}
WHERE revision IN ('0', '1')
