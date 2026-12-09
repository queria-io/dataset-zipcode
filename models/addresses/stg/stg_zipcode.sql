SELECT
    {{ lg_code_with_check_digit('lg_code') }} AS local_government_code,
    old_zipcode AS old_postal_code,
    zipcode AS postal_code,
    prefecture_kana,
    city_kana,
    town_kana,
    prefecture,
    city,
    town,
    has_multiple_zipcodes AS has_multiple_postal_codes,
    has_koaza_banchi AS is_numbered_by_small_administrative_unit,
    has_chome,
    has_multiple_towns,
    update_status,
    update_reason
FROM {{ ref('raw_zipcode') }}
