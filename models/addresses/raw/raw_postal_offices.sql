SELECT *
FROM read_csv(
    'data/jigyosyo.csv', header=false, delim=',',
    columns={
        'city_code': 'VARCHAR',
        'office_name_kana': 'VARCHAR',
        'office_name': 'VARCHAR',
        'prefecture': 'VARCHAR',
        'city': 'VARCHAR',
        'town': 'VARCHAR',
        'address_detail': 'VARCHAR',
        'postal_code': 'VARCHAR',
        'old_postal_code': 'VARCHAR',
        'post_office': 'VARCHAR',
        'code_type': 'VARCHAR',
        'number_index': 'VARCHAR',
        'revision': 'VARCHAR'
    }
)
