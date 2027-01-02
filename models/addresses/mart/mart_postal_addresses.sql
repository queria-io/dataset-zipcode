-- 町域に付いた条件と、建物名に続く末尾の階表示を区別する。
WITH areas AS (
    SELECT
        postal_code, local_government_code, prefecture, city, town AS town_raw,
        prefecture_kana, city_kana, town_kana AS kana_raw,
        regexp_extract(town, '（([０-９0-9]+階|地階・階層不明)）$', 1) AS level_label,
        town = '以下に掲載がない場合'
            OR regexp_matches(town, 'の次に.*番地.*がくる場合')
            OR (ends_with(town, '一円') AND length(town) > 2
                AND ends_with(city, left(town, -2))) AS no_town
    FROM {{ ref('stg_zipcode') }}
    WHERE update_status <> 2
),
ordinary AS (
    SELECT
        postal_code, local_government_code, 'area' AS kind, prefecture, city,
        CASE WHEN NOT no_town THEN split_part(town_raw, '（', 1) END AS town,
        town_raw, prefecture_kana, city_kana,
        CASE WHEN NOT no_town THEN split_part(kana_raw, '（', 1) END AS town_kana
    FROM areas
    WHERE level_label = ''
),
-- 同じ市区町村で、漢字とカナがともに先頭から一致する最長の町域を選ぶ。
-- 該当なしなら町域と建物を推定せず、原文と階だけを残す。
towns AS (
    SELECT DISTINCT local_government_code, town, town_kana
    FROM ordinary WHERE town IS NOT NULL
),
buildings AS (
    SELECT
        a.*,
        left(town_raw, -length(level_label) - 2) AS building_address
    FROM areas a WHERE level_label <> ''
),
floors AS (
    SELECT
        b.postal_code, b.local_government_code, 'area' AS kind, b.prefecture, b.city,
        t.town, b.town_raw, b.prefecture_kana, b.city_kana, t.town_kana,
        substr(b.building_address, length(t.town) + 1) AS building,
        nullif(b.level_label, '地階・階層不明') AS floor
    FROM buildings b
    LEFT JOIN LATERAL (
        SELECT town, town_kana FROM towns t
        WHERE t.local_government_code = b.local_government_code
            AND starts_with(b.building_address, t.town)
            AND length(b.building_address) > length(t.town)
            AND starts_with(b.kana_raw, t.town_kana)
        ORDER BY length(t.town) DESC, length(t.town_kana) DESC, t.town_kana
        LIMIT 1
    ) t ON true
)
SELECT * FROM ordinary
UNION ALL BY NAME SELECT * FROM floors
UNION ALL BY NAME SELECT * FROM {{ ref('stg_postal_offices') }}
ORDER BY postal_code, local_government_code, town_raw, office_name, address_detail
