select * from {{ ref('cohort_retention') }} where months_since_first = 0 and active <> customers
